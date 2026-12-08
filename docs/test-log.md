# Test and Validation Log

## 1. Automated Pytest Suite (Phase 6)

- Date: 2026-11-28
- Environment: macOS (arm64), Python 3.12.14 (`.venv`), `pytest 8.4.2`, `mysql-connector-python 9.7.0`, Docker `mysql:8.0` (`workout_tracker_mysql`)
- Command: `python -m pytest -v`
- Result: **20 passed, 0 failed** (2.14s)

| Test Case | File | Purpose | Status |
| --- | --- | --- | --- |
| `test_unauthenticated_redirect_to_login` | `tests/test_app_routes.py` | Session guard redirects unauthenticated requests to `/login` | PASS |
| `test_full_demo_flow_through_flask_ui` | `tests/test_app_routes.py` | End-to-end UI flow: login, dashboard SELECT, exercise filter/CRUD, FK error handling, workout log + PR banner, edit set, delete workout & verify, custom search | PASS |
| `test_cross_user_isolation_in_routes` | `tests/test_app_routes.py` | Maya (`UserID=2`) cannot view or delete Alex's (`UserID=1`) Workout #1 via HTTP | PASS |
| `test_unreachable_mysql_renders_clean_503_error` | `tests/test_app_routes.py` | Unreachable MySQL renders HTTP 503 error template without stack trace | PASS |
| `test_database_connectivity` | `tests/test_dao_layer.py` | Direct `mysql-connector-python` `SELECT 1` succeeds | PASS |
| `test_connection_error_handling` | `tests/test_dao_layer.py` | Bad port raises `DatabaseConnectionError` cleanly | PASS |
| `test_user_auth_and_crud_lifecycle` | `tests/test_dao_layer.py` | Register, PBKDF2 login, duplicate email `DatabaseConstraintError`, profile update, delete | PASS |
| `test_exercises_crud_search_filter_sort_and_restrict` | `tests/test_dao_layer.py` | Exercise CRUD, search/filter/sort, and FK `RESTRICT` on referenced exercise | PASS |
| `test_programs_crud_and_restrict` | `tests/test_dao_layer.py` | Program CRUD and FK `RESTRICT` on referenced program | PASS |
| `test_pr_comparison_rule` | `tests/test_dao_layer.py` | PR comparison rule (`Weight > best`, or `Weight == best` and `Reps > best`) | PASS |
| `test_transactional_workout_rollback_on_bad_set` | `tests/test_dao_layer.py` | Failed child set rolls back workout header atomically | PASS |
| `test_workout_sets_pr_crud_and_cascade_delete` | `tests/test_dao_layer.py` | Workout + sets + auto PR + edit + delete + `ON DELETE CASCADE` | PASS |
| `test_cross_user_isolation` | `tests/test_dao_layer.py` | `NotFoundError` enforced when User 2 queries/modifies User 1 data | PASS |
| `test_reports_and_custom_search` | `tests/test_dao_layer.py` | Weekly volume, PR history, monthly counts, program filter, custom search, neglected exercises | PASS |
| `test_validation_rejects_invalid_inputs` | `tests/test_dao_layer.py` | Rejects malformed date, blank notes, `reps <= 0` | PASS |
| `test_schema_has_no_nullable_columns` | `tests/test_seed_and_security.py` | `INFORMATION_SCHEMA` confirms `IS_NULLABLE = 'YES'` count is 0 across all 6 tables | PASS |
| `test_seed_row_counts_at_least_fifteen_per_table` | `tests/test_seed_and_security.py` | Confirms `COUNT(*) >= 15` across all 6 tables | PASS |
| `test_seed_data_contains_zero_nulls_across_all_columns` | `tests/test_seed_and_security.py` | Queries every column of all 6 tables for `IS NULL`; confirms 0 | PASS |
| `test_personal_records_direct_crud` | `tests/test_seed_and_security.py` | Exercises `SELECT`, `INSERT`, `UPDATE`, `DELETE` directly on `PersonalRecords` | PASS |
| `test_sql_injection_payloads_are_neutralized` | `tests/test_seed_and_security.py` | Parameterized queries treat `' OR '1'='1` and `; DROP TABLE` payloads as literal text | PASS |

