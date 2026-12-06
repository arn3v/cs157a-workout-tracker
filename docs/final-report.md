<!-- Keep final exported PDF strictly at or below 10 pages. -->

# Workout Tracking Database System — Final Project Report

**Course:** CS 157A — Introduction to Database Management Systems, Section 04  
**Semester:** Fall 2026 — San José State University  
**Instructor:** Dr. Tahereh Arabghalizi (`tahereh.arabghalizi@sjsu.edu`)  
**Presentation Date:** December 2, 2026 | **Submission Deadline:** December 7, 2026  

**Team Members:**

- **Sujan Nandikol Sunilkumar** — Student ID: `017872517` — `sujan.nandikolsunilkumar@sjsu.edu`
- **Arnav Gupta** — Student ID: `018093374` — `arnav.gupta@sjsu.edu`

---

## 1. Introduction

Strength athletes and everyday gym lifters routinely track exercises, weights, repetitions, and personal records (PRs) across multi-week training cycles. Spreadsheets and paper notebooks make longitudinal analysis error-prone: querying weekly muscle-group volume, tracking historical PR milestones, or searching past heavy sets across workouts requires structured relational queries.

The **Workout Tracking Database System** solves this problem using a laptop-runnable **three-tier web application** backed by **MySQL 8.0** and written in **Python 3.12** using **Flask 3** and the direct **`mysql-connector-python`** driver (no ORM). Every database table enforces **Boyce–Codd Normal Form (BCNF)**, disallows `NULL` values across all 28 attributes, and is seeded with at least 15 records per table.

---

## 2. Objectives

1. **Design a BCNF Relational Schema:** Model `Users`, `Exercises`, `Programs`, `Workouts`, `Sets`, and `PersonalRecords` with strict primary keys, foreign keys, `UNIQUE`, `CHECK`, and `NOT NULL` constraints.
2. **Build a Three-Tier Architecture Without an ORM:** Separate the Flask HTML presentation tier (`src/`), Python DAO/service logic (`lib/`), and MySQL 8.0 data tier (`db/`), executing all SQL explicitly via `mysql-connector-python`.
3. **Support Complete CRUD and Search/Filter/Sort:** Allow authenticated lifters to create, view, update, and delete records across the schema, filter and sort exercises and workouts, and run multi-criteria custom set searches.
4. **Automate Personal Record Detection and Analytics:** Automatically append `PersonalRecords` milestones when a logged or edited set beats prior performance, and generate weekly volume, PR history, monthly workout count, program session, and neglected-exercise reports.
5. **Validate Integrity and Resilience:** Confirm zero-`NULL` seed rules, transactional rollback, cross-user SQL isolation, SQL-injection safety, and graceful HTTP 503 handling when MySQL is unavailable.

---

## 3. System Architecture

The application follows a clean three-tier architecture packaged with Docker Compose (`mysql:8.0` and `python:3.12-slim`) alongside a documented local MySQL fallback.

![Three-Tier System Architecture](architecture-diagram.png)

### Tier Breakdown and Direct DB Connection Lifecycle

