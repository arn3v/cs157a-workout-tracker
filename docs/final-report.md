<!-- Keep final exported PDF strictly within 5 to 10 pages. -->

# Workout Tracking Database System final project report

**Course.** CS 157A, Introduction to Database Management Systems, Section 04.  
**Semester.** Fall 2026, San José State University.  
**Instructor.** Dr. Tahereh Arabghalizi (`tahereh.arabghalizi@sjsu.edu`).  
**Submission date.** December 7, 2026.  

**Team members:**

- **Sujan Nandikol Sunilkumar**, Student ID `017872517`, `sujan.nandikolsunilkumar@sjsu.edu`
- **Arnav Gupta**, Student ID `018093374`, `arnav.gupta@sjsu.edu`

---

## 1. Introduction

### Project overview

Strength athletes and gym lifters track exercises, weights, reps, and personal records (PRs) across multi-week training cycles. Spreadsheets and paper notebooks make multi-week analysis error-prone because exercise names drift and no schema checks invalid numbers. Calculating weekly muscle volume, browsing PR progressions, or filtering past heavy sets requires structured relational queries.

### Chosen topic and use case

Our chosen topic is a **Workout Tracking Database System** for individual strength lifters. A signed-in lifter logs dated workouts under a training program, records individual sets with weight and reps, sees new PRs detected automatically on save, and reviews training volume and historical progression across sessions. The application runs as a three-tier web app on Python 3.12, Flask 3, and MySQL 8.0 through the direct `mysql-connector-python` driver with no ORM. All six tables satisfy Boyce-Codd Normal Form (BCNF), enforce `NOT NULL` across all 28 columns, and ship with at least 15 complete rows per table.

---

## 2. Objectives

### Primary goals

1. **Design a BCNF relational schema.** Model `Users`, `Exercises`, `Programs`, `Workouts`, `Sets`, and `PersonalRecords` with primary keys, foreign keys, `UNIQUE`, `CHECK`, and `NOT NULL` constraints.
2. **Build a three-tier architecture without an ORM.** Separate Flask HTML rendering (`src/`), Python DAO and service logic (`lib/`), and MySQL 8.0 storage (`db/`), running all SQL directly through `mysql-connector-python`.
3. **Support complete CRUD and search.** Let signed-in lifters add, view, update, and delete rows across the schema, filter and sort exercises and workouts, and run multi-criteria set searches.
4. **Automate PR tracking and reconciliation.** Append `PersonalRecords` milestones when a saved or edited set beats prior performance, prune orphaned PRs when sets or workouts are edited or deleted, and generate analytical training reports.
5. **Verify integrity, security, and resilience.** Prove zero-`NULL` seed data, transactional rollback, user-scoped SQL isolation, SQL-injection protection, strict input bounds, and HTTP 503 pages when MySQL stops.

### Key features

- **User authentication and isolation.** Registration, login, and profile editing with PBKDF2-SHA256 password hashes and signed session cookies (`WHERE UserID = %s`).
- **Full CRUD across all tables.** Manage exercises, programs, multi-set workouts, individual sets, and personal record milestones.
- **Search, filtering, and sorting.** Dynamic parameterized filtering on exercises, workouts, and custom multi-table set searches with allow-listed `ORDER BY` clauses.
- **Automatic PR detection and analytics.** Transactional PR updates and reconciliation alongside weekly muscle-group volume, PR history, monthly workout counts, program sessions, and neglected-exercise reports.

---

## 3. System architecture

### Three-tier architecture

The project separates presentation, business logic and data access, and relational storage, packaged with Docker Compose (`mysql:8.0` and `python:3.12-slim`) alongside a documented local MySQL setup.

![Three-Tier System Architecture](architecture-diagram.png)

- **Presentation tier (`src/`).** Flask 3 blueprints (`auth`, `main`, `exercises`, `programs`, `workouts`, `pr`, and `reports` under `src/routes/`) pair with `src/presenters/` to render Jinja2 HTML templates with zero SQL. Protected routes enforce `@login_required` over signed session cookies (`FLASK_SECRET_KEY`), and an `after_request` hook sets `Cache-Control: no-store` on HTML responses so deleted sessions never linger in browser cache.
- **Application logic and DAO tier (`lib/`).** Services (`lib/services/`) coordinate atomic transactions, input validation, and PR evaluation/reconciliation. Repositories (`lib/repositories/`) run commented, `%s`-parameterized SQL queries from `lib/queries.py` directly via `mysql-connector-python`.
- **Data tier (`db/`).** MySQL 8.0 (`InnoDB`, `utf8mb4`) stores all six BCNF tables, constraints, six secondary indexes, and seeded rows.