---

## 2. Live Docker Compose & Error Resilience Verification

- Startup command: `docker compose down -v && docker compose up --build -d`
- Health check (`GET http://127.0.0.1:5050/health`): `200 OK` with `{"database": true, "status": "ok"}`
- Full demo flow (2 consecutive runs): Login, Dashboard, Exercises filter, Log Workout (`Back Squat` 275 lb x 3, PR banner triggered), Edit Set (`280.00 lb` / `290.00 lb`), Delete Workout and verify removal, Custom Search (`/reports`), then Logout. Both runs completed without error.
- Database Stop Failure Test:
  - Command: `docker compose stop mysql` followed by `POST http://127.0.0.1:5050/login`
  - Observed HTTP status: `503`
  - Observed UI output: title `"Cannot Reach MySQL Server"` with message `"Unable to connect to the MySQL database server. Verify MySQL is running and your .env connection settings are correct."`
  - Recovery: `docker compose start mysql` restored normal HTTP `200` operation immediately.

---

## 3. Seed Data Audit & SQL Query Outputs (Phase 3)

- Command: `docker exec -i workout_tracker_mysql mysql -u workout_app -pworkout_pass_dev workout_tracker < db/queries.sql`
- Result: Exit code 0

### Row Counts & Zero-NULL Verification

| Table | Row Count (>= 15 Required) | NULL Column Count (0 Required) |
| --- | ---: | ---: |
| `Users` | 16 | 0 |
| `Exercises` | 24 | 0 |
| `Programs` | 16 | 0 |
| `Workouts` | 24 | 0 |
| `Sets` | 64 | 0 |
| `PersonalRecords` | 23 | 0 |

### Captured Report & Custom Search Sample Outputs (User 1: Alex Rivera)

1. **Weekly Volume by Muscle Group (`SUM(Weight * Reps)`):**
   - Week `202647`: Legs `4410.00`, Back `2950.00`, Chest `1840.00`, Arms `700.00`
   - Week `202645`: Chest `3710.00`, Legs `2800.00`, Shoulders `1200.00`, Back `0.00`
   - Week `202643`: Back `5150.00`, Legs `4150.00`
2. PR History (`Back Squat`, ExerciseID 1):
   - `2026-09-21`: `205.00 x 5`
   - `2026-10-05`: `225.00 x 5`
   - `2026-10-19`: `225.00 x 6`
   - `2026-11-02`: `245.00 x 5`
   - `2026-11-16`: `265.00 x 3`
3. Monthly Workout Counts:
   - `2026-11`: `7` workouts (`3` programs)
   - `2026-10`: `5` workouts (`2` programs)
   - `2026-09`: `2` workouts (`1` program)
4. Workouts in Program 5 (`Powerbuilding Foundation`): 5 sessions returned with set counts and session tonnage (`4410.00`, `3710.00`, `2800.00`, `2540.00`, `1200.00`).
5. Custom Search (Sets >= 200 lb, `2026-10-01` to `2026-11-30`): 13 sets returned (Leg Press `360.00 x 8`, Deadlift `295.00 x 3`, Squat `265.00 x 3`, etc.).
6. Transactional CRUD demo: `INSERT` Workout + Set, `SELECT`, `UPDATE` Set (`275.00 x 3` to `280.00 x 4`), `DELETE` Workout (cascade), then `ROLLBACK` verified `0` leftover rows.

---

## 4. Post-Review Rebuild & Verification (2026-11-30)

- Date: 2026-11-30
- Trigger: Integrated Sujan's dashboard/workout-form UI improvements and BCNF/ER diagram review notes, plus composite-key clarifications in `docs/er-diagram.mmd` and `docs/bcnf.md`.
- Docker Rebuild: `docker compose up --build -d` + `./scripts/init_db.sh` (`workout_tracker_mysql` healthy, `workout_tracker_app` serving `http://127.0.0.1:5050`).
- Live UI Verification: Confirmed updated dashboard labels (`"Exercises with a PR"`, `"Months Trained"`, `"Current Best PRs"`, volume tooltip) and `/workouts/new` helper text (`Ad-hoc Training`, PR rule hint, bodyweight placeholder) render via HTTP.
- Container Pytest: `docker compose exec -T app python -m pytest -q` reported **20 passed in 1.87s**.
- Host Pytest: `.venv/bin/python -m pytest -q` reported **20 passed in 1.85s**.
- Query Script Check: `db/queries.sql` exited with code 0.

