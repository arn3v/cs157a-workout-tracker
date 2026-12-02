"""Primary navigation routes: root redirect, dashboard, and user profile."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from lib.exceptions import DatabaseConstraintError, ValidationError
from lib.repositories import (
    personal_records_repo,
    reports_repo,
    users_repo,
    workouts_repo,
)
from src.routes.helpers import current_user_id, login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Direct visitors straight to dashboard or login without a marketing page."""
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Show recent workouts, current PRs, and summary training activity."""
    user_id = current_user_id()
    trend_workouts = workouts_repo.list_for_user(user_id=user_id, limit=12)
    recent_workouts = trend_workouts[:6]
    current_prs = personal_records_repo.list_current_best_for_user(user_id)
    monthly_counts = reports_repo.monthly_workout_counts(user_id)
    total_workouts = sum(int(row["WorkoutCount"]) for row in monthly_counts)
    muscle_rows = reports_repo.volume_by_muscle_all_time(user_id)
    pr_history = reports_repo.pr_history_for_user(user_id)
    neglected = reports_repo.neglected_exercises(user_id)

    today = date.today()
    lifetime_volume = sum(float(r["TotalVolume"] or 0) for r in muscle_rows)
    total_sets = sum(int(r["TotalSets"] or 0) for r in muscle_rows)
    heaviest = max(current_prs, key=lambda pr: (float(pr["Weight"]), int(pr["Reps"])), default=None)

    history_by_exercise: dict[int, list[float]] = {}
    for row in pr_history:
        history_by_exercise.setdefault(row["ExerciseID"], []).append(float(row["Weight"]))

    return render_template(
        "dashboard.html",
        recent_workouts=recent_workouts,
        current_prs=current_prs,
        monthly_counts=monthly_counts,
        total_workouts=total_workouts,
        activity_bars=_activity_bars(monthly_counts),
        overview=_muscle_overview(muscle_rows, lifetime_volume),
        pr_history=history_by_exercise,
        trend=_volume_trend(list(reversed(trend_workouts))),
        lifetime_volume=lifetime_volume,
        total_sets=total_sets,
        heaviest=heaviest,
        due_exercises=_due_exercises(neglected, today),
        fmt_date=_fmt_date,
        fmt_num=_fmt_num,
        fmt_weight=_fmt_weight,
    )


def _fmt_date(value) -> str:
    if not value:
        return ""
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return value
    return f"{value.day} {value.strftime('%b %Y')}"


def _fmt_num(value, decimals: int = 0) -> str:
    return f"{float(value or 0):,.{decimals}f}"


def _fmt_weight(value) -> str:
    value = float(value or 0)
    return f"{value:,.0f}" if value.is_integer() else f"{value:,.1f}".rstrip("0").rstrip(".")


def _compact(value: float) -> str:
    value = float(value or 0)
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}".rstrip("0").rstrip(".") + "M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}".rstrip("0").rstrip(".") + "k"
    return f"{value:,.0f}"


def _activity_bars(monthly_counts: list[dict], max_span: int = 8, min_span: int = 6) -> list[dict]:
    """Workouts per month, ending at the latest month with data (6 to 8 bars)."""
    counts = {row["Month"]: int(row["WorkoutCount"]) for row in monthly_counts}
    if not counts:
        return []
    first_year, first_month = (int(part) for part in min(counts).split("-"))
    year, month = (int(part) for part in max(counts).split("-"))
    covered = (year - first_year) * 12 + (month - first_month) + 1
    span = max(min_span, min(max_span, covered))
    bars = []
    for _ in range(span):
        key = f"{year:04d}-{month:02d}"
        value = counts.get(key, 0)
        bars.append({
            "label": date(year, month, 1).strftime("%b"),
            "value": value,
            "display": str(value),
        })
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(bars))


def _muscle_overview(muscle_rows: list[dict], total_volume: float) -> dict:
    """Top three muscle groups by lifetime volume plus an 'Other' remainder."""
    if total_volume <= 0:
        return {"segments": [], "legend": [], "total": 0}
    tones = ["lime", "mint", "stone"]
    legend = []
    for tone, row in zip(tones, muscle_rows[:3]):
        vol = float(row["TotalVolume"] or 0)
        legend.append({"name": row["MuscleGroup"], "tone": tone, "volume": vol, "pct": vol / total_volume * 100})
    rest = sum(float(r["TotalVolume"] or 0) for r in muscle_rows[3:])
    if rest > 0:
        legend.append({"name": "Other", "tone": "dim", "volume": rest, "pct": rest / total_volume * 100})
    return {
        "segments": [{"pct": item["pct"], "tone": item["tone"]} for item in legend if item["pct"] > 0],
        "legend": legend,
        "total": total_volume,
        "total_compact": _compact(total_volume),
    }


def _nice_ceiling(value: float) -> float:
    if value <= 0:
        return 1.0
    magnitude = 10 ** (len(str(int(value))) - 1)
    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if step * magnitude >= value:
            return step * magnitude
    return 10 * magnitude


def _volume_trend(workouts: list[dict]) -> dict | None:
    """Plot geometry (0-100 coordinate space) for session volume, oldest to newest."""
    if not workouts:
        return None
    values = [float(w["SessionVolume"] or 0) for w in workouts]
    top = _nice_ceiling(max(max(values) * 1.08, 100.0))
    n = len(values)
    pad = 4.0
    points = []
    for i, v in enumerate(values):
        x = 50.0 if n == 1 else pad + i * (100 - 2 * pad) / (n - 1)
        y = 100 - (v / top) * 100
        points.append((round(x, 2), round(y, 2)))

    if n == 1:
        path = f"M0,{points[0][1]} L100,{points[0][1]}"
    else:
        path = f"M{points[0][0]},{points[0][1]}"
        for i in range(n - 1):
            p0 = points[i - 1] if i > 0 else points[i]
            p1, p2 = points[i], points[i + 1]
            p3 = points[i + 2] if i + 2 < n else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            c1 = (round(c1[0], 2), round(min(max(c1[1], 0), 100), 2))
            c2 = (round(c2[0], 2), round(min(max(c2[1], 0), 100), 2))
            path += f" C{c1[0]},{c1[1]} {c2[0]},{c2[1]} {p2[0]},{p2[1]}"

    if n <= 5:
        label_idx = list(range(n))
    else:
        label_idx = sorted({round(i * (n - 1) / 4) for i in range(5)})
    x_labels = [
        {"x": points[i][0], "text": workouts[i]["Date"].strftime("%-d %b"), "last": i == n - 1}
        for i in label_idx
    ]
    ticks = [{"y": 100 - f * 100, "text": _compact(top * f)} for f in (1, 2 / 3, 1 / 3, 0)]
    last = workouts[-1]
    return {
        "path": path,
        "area": f"{path} L{points[-1][0]},100 L{points[0][0]},100 Z",
        "points": points,
        "ticks": ticks,
        "x_labels": x_labels,
        "last_x": points[-1][0],
        "last_y": points[-1][1],
        "last_value": _fmt_num(values[-1]),
        "callout_low": n > 1 and points[-2][1] < points[-1][1],
        "last_date": _fmt_date(last["Date"]),
        "count": n,
        "peak": _fmt_num(max(values)),
        "average": _fmt_num(sum(values) / n),
    }


def _due_exercises(rows: list[dict], today: date, limit: int = 4) -> list[dict]:
    """Most overdue previously-trained exercises first, then ones never logged."""
    trained = [r for r in rows if r["LastTrainedDate"]]
    never = [r for r in rows if not r["LastTrainedDate"]]
    picked = (trained + never)[:limit]
    out = []
    for r in picked:
        last = r["LastTrainedDate"]
        out.append({
            "name": r["Name"],
            "muscle": r["MuscleGroup"],
            "equipment": r["Equipment"],
            "days": (today - last).days if last else None,
            "last": _fmt_date(last) if last else "",
        })
    return out


@main_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update the signed-in user's Name and Email."""
    user_id = current_user_id()
    user = users_repo.get_by_id(user_id)
    if not user:
        session.clear()
        flash("Account not found. Please log in again.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        try:
            users_repo.update_profile(user_id, name, email)
            updated = users_repo.get_by_id(user_id)
            if updated:
                session["user_name"] = updated["Name"]
                session["user_email"] = updated["Email"]
                user = updated
            flash("Profile updated.", "success")
        except (ValidationError, DatabaseConstraintError) as err:
            flash(str(err), "danger")

    return render_template("profile.html", user=user)
