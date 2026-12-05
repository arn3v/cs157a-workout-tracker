"""View-model and SVG chart geometry builders for the dashboard."""

from __future__ import annotations

from datetime import date

from src.presenters.formatters import fmt_compact, fmt_date, fmt_num


def _activity_bars(monthly_counts: list[dict], max_span: int = 8, min_span: int = 6) -> list[dict]:
    """Build 6 to 8 chronological monthly workout bars ending at the latest logged month."""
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
    """Group lifetime volume into top three muscle groups plus an 'Other' bucket."""
    if total_volume <= 0:
        return {"segments": [], "legend": [], "total": 0}
    tones = ["lime", "mint", "stone"]
    legend = []
    for tone, row in zip(tones, muscle_rows[:3]):
        vol = float(row["TotalVolume"] or 0)
        legend.append({
            "name": row["MuscleGroup"],
            "tone": tone,
            "volume": vol,
            "pct": vol / total_volume * 100,
        })
    rest = sum(float(r["TotalVolume"] or 0) for r in muscle_rows[3:])
    if rest > 0:
        legend.append({
            "name": "Other",
            "tone": "dim",
            "volume": rest,
            "pct": rest / total_volume * 100,
        })
    return {
        "segments": [{"pct": item["pct"], "tone": item["tone"]} for item in legend if item["pct"] > 0],
        "legend": legend,
        "total": total_volume,
        "total_compact": fmt_compact(total_volume),
    }


def _nice_ceiling(value: float) -> float:
    if value <= 0:
        return 1.0
    magnitude = 10 ** (len(str(int(value))) - 1)
    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if step * magnitude >= value:
            return step * magnitude
    return 10 * magnitude


def _smooth_svg_path(points: list[tuple[float, float]]) -> str:
    """Build a smooth cubic Bezier SVG path through plotted points."""
    if len(points) == 1:
        return f"M0,{points[0][1]} L100,{points[0][1]}"

    path = f"M{points[0][0]},{points[0][1]}"
    last_idx = len(points) - 1
    for i in range(last_idx):
        p0 = points[i - 1] if i > 0 else points[i]
        p1, p2 = points[i], points[i + 1]
        p3 = points[i + 2] if i + 2 <= last_idx else p2
        c1x = round(p1[0] + (p2[0] - p0[0]) / 6, 2)
        c1y = round(min(max(p1[1] + (p2[1] - p0[1]) / 6, 0), 100), 2)
        c2x = round(p2[0] - (p3[0] - p1[0]) / 6, 2)
        c2y = round(min(max(p2[1] - (p3[1] - p1[1]) / 6, 0), 100), 2)
        path += f" C{c1x},{c1y} {c2x},{c2y} {p2[0]},{p2[1]}"
    return path


def _volume_trend(workouts: list[dict]) -> dict | None:
    """Compute SVG chart coordinates in 0-100 space for recent session volume."""
    if not workouts:
        return None
    values = [float(w["SessionVolume"] or 0) for w in workouts]
    top = _nice_ceiling(max(max(values) * 1.08, 100.0))
    n = len(values)
    pad = 4.0
    points = [
        (
            round(50.0 if n == 1 else pad + i * (100 - 2 * pad) / (n - 1), 2),
            round(100 - (v / top) * 100, 2),
        )
        for i, v in enumerate(values)
    ]

    path = _smooth_svg_path(points)
    label_idx = list(range(n)) if n <= 5 else sorted({round(i * (n - 1) / 4) for i in range(5)})
    x_labels = [
        {
            "x": points[i][0],
            "text": f"{workouts[i]['Date'].day} {workouts[i]['Date'].strftime('%b')}",
            "last": i == n - 1,
        }
        for i in label_idx
    ]
    ticks = [{"y": 100 - f * 100, "text": fmt_compact(top * f)} for f in (1, 2 / 3, 1 / 3, 0)]
    return {
        "path": path,
        "area": f"{path} L{points[-1][0]},100 L{points[0][0]},100 Z",
        "points": points,
        "ticks": ticks,
        "x_labels": x_labels,
        "last_x": points[-1][0],
        "last_y": points[-1][1],
        "last_value": fmt_num(values[-1]),
        "callout_low": n > 1 and points[-2][1] < points[-1][1],
        "last_date": fmt_date(workouts[-1]["Date"]),
        "count": n,
        "peak": fmt_num(max(values)),
        "average": fmt_num(sum(values) / n),
    }


def _due_exercises(rows: list[dict], today: date, limit: int = 4) -> list[dict]:
    """Select the most overdue trained exercises first, then unlogged exercises."""
    trained = [r for r in rows if r["LastTrainedDate"]]
    never = [r for r in rows if not r["LastTrainedDate"]]
    return [
        {
            "name": r["Name"],
            "muscle": r["MuscleGroup"],
            "equipment": r["Equipment"],
            "days": (today - r["LastTrainedDate"]).days if r["LastTrainedDate"] else None,
            "last": fmt_date(r["LastTrainedDate"]) if r["LastTrainedDate"] else "",
        }
        for r in (trained + never)[:limit]
    ]


def build_dashboard_context(
    trend_workouts: list[dict],
    current_prs: list[dict],
    monthly_counts: list[dict],
    muscle_rows: list[dict],
    pr_history: list[dict],
    neglected: list[dict],
    today: date | None = None,
) -> dict:
    """Assemble template-ready metrics and chart data for dashboard.html."""
    ref_day = today or date.today()
    lifetime_volume = sum(float(r["TotalVolume"] or 0) for r in muscle_rows)
    total_sets = sum(int(r["TotalSets"] or 0) for r in muscle_rows)
    total_workouts = sum(int(row["WorkoutCount"]) for row in monthly_counts)
    heaviest = max(
        current_prs,
        key=lambda pr: (float(pr["Weight"]), int(pr["Reps"])),
        default=None,
    )
    history_by_exercise: dict[int, list[float]] = {}
    for row in pr_history:
        history_by_exercise.setdefault(row["ExerciseID"], []).append(float(row["Weight"]))

    return {
        "recent_workouts": trend_workouts[:6],
        "current_prs": current_prs,
        "monthly_counts": monthly_counts,
        "total_workouts": total_workouts,
        "activity_bars": _activity_bars(monthly_counts),
        "overview": _muscle_overview(muscle_rows, lifetime_volume),
        "pr_history": history_by_exercise,
        "trend": _volume_trend(list(reversed(trend_workouts))),
        "lifetime_volume": lifetime_volume,
        "total_sets": total_sets,
        "heaviest": heaviest,
        "due_exercises": _due_exercises(neglected, ref_day),
    }