---

## 5. Disposable Demo Reset & PR Banner Repeatability (2026-12-01)

- Scope Guard Check: `./scripts/init_db.sh workout_tracker` exited non-zero and refused to reset the non-disposable `workout_tracker` database.
- Pre-Demo Command: `./scripts/init_db.sh && docker compose -f docker-compose.yml -f docker-compose.demo.yml up -d`
- PR History Preservation & Repeatable Reset Check:
  1. Logged `Back Squat 275.00 lb x 3` as Alex Rivera (`workout_tracker_demo`), which triggered `"New PR achieved on Back Squat: 275.00 lb x 3 reps"`.
  2. Deleted the rehearsal workout and logged `275.00 lb x 3` again without resetting. PR history stayed intact (`PersonalRecords` kept `275.00 x 3`), so no duplicate PR banner fired.
  3. Ran `./scripts/init_db.sh` (restoring Alex's `Back Squat` PR in `workout_tracker_demo` to `265.00 x 3` while leaving `workout_tracker` untouched) and logged `275.00 lb x 3`. The banner `"New PR achieved on Back Squat: 275.00 lb x 3 reps (2026-12-02)!"` triggered as expected.
  4. Ran `./scripts/init_db.sh` again to leave `workout_tracker_demo` at `265.00 x 3` for class.

---

## 6. Post-Redesign Architectural Cleanup & Verification (2026-12-03)

- Scope: Extracted dashboard chart/formatting helpers into `src/presenters/dashboard.py`, added SQL `GROUP BY` muscle counting (`SELECT_EXERCISE_COUNTS_BY_MUSCLE`) in `lib/repositories/exercises_repo.py`, moved `n0`/`lb` macros into `src/templates/_ui.html`, and sourced `/reports` SQL disclosures directly from `lib/queries.py` / `lib/repositories/reports_repo.py`.
- Container Pytest (`workout_tracker_demo`): `docker compose exec -T app python -m pytest -v` reported **20 passed in 3.02s**.
- Host Pytest (`workout_tracker`): `.venv/bin/python -m pytest -v` reported **20 passed in 4.11s**.
- Browser Audit: All routes (`/dashboard`, `/workouts`, `/workouts/new`, `/workouts/1`, `/exercises`, `/exercises?muscle_group=Legs`, `/programs`, `/personal-records`, `/reports`, `/profile`) returned `200 OK` with `0` JavaScript errors; zero SQL strings remain in `src/`.

---

## 7. Presentation-Layer Simplification & Verification (2026-12-05)

- Scope: Extracted shared Jinja formatters (`fmt_date`, `fmt_num`, `fmt_weight`, `fmt_compact`) into `src/presenters/formatters.py` (registered globally in `src/app.py`), simplified `src/presenters/dashboard.py` (`_smooth_svg_path`) and `src/templates/_ui.html`, extracted `resolve_pr_exercise_id` into `src/routes/helpers.py`, and split personal-record routes into `src/routes/pr_routes.py` (`pr_bp`).
- Container Pytest (`workout_tracker_demo`): `docker compose exec -T app python -m pytest -v` reported **20 passed in 1.97s**.
- Host Pytest (`workout_tracker`): `.venv/bin/python -m pytest -v` reported **20 passed in 3.02s**.
- Browser Audit: All routes (`/login`, `/dashboard`, `/workouts`, `/workouts/new`, `/workouts/1`, `/exercises`, `/exercises?muscle_group=Legs`, `/programs`, `/personal-records`, `/reports`, `/reports?pr_exercise_id=1`, `/profile`) returned `200 OK` with `0` JavaScript errors; zero SQL strings remain in `src/`.

---

## 8. Final Pre-Submission Verification (2026-12-06)

- Scope: Added `test_invalid_set_form_inputs_flash_without_500` to `tests/test_app_routes.py`. It logs in as Alex Rivera and POSTs `/workouts/new` with weight `NaN`, weight `-0.001`, and reps `2147483648`. Each request must return HTTP `200` and render `"Set weight must be between 0.00 and 9999.99."` or `"Set reps must be between 1 and 2147483647."` instead of a `500`. No application code changed.
- Startup command: `docker compose up -d` (`workout_tracker_mysql` healthy, `workout_tracker_app` up, `GET http://127.0.0.1:5050/health` returned `200`).
- Container pytest (Python 3.12.16, `pytest 8.4.2`): `docker compose exec -T app python -m pytest -v` reported **21 passed in 3.50s**.
- Host pytest (Python 3.12.13): `.venv/bin/python -m pytest -v` reported **21 passed in 4.74s**.

Observed container output:

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-8.4.2, pluggy-1.7.0 -- /usr/local/bin/python
cachedir: .pytest_cache
rootdir: /app
collecting ... collected 21 items

tests/test_app_routes.py::test_unauthenticated_redirect_to_login PASSED  [  4%]
tests/test_app_routes.py::test_full_demo_flow_through_flask_ui PASSED    [  9%]
tests/test_app_routes.py::test_cross_user_isolation_in_routes PASSED     [ 14%]
tests/test_app_routes.py::test_unreachable_mysql_renders_clean_503_error PASSED [ 19%]
tests/test_app_routes.py::test_invalid_set_form_inputs_flash_without_500 PASSED [ 23%]
tests/test_dao_layer.py::test_database_connectivity PASSED               [ 28%]
tests/test_dao_layer.py::test_connection_error_handling PASSED           [ 33%]
tests/test_dao_layer.py::test_user_auth_and_crud_lifecycle PASSED        [ 38%]
tests/test_dao_layer.py::test_exercises_crud_search_filter_sort_and_restrict PASSED [ 42%]
tests/test_dao_layer.py::test_programs_crud_and_restrict PASSED          [ 47%]
tests/test_dao_layer.py::test_pr_comparison_rule PASSED                  [ 52%]
tests/test_dao_layer.py::test_transactional_workout_rollback_on_bad_set PASSED [ 57%]
tests/test_dao_layer.py::test_workout_sets_pr_crud_and_cascade_delete PASSED [ 61%]
tests/test_dao_layer.py::test_cross_user_isolation PASSED                [ 66%]
tests/test_dao_layer.py::test_reports_and_custom_search PASSED           [ 71%]
tests/test_dao_layer.py::test_validation_rejects_invalid_inputs PASSED   [ 76%]
tests/test_seed_and_security.py::test_schema_has_no_nullable_columns PASSED [ 80%]
tests/test_seed_and_security.py::test_seed_row_counts_at_least_fifteen_per_table PASSED [ 85%]
tests/test_seed_and_security.py::test_seed_data_contains_zero_nulls_across_all_columns PASSED [ 90%]
tests/test_seed_and_security.py::test_personal_records_direct_crud PASSED [ 95%]
tests/test_seed_and_security.py::test_sql_injection_payloads_are_neutralized PASSED [100%]

============================== 21 passed in 3.50s ==============================
```

---

## 9. PR Reconciliation, Cache-Control, and Final Submission Checks (2026-12-07)

- Scope: Added transactional PR pruning and next-best set reconciliation when workouts or sets are edited or deleted (`lib/services/pr_service.py`, `lib/services/workout_service.py`), added `Cache-Control: no-store` on HTML responses (`src/app.py`), and hardened non-finite float and 32-bit `INT` / string-length bounds across `/reports` and repositories.
- Container pytest (`workout_tracker_demo`): `docker compose exec -T app python -m pytest -v` reported **21 passed in 2.38s**.
- Host pytest (`workout_tracker`): `.venv/bin/python -m pytest -v` reported **21 passed in 2.48s**.
- Live browser check: Logged a new `Back Squat` PR (`275.00 lb x 3`), edited the set (`280.00 lb x 3`), deleted the workout, and confirmed `/dashboard` immediately returned to the baseline `265.00 lb x 3` PR with no ghost entries.
