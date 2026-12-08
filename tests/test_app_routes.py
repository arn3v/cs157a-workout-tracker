"""End-to-end Flask presentation-tier route tests using the Flask test client."""

from __future__ import annotations

import re

import pytest

from lib.repositories import personal_records_repo
from src.app import create_app


@pytest.fixture()
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as test_client:
        yield test_client


def _login(client, email: str, password: str):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_unauthenticated_redirect_to_login(client):
    """Protected pages redirect to /login when no session exists."""
    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_full_demo_flow_through_flask_ui(client):
    """Walk the official demo path: login, SELECT, add, edit, delete/verify, search."""
    # 1. Login as Alex Rivera
    login_resp = _login(client, "alex.rivera@example.com", "demo1234")
    assert login_resp.status_code == 200
    assert "no-store" in login_resp.headers.get("Cache-Control", "")
    assert b"Training Dashboard" in login_resp.data
    assert b"Back Squat" in login_resp.data

    # 2. Exercise Library search, filter, sort, and CRUD + FK protection
    ex_resp = client.get(
        "/exercises?search=Squat&muscle_group=Legs&equipment=Barbell&sort_by=name_asc"
    )
    assert ex_resp.status_code == 200
    assert b"Back Squat" in ex_resp.data

    add_ex = client.post(
        "/exercises",
        data={"name": "Flask Test Squat", "muscle_group": "Legs", "equipment": "Barbell"},
        follow_redirects=True,
    )
    assert b"Flask Test Squat" in add_ex.data
    m_ex = re.search(r"/exercises/(\d+)/edit", add_ex.data.decode())
    # Locate created exercise id via filter query
    filtered_ex = client.get("/exercises?search=Flask+Test+Squat").data.decode()
    m_ex = re.search(r"/exercises/(\d+)/edit", filtered_ex)
    assert m_ex is not None
    new_ex_id = int(m_ex.group(1))

    client.post(
        f"/exercises/{new_ex_id}/edit",
        data={"name": "Flask Edited Squat", "muscle_group": "Legs", "equipment": "Barbell"},
        follow_redirects=True,
    )
    del_ex = client.post(f"/exercises/{new_ex_id}/delete", follow_redirects=True)
    assert b"Exercise deleted." in del_ex.data

    # Deleting a referenced exercise shows FK error banner cleanly
    fk_del = client.post("/exercises/1/delete", follow_redirects=True)
    assert b"Cannot delete this record" in fk_del.data

    # 3. Log workout with a PR-eligible set, edit the set, then delete workout and verify
    pre_prs = {
        r["RecordID"] for r in personal_records_repo.list_history_for_exercise(1, 1)
    }
    log_resp = client.post(
        "/workouts/new",
        data={
            "date": "2026-11-28",
            "program_id": "5",
            "notes": "Pytest UI demo session",
            "exercise_id[]": ["1"],
            "weight[]": ["275.00"],
            "reps[]": ["3"],
        },
        follow_redirects=True,
    )
    assert log_resp.status_code == 200
    html = log_resp.data.decode()
    assert "Pytest UI demo session" not in html or "Logged workout with 1 set(s)." in html
    assert "New PR achieved on Back Squat" in html

    m_workout = re.search(r"Workout #(\d+)", html)
    assert m_workout is not None
    workout_id = int(m_workout.group(1))

    m_set = re.search(r"/sets/(\d+)/edit", html)
    assert m_set is not None
    set_id = int(m_set.group(1))

    edit_set_resp = client.post(
        f"/sets/{set_id}/edit",
        data={"exercise_id": "1", "set_number": "1", "weight": "270.00", "reps": "3"},
        follow_redirects=True,
    )
    assert edit_set_resp.status_code == 200
    assert b"270.00" in edit_set_resp.data

    del_resp = client.post(f"/workouts/{workout_id}/delete", follow_redirects=True)
    assert del_resp.status_code == 200
    assert f"Workout #{workout_id} and its sets were deleted.".encode() in del_resp.data
    assert b"Pytest UI demo session" not in del_resp.data

    # Deleting the workout must automatically clean up orphaned PRs from that session
    post_prs = {
        r["RecordID"] for r in personal_records_repo.list_history_for_exercise(1, 1)
    }
    assert post_prs == pre_prs

    dash_after_del = client.get("/dashboard")
    assert dash_after_del.status_code == 200
    assert b"Pytest UI demo session" not in dash_after_del.data
    assert b"275.00 lb x 3" not in dash_after_del.data
    assert b"270.00 lb x 3" not in dash_after_del.data
    assert b"265.00 lb x 3" in dash_after_del.data

    # 4. Reports and custom SQL search (plus non-finite query param resilience)
    bad_rep = client.get("/reports?min_weight=NaN&min_volume=inf&neglected_days=-5")
    assert bad_rep.status_code == 200

    rep_resp = client.get(
        "/reports?date_from=2026-10-01&min_weight=200&muscle_group=Legs&sort_by=weight_desc"
    )
    assert rep_resp.status_code == 200
    assert b"Leg Press" in rep_resp.data
    assert b"Weekly Volume by Muscle Group" in rep_resp.data
    assert b"Monthly Workout Counts" in rep_resp.data
    assert b"YEARWEEK(w.Date, 1) AS YearWeek" in rep_resp.data

    # 5. Personal records page
    pr_resp = client.get("/personal-records")
    assert pr_resp.status_code == 200
    assert b"Current Bests" in pr_resp.data


def test_cross_user_isolation_in_routes(client):
    """Maya (User 2) cannot view or delete Alex's (User 1) Workout #1 via HTTP."""
    _login(client, "maya.lin@example.com", "demo1234")
    detail_resp = client.get("/workouts/1", follow_redirects=True)
    assert b"Workout not found." in detail_resp.data

    del_resp = client.post("/workouts/1/delete", follow_redirects=True)
    assert b"Workout not found." in del_resp.data


def test_unreachable_mysql_renders_clean_503_error(client, monkeypatch):
    """When MySQL is down, app returns HTTP 503 with a clear user message, not a traceback."""
    _login(client, "alex.rivera@example.com", "demo1234")
    monkeypatch.setenv("MYSQL_PORT", "39999")
    monkeypatch.setenv("MYSQL_CONNECT_TIMEOUT", "1")

    dash_resp = client.get("/dashboard")
    assert dash_resp.status_code == 503
    assert b"Cannot Reach MySQL Server" in dash_resp.data

    health_resp = client.get("/health")
    assert health_resp.status_code == 503
    assert health_resp.get_json()["status"] == "degraded"


def test_invalid_set_form_inputs_flash_without_500(client):
    """Out-of-range set weight or reps re-renders the form with a flash message, never HTTP 500."""
    _login(client, "alex.rivera@example.com", "demo1234")
    weight_msg = "Set weight must be between 0.00 and 9999.99."
    reps_msg = "Set reps must be between 1 and 2147483647."

    bad_rows = [
        ("NaN", "5", weight_msg),
        ("-0.001", "5", weight_msg),
        ("135.00", "2147483648", reps_msg),
    ]
    for weight, reps, expected in bad_rows:
        resp = client.post(
            "/workouts/new",
            data={
                "date": "2026-12-06",
                "program_id": "1",
                "notes": "Pytest invalid set input",
                "exercise_id[]": ["1"],
                "weight[]": [weight],
                "reps[]": [reps],
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert expected in html
        assert "Logged workout with" not in html