### Technology stack

- **Backend and driver.** Python 3.12, Flask 3, `mysql-connector-python` (direct driver, no ORM), Werkzeug (`pbkdf2:sha256`), and `python-dotenv`.
- **Frontend.** Jinja2 templates, locally bundled Bootstrap 5 (`src/static/vendor/`), custom dark CSS (`src/static/css/`), and inline SVG charts.
- **Database, testing, and deployment.** MySQL 8.0 (`InnoDB`), `pytest`, and Docker Compose (`docker-compose.yml` plus `docker-compose.demo.yml`).

### Database connection and configuration

Connection parameters load from `.env` (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_CONNECT_TIMEOUT`). In `lib/db.py`, read operations use `with get_cursor() as (conn, cursor):` and write operations use `with transaction() as (conn, cursor):`. Each context manager calls `mysql.connector.connect(..., autocommit=False)`, opens a dictionary cursor, commits on success or rolls back on error, and closes both objects in `finally`.

---

## 4. Database design

### 4.1 Schema diagram

![Workout Tracking ER Diagram](er-diagram.png)

### 4.2 Normalization (BCNF relations)

All six relations satisfy Boyce-Codd Normal Form, where every non-trivial functional dependency `X -> Y` has a superkey on the left:

- `Users(UserID, Name, Email, PasswordHash)` with candidate keys `{UserID}` and `{Email}`.
- `Exercises(ExerciseID, Name, MuscleGroup, Equipment)` with candidate keys `{ExerciseID}` and `{Name, Equipment}`.
- `Programs(ProgramID, Name, DurationWeeks)` with candidate keys `{ProgramID}` and `{Name}`.
- `Workouts(WorkoutID, UserID, ProgramID, Date, Notes)` with primary key `{WorkoutID}`.
- `Sets(SetID, WorkoutID, ExerciseID, SetNumber, Weight, Reps)` with candidate keys `{SetID}` and `{WorkoutID, ExerciseID, SetNumber}`.
- `PersonalRecords(RecordID, UserID, ExerciseID, Weight, Reps, DateAchieved)` with primary key `{RecordID}` (`(UserID, ExerciseID)` remains non-unique so chronological milestones stay in history).

### 4.3 Entity descriptions

- **`Users`.** Stores registered lifters, unique emails, and PBKDF2-SHA256 password hashes used to authenticate and scope private training logs.
- **`Exercises`.** Shared exercise catalog pairing each movement name with its muscle group and equipment so exercise metadata is never duplicated across sets.
- **`Programs`.** Named training blocks with positive week durations, including seeded Program 1 (`"Ad-hoc Training"`) for standalone sessions so `Workouts.ProgramID` stays `NOT NULL`.
- **`Workouts`.** Individual dated training sessions belonging to one lifter and one program, holding session notes.
- **`Sets`.** Junction table resolving the many-to-many link between `Workouts` and `Exercises`, recording per-set order, weight in pounds, and reps.
- **`PersonalRecords`.** Milestone log tracking a lifter's best performances per exercise with achievement dates for dashboard cards and progression timelines.

### 4.4 Attributes, keys, constraints, and relationships

| Table | Attribute | Data Type | Keys & Constraints |
| --- | --- | --- | --- |
| **`Users`** | `UserID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `NOT NULL`, `CHECK (CHAR_LENGTH(TRIM(Name)) > 0)` |
| | `Email` | `VARCHAR(255)` | `UNIQUE (uq_users_email)`, `NOT NULL`, non-empty `CHECK` |
| | `PasswordHash` | `VARCHAR(255)` | `NOT NULL`, non-empty `CHECK` |
| **`Exercises`** | `ExerciseID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `UNIQUE (Name, Equipment)`, `NOT NULL`, non-empty `CHECK` |
| | `MuscleGroup` | `VARCHAR(50)` | `NOT NULL`, `INDEX idx_exercises_muscle_equip`, non-empty `CHECK` |
| | `Equipment` | `VARCHAR(50)` | `UNIQUE (Name, Equipment)`, `NOT NULL`, non-empty `CHECK` |
| **`Programs`** | `ProgramID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `UNIQUE (uq_programs_name)`, `NOT NULL`, non-empty `CHECK` |
| | `DurationWeeks` | `INT` | `NOT NULL`, `CHECK (DurationWeeks > 0)` |
| **`Workouts`** | `WorkoutID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `UserID` | `INT` | `FK -> Users(UserID)` (`RESTRICT` / `CASCADE`), `NOT NULL`, `INDEX idx_workouts_user_date` |
| | `ProgramID` | `INT` | `FK -> Programs(ProgramID)` (`RESTRICT` / `CASCADE`), `NOT NULL`, `INDEX idx_workouts_program` |
| | `Date` | `DATE` | `NOT NULL`, `INDEX idx_workouts_user_date` |
| | `Notes` | `VARCHAR(255)` | `NOT NULL`, non-empty `CHECK` |
| **`Sets`** | `SetID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `WorkoutID` | `INT` | `FK -> Workouts(WorkoutID)` (`ON DELETE CASCADE`), `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `INDEX idx_sets_workout` |
| | `ExerciseID` | `INT` | `FK -> Exercises(ExerciseID)` (`ON DELETE RESTRICT`), `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `INDEX idx_sets_exercise` |
| | `SetNumber` | `INT` | `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `CHECK (SetNumber > 0)` |
| | `Weight` | `DECIMAL(6,2)` | `NOT NULL`, `CHECK (Weight >= 0)` |
| | `Reps` | `INT` | `NOT NULL`, `CHECK (Reps > 0)` |
| **`PersonalRecords`** | `RecordID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `UserID` | `INT` | `FK -> Users(UserID)` (`ON DELETE CASCADE`), `NOT NULL`, `INDEX idx_pr_user_ex_date` |
| | `ExerciseID` | `INT` | `FK -> Exercises(ExerciseID)` (`ON DELETE RESTRICT`), `NOT NULL`, `INDEX idx_pr_user_ex_date` |
| | `Weight` | `DECIMAL(6,2)` | `NOT NULL`, `CHECK (Weight >= 0)` |
| | `Reps` | `INT` | `NOT NULL`, `CHECK (Reps > 0)` |
| | `DateAchieved` | `DATE` | `NOT NULL`, `INDEX idx_pr_user_ex_date` |

Relationships and cardinalities: `Users` (1:N) `Workouts` (`RESTRICT`), `Programs` (1:N) `Workouts` (`RESTRICT`), `Workouts` (1:N) `Sets` (`CASCADE`), `Exercises` (1:N) `Sets` (`RESTRICT`), `Users` (1:N) `PersonalRecords` (`CASCADE`), and `Exercises` (1:N) `PersonalRecords` (`RESTRICT`).

---

## 5. Functional requirements

### User roles and access

The system serves authenticated **Lifters**. Visitors register or sign in via `/register` and `/login`, which store `UserID` in a signed session cookie. Every private query against `Workouts`, `Sets`, `PersonalRecords`, and reports enforces `WHERE UserID = %s`, while `Exercises` and `Programs` act as shared catalogs. A coach role is planned under Future enhancements.

### Feature descriptions

| Feature | Route | Operations and behavior |
| --- | --- | --- |
| **Auth and profile** | `/register`, `/login`, `/profile`, `/logout` | Register with `pbkdf2:sha256` hash, sign in, update `Name`/`Email` in `Users`, and clear session on logout. |
| **Training dashboard** | `/dashboard` | View recent 6 sessions, monthly activity bars, lifetime muscle-group volume donut, volume trend SVG, overdue exercises, and current best PRs. |
| **Exercise library** | `/exercises`, `/exercises/<id>/edit` | Add, view, update, and delete exercises; search by name (`LIKE`), filter by `MuscleGroup` and `Equipment`, sort via allow-listed `ORDER BY`; blocks deleting referenced exercises (`RESTRICT`). |
| **Training programs** | `/programs`, `/programs/<id>/edit` | Add, view, update, and delete programs with positive week durations; shows user workout counts and blocks referenced deletes (`RESTRICT`). |
| **Log workout and auto PR** | `/workouts/new` | Validate inputs, insert `Workouts` and multiple `Sets` in one transaction, compare each set against `SELECT_CURRENT_BEST_PR` (`Weight > best`, or equal weight with `Reps > best`), and insert qualifying PR rows. |
| **Edit/delete workouts and sets** | `/workouts`, `/workouts/<id>`, `/sets/<id>/edit` | Filter/sort workout history; edit workout date/program/notes (syncing matching PR dates); append, edit, or delete sets; delete workouts (`ON DELETE CASCADE` on `Sets`) while pruning orphaned PRs and reconciling the next-best remaining set inside one transaction. |
| **Personal records** | `/personal-records` | View current best PR cards, filter per-exercise progression timelines with sparklines, log manual historical PRs, and delete individual PR rows. |
| **Reports and custom search** | `/reports` | Run weekly volume (`SUM(Weight * Reps)` with `HAVING`), monthly workout counts, workouts by program, PR history, neglected exercises (`INTERVAL %s DAY`), and multi-criteria custom set search with live SQL query previews. |

---

## 6. Non-functional requirements

- **Performance.** Six secondary indexes (`idx_sets_workout`, `idx_sets_exercise`, `idx_workouts_user_date`, `idx_workouts_program`, `idx_pr_user_ex_date`, `idx_exercises_muscle_equip`) accelerate foreign-key joins, dashboard summaries, and filtered reports.
- **Scalability.** Stateless Flask route handlers and user-indexed SQL queries (`WHERE UserID = %s`) allow adding users, workouts, and exercises without schema changes, and Docker separates the web tier from MySQL storage.
- **Security.** Passwords use Werkzeug PBKDF2-SHA256 hashes. All queries bind user values with `%s` placeholders, dynamic sorts use fixed Python allow-lists, form inputs check finiteness, string lengths, and 32-bit `INT` bounds before SQL execution, and HTML responses send `Cache-Control: no-store`.
- **Accessibility.** Templates use high-contrast dark surfaces, semantic headings and `<label>` associations, ARIA attributes on charts and icon buttons, responsive grids, and clear inline validation banners.

---

## 7. Implementation details

### Code structure

- `src/` holds the Flask factory (`app.py`), modular route blueprints (`src/routes/`), view-model and formatter helpers (`src/presenters/`), Jinja2 templates (`src/templates/`), and local static assets (`src/static/`).
- `lib/` holds database connection and error translation (`db.py`), custom exceptions (`exceptions.py`), password auth (`auth.py`), parameterized SQL constants (`queries.py`), per-table DAOs (`lib/repositories/`), and transactional services (`lib/services/`).
- `db/` holds schema DDL (`create_schema.sql`), seed inserts (`initialize_data.sql`), and verification SQL (`queries.sql`). `tests/` holds the `pytest` suite, and `scripts/` holds Docker init, disposable demo reset (`init_db.sh`), and PDF build scripts.

### Important code snippets

```python
# lib/db.py, transaction context manager and MySQL error translation (no ORM)
@contextmanager
def transaction(dictionary: bool = True) -> Iterator[tuple]:
    conn = open_connection()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield conn, cursor
        conn.commit()
    except mysql.connector.Error as err:
        try:
            conn.rollback()
        except mysql.connector.Error:
            pass
        raise translate_mysql_error(err) from err
    finally:
        cursor.close()
        if conn.is_connected():
            conn.close()
```

```python
# lib/services/workout_service.py, atomic multi-set insert + PR detection and delete PR sync
with transaction() as (_, cursor):
    cursor.execute(queries.INSERT_WORKOUT, (user_id, clean_program_id, parsed_date.isoformat(), clean_notes))
    workout_id = int(cursor.lastrowid)
    for ex_id, weight, reps in validated_sets:
        set_counters[ex_id] += 1
        cursor.execute(queries.INSERT_SET, (workout_id, ex_id, set_counters[ex_id], weight, reps))
        new_pr = evaluate_and_record_pr(cursor, user_id, ex_id, weight, reps, parsed_date)
        if new_pr:
            achieved_prs.append(new_pr)

# Inside delete_workout_for_user(): snapshot sets, cascade delete, prune orphaned PRs
with transaction() as (_, cursor):
    cursor.execute(queries.SELECT_SETS_FOR_WORKOUT_PR_SYNC, (workout_id, user_id))
    removed_sets = [(int(r["ExerciseID"]), Decimal(str(r["Weight"])), int(r["Reps"]), r["WorkoutDate"]) for r in cursor.fetchall()]
    cursor.execute(queries.DELETE_WORKOUT_FOR_USER, (workout_id, user_id))
    if cursor.rowcount == 0:
        raise NotFoundError("Workout not found.")
    if removed_sets:
        affected = prune_orphaned_prs(cursor, user_id, removed_sets)
        reconcile_best_prs_from_sets(cursor, user_id, affected)
```

### Error handling

`lib/db.py:translate_mysql_error()` separates driver connection failures (`CR_CONN_HOST_ERROR`, `CR_SERVER_GONE_ERROR`, `InterfaceError`) into `DatabaseConnectionError` (handled globally in `src/app.py` with HTTP `503` and `errors/db_error.html`) from schema constraint violations (`1062` duplicate, `1451` FK restrict, `1452` missing FK, `3819` check constraint) into `DatabaseConstraintError` (flashed inline on the form). Service and repository validators raise `ValidationError` before opening a connection, rejecting `"NaN"`, `"-0.001"`, oversized strings, and 32-bit `INT` overflows with user-readable alerts.

---

## 8. Testing and validation

### Sample data (`db/initialize_data.sql`)

The seed script populates all six tables with deterministic, realistic gym data, exceeding 15 rows per table with zero `NULL` values across all 28 columns. Sixteen lifters (all with demo password `demo1234`, including primary lifter Alex Rivera and isolation user Maya Lin) log 24 workouts and 64 sets across 24 barbell/dumbbell/bodyweight exercises and 16 programs (including `"Ad-hoc Training"`), producing 23 progressive PR milestones.

| Table | `Users` | `Exercises` | `Programs` | `Workouts` | `Sets` | `PersonalRecords` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Row count (>= 15 required)** | 16 | 24 | 16 | 24 | 64 | 23 |
| **NULL count across columns** | 0 | 0 | 0 | 0 | 0 | 0 |

### Test cases and results

All **21 automated `pytest` tests** pass against live MySQL 8.0 inside Docker (`21 passed in 2.38s` on `workout_tracker_demo`) and in the host `.venv` (`21 passed in 2.48s` on `workout_tracker`), plus end-to-end headless browser checks. Full logs live in `docs/test-log.md`.

| Test area | Representative test cases verified | Result |
| --- | --- | --- |
| **Database & 503 resilience** | `SELECT 1` connectivity; bad-port `DatabaseConnectionError`; stopped MySQL returns HTTP `503` (`"Cannot Reach MySQL Server"`) and recovers to `200`. | PASS |
| **Auth & user isolation** | Unauthenticated `/dashboard` redirects to `/login`; duplicate email blocked; Maya (`UserID=2`) gets `NotFoundError` / redirect when viewing or deleting Alex's (`UserID=1`) workouts. | PASS |
| **Exercises & Programs CRUD** | Create, search, filter, sort, update, and delete; deleting referenced Exercise #1 or Program #1 blocked by FK `RESTRICT` (`1451`). | PASS |
| **Workouts, sets & PR sync** | Multi-set insert + auto PR (`275 x 3`); set edit updates volume (`840`) and prunes replaced PR; workout date edit syncs `DateAchieved`; workout delete cascades `Sets` and removes orphaned PRs from `/dashboard`; bad child set rolls back workout header. | PASS |
| **Reports & custom SQL** | Weekly volume (`GROUP BY`/`HAVING`), monthly counts, program sessions, PR history, neglected exercises, custom search (`9` leg sets `>= 200 lb`), and non-finite query params (`NaN`/`inf`/`-5`). | PASS |
| **Validation, seed & security** | Rejects `"NaN"`, `"-0.001"`, `reps <= 0`, `reps > 2147483647`, invalid `program_id`; `INFORMATION_SCHEMA` proves 0 nullable columns, `>= 15` rows/table, 0 `NULL`s; SQLi payloads neutralized; `Cache-Control: no-store` present. | PASS |

---

## 9. Challenges and solutions

- **Keeping `Workouts.ProgramID` non-nullable for standalone workouts.** Rather than making `ProgramID` nullable, `Programs` seeds `"Ad-hoc Training"` (`ProgramID = 1`) for standalone sessions so all 28 columns stay `NOT NULL`.
- **Avoiding macOS port 5000 conflicts.** macOS ControlCenter binds TCP port `5000`, so `docker-compose.yml` maps `${APP_PORT:-5050}:5000` while keeping container port `5000` standard.
- **Keeping `PersonalRecords` accurate after set edits or workout deletes.** Because `PersonalRecords` intentionally has no FK to `Sets`, deleting or editing a PR-earning workout initially left ghost PRs on the dashboard. We added transactional orphan-PR pruning, best-set reconciliation, date syncing in `lib/services/pr_service.py`, and `Cache-Control: no-store` headers in `src/app.py`.
- **Preventing silent edge-case 500s at input boundaries.** Moving finiteness checks before `Decimal.quantize()`, capping integers to signed 32-bit MySQL `INT`, and validating string lengths and `/reports` floats eliminated driver-level 500 errors.

---

## 10. Future enhancements

- Add `Coaches` and `CoachAssignments` tables so coaches can review workouts and volume trends for assigned lifters.
- Add interactive progression charts on the dashboard for weekly tonnage and estimated 1RM curves.
- Add per-user `kg` and `lb` unit preferences alongside CSV and JSON workout exports, and add `SELECT ... FOR UPDATE` row locks if scaling to concurrent multi-session writes per account.

---

## 11. Conclusion and reflections

### Summary

The Workout Tracking Database System meets every functional, schema, and engineering objective: a six-table BCNF MySQL 8.0 database with zero `NULL` values and 16 to 64 seeded rows per table, direct parameterized SQL through `mysql-connector-python` without an ORM, a dark three-tier Flask web app with transactional PR synchronization, and 21 passing automated tests running in Docker.

### Individual reflections

- **Sujan Nandikol Sunilkumar.** Shaping the ER schema to satisfy Boyce-Codd Normal Form and wiring it to the dark-theme Flask templates showed how much validation work schema rules handle on their own. Standardizing foreign keys (`ON DELETE CASCADE` and `ON DELETE RESTRICT`), `"Ad-hoc Training"` as a non-`NULL` default program, and `WHERE UserID = %s` scoping kept behavior consistent across every page. In future projects, adding automated HTTP validation tests earlier in UI development would catch edge inputs even faster.
- **Arnav Gupta.** Writing raw `%s`-parameterized SQL directly on `mysql-connector-python` cursors gave full control over multi-step transactions, MySQL error translation, and deterministic seed scripts. Fixing orphaned PR rows after workout deletions highlighted how denormalized history tables need explicit transactional reconciliation alongside foreign-key cascades. Pairing the 21-test suite with repeatable demo reset scripts kept verification reliable before every commit.

---

## 12. Appendices

### A. Database schema SQL (condensed from `db/create_schema.sql`)

Full runnable scripts live at `db/create_schema.sql`, `db/initialize_data.sql`, and `db/queries.sql`.

```sql
CREATE TABLE Users (
  UserID INT AUTO_INCREMENT PRIMARY KEY, Name VARCHAR(100) NOT NULL,
  Email VARCHAR(255) NOT NULL, PasswordHash VARCHAR(255) NOT NULL,
  CONSTRAINT uq_users_email UNIQUE (Email),
  CONSTRAINT chk_users_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_users_email_nonempty CHECK (CHAR_LENGTH(TRIM(Email)) > 0),
  CONSTRAINT chk_users_hash_nonempty CHECK (CHAR_LENGTH(TRIM(PasswordHash)) > 0)
) ENGINE=InnoDB;

CREATE TABLE Exercises (
  ExerciseID INT AUTO_INCREMENT PRIMARY KEY, Name VARCHAR(100) NOT NULL,
  MuscleGroup VARCHAR(50) NOT NULL, Equipment VARCHAR(50) NOT NULL,
  CONSTRAINT uq_exercises_name_equipment UNIQUE (Name, Equipment),
  CONSTRAINT chk_exercises_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_exercises_muscle_nonempty CHECK (CHAR_LENGTH(TRIM(MuscleGroup)) > 0),
  CONSTRAINT chk_exercises_equipment_nonempty CHECK (CHAR_LENGTH(TRIM(Equipment)) > 0)
) ENGINE=InnoDB;

CREATE TABLE Programs (
  ProgramID INT AUTO_INCREMENT PRIMARY KEY, Name VARCHAR(100) NOT NULL, DurationWeeks INT NOT NULL,
  CONSTRAINT uq_programs_name UNIQUE (Name),
  CONSTRAINT chk_programs_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_programs_duration_positive CHECK (DurationWeeks > 0)
) ENGINE=InnoDB;
```

```sql
CREATE TABLE Workouts (
  WorkoutID INT AUTO_INCREMENT PRIMARY KEY, UserID INT NOT NULL, ProgramID INT NOT NULL,
  Date DATE NOT NULL, Notes VARCHAR(255) NOT NULL,
  CONSTRAINT chk_workouts_notes_nonempty CHECK (CHAR_LENGTH(TRIM(Notes)) > 0),
  CONSTRAINT fk_workouts_user FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_workouts_program FOREIGN KEY (ProgramID) REFERENCES Programs(ProgramID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Sets (
  SetID INT AUTO_INCREMENT PRIMARY KEY, WorkoutID INT NOT NULL, ExerciseID INT NOT NULL,
  SetNumber INT NOT NULL, Weight DECIMAL(6,2) NOT NULL, Reps INT NOT NULL,
  CONSTRAINT uq_sets_workout_exercise_setnum UNIQUE (WorkoutID, ExerciseID, SetNumber),
  CONSTRAINT chk_sets_setnumber_positive CHECK (SetNumber > 0),
  CONSTRAINT chk_sets_weight_nonnegative CHECK (Weight >= 0),
  CONSTRAINT chk_sets_reps_positive CHECK (Reps > 0),
  CONSTRAINT fk_sets_workout FOREIGN KEY (WorkoutID) REFERENCES Workouts(WorkoutID) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_sets_exercise FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE PersonalRecords (
  RecordID INT AUTO_INCREMENT PRIMARY KEY, UserID INT NOT NULL, ExerciseID INT NOT NULL,
  Weight DECIMAL(6,2) NOT NULL, Reps INT NOT NULL, DateAchieved DATE NOT NULL,
  CONSTRAINT chk_pr_weight_nonnegative CHECK (Weight >= 0),
  CONSTRAINT chk_pr_reps_positive CHECK (Reps > 0),
  CONSTRAINT fk_pr_user FOREIGN KEY (UserID) REFERENCES Users(UserID) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_pr_exercise FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
```

### B. Sample CRUD and analytical SQL queries (`lib/queries.py`)

```sql
-- SELECT (Weekly Volume by Muscle Group)
SELECT YEARWEEK(w.Date, 1) AS YearWeek, e.MuscleGroup,
       COUNT(*) AS TotalSets, SUM(s.Reps) AS TotalReps, SUM(s.Weight * s.Reps) AS TotalVolume
FROM Sets s JOIN Workouts w ON s.WorkoutID = w.WorkoutID JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = %s GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup HAVING SUM(s.Weight * s.Reps) >= %s
ORDER BY YearWeek DESC, TotalVolume DESC;

-- INSERT (Workout header and child set)
INSERT INTO Workouts (UserID, ProgramID, Date, Notes) VALUES (%s, %s, %s, %s);
INSERT INTO Sets (WorkoutID, ExerciseID, SetNumber, Weight, Reps) VALUES (%s, %s, %s, %s, %s);

-- UPDATE (Ownership-scoped set edit)
UPDATE Sets s JOIN Workouts w ON s.WorkoutID = w.WorkoutID
SET s.ExerciseID = %s, s.SetNumber = %s, s.Weight = %s, s.Reps = %s
WHERE s.SetID = %s AND w.UserID = %s;

-- DELETE (Ownership-scoped workout delete; cascades Sets, followed by orphan PR cleanup)
DELETE FROM Workouts WHERE WorkoutID = %s AND UserID = %s;
DELETE FROM PersonalRecords WHERE UserID = %s AND ExerciseID = %s AND Weight = %s AND Reps = %s AND DateAchieved = %s;
```

### C. Quick setup summary

Copy `.env.example` to `.env`, run `docker compose up --build -d`, and open `http://localhost:5050` using demo account `alex.rivera@example.com` / `demo1234`. Run `docker compose exec app pytest -v` to verify all 21 tests.