- **Presentation Tier (`src/`):** Flask 3 blueprints (`src/routes/`, including `auth`, `main`, `exercises`, `programs`, `workouts`, `pr`, and `reports`) paired with presenter/formatter modules (`src/presenters/`) render Jinja2 HTML templates styled with locally bundled Bootstrap 5 (`src/static/vendor/`), a dark-theme CSS design system (`src/static/css/`), and inline SVG training visualizations. Authenticated routes use `@login_required` over signed session cookies (`FLASK_SECRET_KEY`).
- **Application Logic & DAO Tier (`lib/`):** Business services (`lib/services/`) coordinate multi-step transactions and PR rules; repositories (`lib/repositories/`) execute commented, parameterized `%s` SQL stored in `lib/queries.py`. No ORM or query builder hides SQL.
- **Data Tier (`db/`):** MySQL 8.0 (`InnoDB`, `utf8mb4`) stores the six BCNF tables, secondary indexes, and seeded rows.
- **Connection Lifecycle (`lib/db.py`):** Settings load from `.env` (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`). Read queries use `with get_cursor() as (conn, cursor):`, and writes use `with transaction() as (conn, cursor):`. Each context manager calls `mysql.connector.connect(..., autocommit=False)`, executes parameterized SQL on a dictionary cursor, calls `conn.commit()` on success or `conn.rollback()` on failure, and closes both cursor and connection in `finally`. `translate_mysql_error()` converts driver errors into `DatabaseConnectionError` (rendered as HTTP 503) or `DatabaseConstraintError` (displayed as form feedback).

---

## 4. Database Design

### 4.1 Entity-Relationship Diagram (BCNF)

![Workout Tracking ER Diagram](er-diagram.png)

**Deviations from Proposal Diagram:** (1) All columns are strictly `NOT NULL`, including `Workouts.ProgramID` (standalone sessions reference the seeded `"Ad-hoc Training"` program rather than `NULL`); (2) `Programs.Name` adds `UNIQUE`; (3) schema normalization is explicitly stated at **BCNF** per final course specifications.

### 4.2 Normalization Justification (BCNF)

Every relation satisfies Boyce–Codd Normal Form (`X → Y` implies `X` is a superkey):
- **`Users`:** `UserID -> Name, Email, PasswordHash` and `Email -> UserID, Name, PasswordHash` (both `UserID` and `Email` are candidate keys).
- **`Exercises`:** `ExerciseID -> Name, MuscleGroup, Equipment` and `(Name, Equipment) -> ExerciseID, MuscleGroup` (both are candidate keys). `MuscleGroup` and `Equipment` are stored once on `Exercises`, preventing transitive dependencies in `Sets` or `PersonalRecords`.
- **`Programs`:** `ProgramID -> Name, DurationWeeks` and `Name -> ProgramID, DurationWeeks` (both candidate keys).
- **`Workouts`:** `WorkoutID -> UserID, ProgramID, Date, Notes` (`WorkoutID` is the primary key).
- **`Sets`:** `SetID -> WorkoutID, ExerciseID, SetNumber, Weight, Reps` and `(WorkoutID, ExerciseID, SetNumber) -> SetID, Weight, Reps` (both candidate keys).
- **`PersonalRecords`:** `RecordID -> UserID, ExerciseID, Weight, Reps, DateAchieved` (`RecordID` is the primary key; `(UserID, ExerciseID)` is intentionally non-unique to retain historical milestones).

### 4.3 Complete Relational Schema (Attributes, Types, Keys, Constraints)

| Table | Attribute | Data Type | Keys & Constraints |
| --- | --- | --- | --- |
| **`Users`** | `UserID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `NOT NULL`, `CHECK (CHAR_LENGTH(TRIM(Name)) > 0)` |
| | `Email` | `VARCHAR(255)` | `UNIQUE (uq_users_email)`, `NOT NULL`, `CHECK (TRIM > 0)` |
| | `PasswordHash` | `VARCHAR(255)` | `NOT NULL`, `CHECK (CHAR_LENGTH(TRIM(PasswordHash)) > 0)` |
| **`Exercises`** | `ExerciseID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `UNIQUE (Name, Equipment)` (`uq_exercises_name_equipment`), `NOT NULL`, non-empty `CHECK` |
| | `MuscleGroup` | `VARCHAR(50)` | `NOT NULL`, `INDEX idx_exercises_muscle_equip`, non-empty `CHECK` |
| | `Equipment` | `VARCHAR(50)` | `UNIQUE (Name, Equipment)`, `NOT NULL`, non-empty `CHECK` |
| **`Programs`** | `ProgramID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `Name` | `VARCHAR(100)` | `UNIQUE (uq_programs_name)`, `NOT NULL`, non-empty `CHECK` |
| | `DurationWeeks` | `INT` | `NOT NULL`, `CHECK (DurationWeeks > 0)` |
| **`Workouts`** | `WorkoutID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `UserID` | `INT` | `FK -> Users(UserID)` (`ON DELETE RESTRICT ON UPDATE CASCADE`), `NOT NULL`, `INDEX idx_workouts_user_date` |
| | `ProgramID` | `INT` | `FK -> Programs(ProgramID)` (`ON DELETE RESTRICT ON UPDATE CASCADE`), `NOT NULL`, `INDEX idx_workouts_program` |
| | `Date` | `DATE` | `NOT NULL`, `INDEX idx_workouts_user_date` |
| | `Notes` | `VARCHAR(255)` | `NOT NULL`, `CHECK (CHAR_LENGTH(TRIM(Notes)) > 0)` |
| **`Sets`** | `SetID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `WorkoutID` | `INT` | `FK -> Workouts(WorkoutID)` (`ON DELETE CASCADE ON UPDATE CASCADE`), `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `INDEX idx_sets_workout` |
| | `ExerciseID` | `INT` | `FK -> Exercises(ExerciseID)` (`ON DELETE RESTRICT ON UPDATE CASCADE`), `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `INDEX idx_sets_exercise` |
| | `SetNumber` | `INT` | `UNIQUE (WorkoutID, ExerciseID, SetNumber)`, `NOT NULL`, `CHECK (SetNumber > 0)` |
| | `Weight` | `DECIMAL(6,2)` | `NOT NULL`, `CHECK (Weight >= 0)` |
| | `Reps` | `INT` | `NOT NULL`, `CHECK (Reps > 0)` |
| **`PersonalRecords`** | `RecordID` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL` |
| | `UserID` | `INT` | `FK -> Users(UserID)` (`ON DELETE CASCADE ON UPDATE CASCADE`), `NOT NULL`, `INDEX idx_pr_user_ex_date` |
| | `ExerciseID` | `INT` | `FK -> Exercises(ExerciseID)` (`ON DELETE RESTRICT ON UPDATE CASCADE`), `NOT NULL`, `INDEX idx_pr_user_ex_date` |
| | `Weight` | `DECIMAL(6,2)` | `NOT NULL`, `CHECK (Weight >= 0)` |
| | `Reps` | `INT` | `NOT NULL`, `CHECK (Reps > 0)` |
| | `DateAchieved` | `DATE` | `NOT NULL`, `INDEX idx_pr_user_ex_date` |

### 4.4 Relationships & Cardinalities

- `Users` (1) : (N) `Workouts` — each user logs many workouts (`RESTRICT` delete).
- `Programs` (1) : (N) `Workouts` — each program structures many workouts (`RESTRICT` delete).
- `Workouts` (1) : (N) `Sets` — each workout contains many sets (`CASCADE` delete removes sets when workout is deleted).
- `Exercises` (1) : (N) `Sets` — each exercise appears in many sets (`RESTRICT` prevents deleting referenced exercises).
- `Users` (1) : (N) `PersonalRecords` — each user earns many PR milestones (`CASCADE` delete).
- `Exercises` (1) : (N) `PersonalRecords` — each exercise tracks many PR milestones (`RESTRICT` delete).

---

## 5. Functional Requirements

**User Role & Access Control:** The system serves authenticated **Lifters**. Visitors authenticate via `/login` or `/register` (PBKDF2-SHA256 passwords in `Users`). Session cookies store `UserID`, and every workout, set, PR, and analytics SQL query enforces `WHERE UserID = %s`. (A secondary coach role is deferred to Future Enhancements.)

| Feature | User & Access | Process | Inputs | Outputs |
| --- | --- | --- | --- | --- |
| **Register / Login / Profile** | Lifter via `/register`, `/login`, `/profile` | Hash password (`pbkdf2:sha256`), verify hash, update `Users` | Name, Email, Password | Authenticated session cookie; updated profile |
| **Dashboard (View)** | Signed-in Lifter via `/dashboard` | Query latest 6 workouts (`Workouts` + `Programs` + `Sets` aggregate) and best PR per exercise | Session `UserID` | Summary counts, recent sessions table, current PRs |
| **Exercise Library (CRUD + Search/Filter/Sort)** | Signed-in Lifter via `/exercises` | Dynamic parameterized `SELECT` with `LIKE`, `MuscleGroup`, `Equipment`, allow-listed `ORDER BY`; `INSERT`/`UPDATE`/`DELETE` | Search term, muscle, equipment, sort key; exercise attributes | Filtered exercise table; FK protection message on referenced delete |
| **Programs (CRUD)** | Signed-in Lifter via `/programs` | List programs with user session counts; `INSERT`/`UPDATE`/`DELETE` | Program `Name`, `DurationWeeks > 0` | Program table; workout filter links |
| **Log Workout (Add + Auto PR)** | Signed-in Lifter via `/workouts/new` | Single transaction: validate program, insert `Workouts`, insert `N` `Sets`, evaluate PR rule (`Weight > best` or `Weight = best` and `Reps > best`) | `Date`, `ProgramID`, `Notes`, array of `(ExerciseID, Weight, Reps)` | Saved workout detail view + `"New PR achieved!"` alerts |
| **Edit / Delete Workout & Sets** | Signed-in Lifter via `/workouts`, `/workouts/<id>`, `/sets/<id>/edit` | Ownership-checked `UPDATE`/`DELETE` on `Workouts` and `Sets`; workout delete cascades sets | `WorkoutID` / `SetID`, updated `Weight`, `Reps`, `SetNumber`, `Notes` | Updated row display or verified removal from history |
| **Reports & Custom SQL Search** | Signed-in Lifter via `/reports` | Execute `JOIN`/`GROUP BY`/`HAVING` reports + multi-criteria set search | Date range, min weight, muscle group, exercise query, sort key, min volume, neglected-day window | Weekly volume (`SUM(Weight * Reps)`), PR history, monthly counts, program sessions, matching sets |

---

## 6. Non-Functional Requirements (Optional Summary)

- **Security:** Passwords use Werkzeug PBKDF2-SHA256 hashing; all SQL uses `%s` driver parameter binding and allow-listed `ORDER BY` mappings; SQL queries scope private data by session `UserID`.
- **Reliability:** Unreachable MySQL triggers `DatabaseConnectionError` and renders an HTTP 503 error page rather than an unhandled stack trace.
- **Data Integrity:** All 28 columns enforce `NOT NULL`; `CHECK`, `UNIQUE`, and `FOREIGN KEY` constraints enforce valid ranges and referential integrity at the database tier.
- **Portability:** Runs in one command via `docker compose up --build -d` or locally on Python 3.12 + MySQL 8.0.

---

## 7. Implementation Details

The codebase separates presentation (`src/`), application logic/DAO (`lib/`), SQL DDL/DML (`db/`), and automated verification (`tests/`). Below are key excerpts showing direct parameterized SQL, transaction management, and connection error handling.

```python
# lib/db.py — Explicit transaction lifecycle and error translation (no ORM)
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
# lib/services/workout_service.py — Atomic multi-set workout insert + PR detection
with transaction() as (_, cursor):
    cursor.execute(queries.INSERT_WORKOUT, (user_id, clean_program_id, parsed_date.isoformat(), clean_notes))
    workout_id = int(cursor.lastrowid)
    for ex_id, weight, reps in validated_sets:
        set_counters[ex_id] += 1
        cursor.execute(queries.INSERT_SET, (workout_id, ex_id, set_counters[ex_id], weight, reps))
        new_pr = evaluate_and_record_pr(cursor, user_id, ex_id, weight, reps, parsed_date)
        if new_pr:
            achieved_prs.append(new_pr)
```

---

## 8. Testing and Validation

All tests run against the live Docker `mysql:8.0` container (`20 passed in 1.97s` inside Docker on `workout_tracker_demo` and `3.02s` on host `.venv` on `workout_tracker`). Full logs reside in `docs/test-log.md`.

### 8.1 Seed Dataset Integrity Audit (`db/initialize_data.sql`)

| Table | `Users` | `Exercises` | `Programs` | `Workouts` | `Sets` | `PersonalRecords` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Row Count (>= 15 required)** | 16 | 24 | 16 | 24 | 64 | 23 |
| **NULL Values Across Columns** | 0 | 0 | 0 | 0 | 0 | 0 |

### 8.2 Verification Summary

| Check | Outcome | Evidence |
| --- | --- | --- |
| Schema & Constraint Enforcement | PASS | `Reps <= 0` rejected (`chk_sets_reps_positive`); orphan FK rejected (`1452`); `DELETE Exercises` rejected (`1451`); `DELETE Workouts` cascaded to `Sets`. |
| Automated Test Suite (`pytest`) | PASS (20/20) | Covers CRUD on all 6 tables, PR tie-break rule, transaction rollback, cross-user HTTP & DAO isolation, SQLi immunity, and 0-NULL check. |
| Live Docker Demo Path (x2) | PASS | Login -> Dashboard -> Exercise Filter -> Log Workout (`275 x 3` Squat PR alert) -> Edit Set -> Delete Workout -> Custom Search. |
| MySQL Failure Resilience | PASS | Stopping MySQL (`docker compose stop mysql`) yielded HTTP `503` with `"Cannot Reach MySQL Server"`; restarting restored `200 OK`. |

---

## 9. Challenges and Solutions

- **Non-Nullable `Workouts.ProgramID` for Ad-Hoc Sessions:** To enforce zero `NULL` fields across all tables without losing standalone sessions, `Programs` is seeded with `"Ad-hoc Training"` (`ProgramID = 1`), assigned whenever a user does not follow a named program block.
- **macOS Port 5000 Conflict:** macOS ControlCenter (AirPlay Receiver) listens on TCP port `5000`. Mapping `${APP_PORT:-5050}:5000` in `docker-compose.yml` prevents startup collisions while keeping the container internal port standard.
- **Atomic Multi-Set Logging & Consistent PRs:** Logging a multi-set workout and updating `PersonalRecords` share a single `transaction()` cursor so a failed `CHECK` or `FK` constraint on a later set rolls back the entire session cleanly.

---

## 10. Future Enhancements

- Add a `Coaches` / `CoachAssignments` extension allowing coaches to review assigned lifters' workouts and volume trends.
- Add interactive progression charts (e.g., weekly tonnage and estimated 1RM curves) on the dashboard.
- Support `kg` / `lb` unit preferences per user and CSV/JSON workout export.

---

## 11. Conclusion and Reflections

### Conclusion

The Workout Tracking Database System satisfies all functional, relational, and architectural requirements: a six-table BCNF MySQL 8.0 schema with zero `NULL` values and 15+ seeded rows per table, direct SQL CRUD and reporting through `mysql-connector-python`, a responsive three-tier Flask web interface, and 20 passing automated tests runnable via Docker Compose.

### Individual Reflections

- **Sujan Nandikol Sunilkumar:** Designing the ER schema to reach Boyce–Codd Normal Form and mapping it onto a dark three-tier Flask interface showed how database constraints simplify application code. Keeping foreign keys (`ON DELETE CASCADE` and `ON DELETE RESTRICT`), `NOT NULL` defaults such as `"Ad-hoc Training"`, and user-scoped queries consistent across the UI and backend made every screen behave predictably.
- **Arnav Gupta:** Working directly with `mysql-connector-python`, parameterized SQL queries, and deterministic seed data reinforced how transactions and schema constraints protect data quality before errors ever reach the interface. Writing the 20-test automated suite and repeatable demo reset scripts made it straightforward to verify rollback behavior, cross-user isolation, and custom multi-table reporting.

---

## 12. Appendices (Selected Excerpts)

Full scripts are included in the repository at `db/create_schema.sql`, `db/initialize_data.sql`, and `db/queries.sql`.

```sql
-- Excerpt from db/create_schema.sql (Junction table Sets)
CREATE TABLE Sets (
  SetID INT AUTO_INCREMENT PRIMARY KEY,
  WorkoutID INT NOT NULL, ExerciseID INT NOT NULL,
  SetNumber INT NOT NULL, Weight DECIMAL(6,2) NOT NULL, Reps INT NOT NULL,
  CONSTRAINT uq_sets_workout_exercise_setnum UNIQUE (WorkoutID, ExerciseID, SetNumber),
  CONSTRAINT chk_sets_setnumber_positive CHECK (SetNumber > 0),
  CONSTRAINT chk_sets_weight_nonnegative CHECK (Weight >= 0),
  CONSTRAINT chk_sets_reps_positive CHECK (Reps > 0),
  CONSTRAINT fk_sets_workout FOREIGN KEY (WorkoutID) REFERENCES Workouts(WorkoutID) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_sets_exercise FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
```

```sql
-- Excerpt from db/queries.sql (Weekly Volume by Muscle Group)
SELECT YEARWEEK(w.Date, 1) AS YearWeek, e.MuscleGroup,
       COUNT(*) AS TotalSets, SUM(s.Reps) AS TotalReps, SUM(s.Weight * s.Reps) AS TotalVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = 1
GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup
ORDER BY YearWeek DESC, TotalVolume DESC;
```
