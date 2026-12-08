<!-- Keep final exported PDF strictly at or below 10 pages. -->

# Workout Tracking Database System final project report

**Course.** CS 157A, Introduction to Database Management Systems, Section 04.  
**Semester.** Fall 2026 at San José State University.  
**Instructor.** Dr. Tahereh Arabghalizi (`tahereh.arabghalizi@sjsu.edu`).  
**Schedule.** Presentation on December 2, 2026, final submission on December 7, 2026.  

**Team members:**

- **Sujan Nandikol Sunilkumar**, Student ID `017872517`, `sujan.nandikolsunilkumar@sjsu.edu`
- **Arnav Gupta**, Student ID `018093374`, `arnav.gupta@sjsu.edu`

---

## 1. Introduction

Strength athletes and gym lifters track exercises, weights, reps, and personal records (PRs) across multi-week training cycles. Spreadsheets and paper notebooks make multi-week analysis error-prone. Calculating weekly muscle volume, browsing PR progressions, or filtering past heavy sets requires structured relational queries.

The Workout Tracking Database System solves this with a three-tier web application running on Python 3.12, Flask 3, and MySQL 8.0 through the direct `mysql-connector-python` driver with no ORM. All six database tables satisfy Boyce-Codd Normal Form (BCNF), enforce `NOT NULL` on all 28 columns, and ship with at least 15 rows per table.

---

## 2. Objectives

1. **Design a BCNF relational schema.** Model `Users`, `Exercises`, `Programs`, `Workouts`, `Sets`, and `PersonalRecords` with primary keys, foreign keys, `UNIQUE`, `CHECK`, and `NOT NULL` constraints.
2. **Build a three-tier architecture without an ORM.** Separate Flask HTML rendering (`src/`), Python DAO and service logic (`lib/`), and MySQL 8.0 storage (`db/`), running all SQL directly through `mysql-connector-python`.
3. **Support full CRUD and search.** Let signed-in lifters create, view, update, and delete rows across the schema, filter and sort exercises and workouts, and run multi-criteria set searches.
4. **Automate PR tracking and training reports.** Append `PersonalRecords` milestones when a saved or edited set beats prior performance, and generate weekly volume, PR history, monthly workout count, program session, and neglected-exercise reports.
5. **Verify data integrity and failure handling.** Prove zero-`NULL` seed data, transactional rollback, user-scoped SQL isolation, SQL-injection defense, and HTTP 503 error pages when MySQL stops.

---

## 3. System architecture

The project uses a three-tier design packaged with Docker Compose (`mysql:8.0` and `python:3.12-slim`) plus a documented local MySQL setup.

![Three-Tier System Architecture](architecture-diagram.png)

### Tier breakdown and direct DB connection lifecycle

- **Presentation tier (`src/`).** Flask 3 blueprints (`auth`, `main`, `exercises`, `programs`, `workouts`, `pr`, and `reports` under `src/routes/`) work with formatters in `src/presenters/` to render Jinja2 HTML templates. Templates use bundled Bootstrap 5 (`src/static/vendor/`), custom dark CSS (`src/static/css/`), and inline SVG charts. Protected routes enforce `@login_required` with signed session cookies (`FLASK_SECRET_KEY`).
- **Application logic and DAO tier (`lib/`).** Services (`lib/services/`) coordinate multi-step transactions and PR rules. Repositories (`lib/repositories/`) run commented, `%s`-parameterized SQL queries from `lib/queries.py` without an ORM or query builder.
- **Data tier (`db/`).** MySQL 8.0 (`InnoDB`, `utf8mb4`) stores all six BCNF tables, secondary indexes, and seeded rows.
- **Connection lifecycle (`lib/db.py`).** Connection settings load from `.env` (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`). Reads open `with get_cursor() as (conn, cursor):` and writes open `with transaction() as (conn, cursor):`. Each context manager calls `mysql.connector.connect(..., autocommit=False)`, opens a dictionary cursor, commits on success or rolls back on error, and closes both objects in `finally`. `translate_mysql_error()` maps MySQL failures into `DatabaseConnectionError` for HTTP 503 screens or `DatabaseConstraintError` for inline form alerts.

---

## 4. Database design

### 4.1 Entity-Relationship diagram

![Workout Tracking ER Diagram](er-diagram.png)

Changes from the proposal diagram:

- Every column is `NOT NULL`, including `Workouts.ProgramID`, which links unprogrammed sessions to a seeded `"Ad-hoc Training"` row rather than using `NULL`.
- `Programs.Name` enforces a `UNIQUE` constraint.
- Normalization is documented at Boyce-Codd Normal Form (BCNF) to match final course requirements.

### 4.2 Normalization justification

Every relation satisfies Boyce-Codd Normal Form, where `X -> Y` holds only when `X` is a superkey:

- **`Users`.** `UserID -> Name, Email, PasswordHash` and `Email -> UserID, Name, PasswordHash`. Both `UserID` and `Email` are candidate keys.
- **`Exercises`.** `ExerciseID -> Name, MuscleGroup, Equipment` and `(Name, Equipment) -> ExerciseID, MuscleGroup`. Both determinants are candidate keys. Storing `MuscleGroup` and `Equipment` on `Exercises` prevents transitive dependencies inside `Sets` and `PersonalRecords`.
- **`Programs`.** `ProgramID -> Name, DurationWeeks` and `Name -> ProgramID, DurationWeeks`. Both determinants are candidate keys.
- **`Workouts`.** `WorkoutID -> UserID, ProgramID, Date, Notes`. `WorkoutID` is the primary key.
- **`Sets`.** `SetID -> WorkoutID, ExerciseID, SetNumber, Weight, Reps` and `(WorkoutID, ExerciseID, SetNumber) -> SetID, Weight, Reps`. Both determinants are candidate keys.
- **`PersonalRecords`.** `RecordID -> UserID, ExerciseID, Weight, Reps, DateAchieved`. `RecordID` is the primary key, while `(UserID, ExerciseID)` stays non-unique so historical milestones remain in the table.

### 4.3 Complete relational schema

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

### 4.4 Relationships and cardinalities

- `Users` 1 to N `Workouts`. One user logs many workouts (`RESTRICT` delete).
- `Programs` 1 to N `Workouts`. One program structures many workouts (`RESTRICT` delete).
- `Workouts` 1 to N `Sets`. Deleting a workout deletes its child sets (`CASCADE` delete).
- `Exercises` 1 to N `Sets`. Referenced exercises cannot be deleted (`RESTRICT` delete).
- `Users` 1 to N `PersonalRecords`. Deleting a user deletes their PR rows (`CASCADE` delete).
- `Exercises` 1 to N `PersonalRecords`. Referenced exercises stay protected (`RESTRICT` delete).

---

## 5. Functional requirements

The application serves authenticated Lifters through `/login` and `/register`, storing PBKDF2-SHA256 hashes in `Users`. Signed session cookies hold `UserID`, and workout, set, PR, and report SQL queries filter with `WHERE UserID = %s`. A coach role is listed under Future enhancements.

| Feature | Route | Process | Inputs | Outputs |
| --- | --- | --- | --- | --- |
| **Register, login, profile** | `/register`, `/login`, `/profile` | Hash and verify password with `pbkdf2:sha256`, update `Users` | Name, Email, Password | Signed session cookie and updated profile |
| **Dashboard** | `/dashboard` | Query latest 6 workouts across `Workouts`, `Programs`, and `Sets` plus best PR per exercise | Session `UserID` | Summary counts, recent sessions table, current PRs |
| **Exercise library** | `/exercises` | Parameterized `SELECT` with `LIKE`, `MuscleGroup`, `Equipment`, allow-listed `ORDER BY`, plus `INSERT`, `UPDATE`, `DELETE` | Search term, muscle, equipment, sort key, exercise fields | Filtered table and FK error alert on referenced delete |
| **Programs** | `/programs` | List programs with user workout counts plus `INSERT`, `UPDATE`, `DELETE` | Program `Name`, `DurationWeeks > 0` | Program table and workout filter links |
| **Log workout and auto PR** | `/workouts/new` | Single transaction: check program, insert `Workouts`, insert sets, evaluate `Weight > best` or `Weight = best` with `Reps > best` | `Date`, `ProgramID`, `Notes`, array of `(ExerciseID, Weight, Reps)` | Workout detail page and `"New PR achieved!"` alerts |
| **Edit or delete workouts and sets** | `/workouts`, `/workouts/<id>`, `/sets/<id>/edit` | Ownership-checked `UPDATE` and `DELETE` on `Workouts` and `Sets`, cascading sets on workout delete | `WorkoutID` or `SetID`, updated `Weight`, `Reps`, `SetNumber`, `Notes` | Updated row display or history removal |
| **Reports and custom SQL search** | `/reports` | Run `JOIN`, `GROUP BY`, `HAVING` reports and multi-criteria set search | Date range, min weight, muscle group, exercise query, sort key, min volume, neglected days | Weekly volume (`SUM(Weight * Reps)`), PR history, monthly counts, program sessions, matching sets |

---

## 6. Non-functional requirements

- **Security.** Passwords use Werkzeug PBKDF2-SHA256 hashes. SQL statements bind user values with `%s` placeholders, map sort choices through Python allow-lists, and scope private queries by session `UserID`.
- **Reliability.** When MySQL is unreachable, `DatabaseConnectionError` renders an HTTP 503 page rather than a Python traceback.
- **Data integrity.** All 28 columns enforce `NOT NULL`. `CHECK`, `UNIQUE`, and foreign-key constraints guard data quality at the MySQL layer.
- **Portability.** `docker compose up --build -d` launches the full stack, with a local Python 3.12 and MySQL 8.0 fallback.

---

## 7. Implementation details

The repository splits presentation (`src/`), application logic and DAOs (`lib/`), SQL DDL and seed scripts (`db/`), and tests (`tests/`). These two code excerpts handle database transactions, driver error translation, and atomic multi-set PR evaluation through `mysql-connector-python`:

```python
# lib/db.py, explicit transaction lifecycle and error translation without an ORM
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
# lib/services/workout_service.py, atomic multi-set workout insert and PR detection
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

## 8. Testing and validation

All 21 tests pass against the live Docker `mysql:8.0` container inside both Docker (`workout_tracker_demo`) and the host `.venv` (`workout_tracker`). Detailed command outputs live in `docs/test-log.md`.

### 8.1 Seed dataset audit (`db/initialize_data.sql`)

| Table | `Users` | `Exercises` | `Programs` | `Workouts` | `Sets` | `PersonalRecords` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Row count (>= 15 required)** | 16 | 24 | 16 | 24 | 64 | 23 |
| **NULL count across columns** | 0 | 0 | 0 | 0 | 0 | 0 |

### 8.2 Verification summary

| Check | Outcome | Evidence |
| --- | --- | --- |
| Schema and constraint checks | PASS | `Reps <= 0` rejected by `chk_sets_reps_positive`; orphan FK rejected (`1452`); `DELETE Exercises` rejected (`1451`); `DELETE Workouts` cascaded to `Sets`. |
| Automated test suite (`pytest`) | PASS (21 of 21) | Covers CRUD on all 6 tables, PR tie-breaks, transaction rollback, route and DAO cross-user isolation, SQL-injection safety, and zero-`NULL` checks. |
| Live Docker demo flows | PASS | Signed in, inspected dashboard, filtered exercises, logged a `275 x 3` squat set for a PR alert, edited the set, deleted the workout, and ran a custom search. |
| MySQL failure handling | PASS | Running `docker compose stop mysql` triggered HTTP `503` with `"Cannot Reach MySQL Server"`, and `start mysql` restored `200 OK`. |

---

## 9. Challenges and solutions

- **Keeping `Workouts.ProgramID` non-nullable for standalone workouts.** Rather than making `ProgramID` nullable, `Programs` includes a seeded `"Ad-hoc Training"` row (`ProgramID = 1`) for standalone sessions.
- **Avoiding macOS port 5000 conflicts.** macOS ControlCenter binds TCP port `5000`, so `docker-compose.yml` publishes `${APP_PORT:-5050}:5000` while keeping port `5000` inside the container.
- **Keeping multi-set logs and PR updates consistent.** Inserting sets and checking `PersonalRecords` share one `transaction()` cursor, so any later `CHECK` or FK error rolls back the entire workout.

---

## 10. Future enhancements

- Add `Coaches` and `CoachAssignments` tables so coaches can review workouts and volume trends for assigned lifters.
- Add interactive progression charts on the dashboard for weekly tonnage and estimated 1RM curves.
- Support per-user `kg` and `lb` unit preferences alongside CSV and JSON workout exports.

---

## 11. Conclusion and individual reflections

### Conclusion

The Workout Tracking Database System implements a six-table BCNF MySQL 8.0 schema with zero `NULL` values and at least 15 rows per table. Application code connects directly through `mysql-connector-python` without an ORM, supports full CRUD and analytical reporting across a three-tier Flask web app, and passes all 21 automated tests in Docker.

### Individual reflections

- **Sujan Nandikol Sunilkumar.** Shaping the ER diagram to satisfy Boyce-Codd Normal Form and wiring it to the Flask dark-theme templates showed how much validation work schema rules handle on their own. Standardizing foreign keys (`ON DELETE CASCADE` and `ON DELETE RESTRICT`), `"Ad-hoc Training"` as a non-`NULL` default program, and `WHERE UserID = %s` scoping kept behavior consistent across every page.
- **Arnav Gupta.** Writing raw `%s`-parameterized SQL directly on `mysql-connector-python` cursors gave direct control over multi-step transactions, MySQL error translation, and deterministic seed data. The 21-test suite and demo reset scripts verify rollbacks, user isolation, and multi-table reports before each push.

---

## 12. Appendices

Full scripts live in `db/create_schema.sql`, `db/initialize_data.sql`, and `db/queries.sql`.

```sql
-- Excerpt from db/create_schema.sql, Sets table definition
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
-- Excerpt from db/queries.sql, Weekly volume by muscle group
SELECT YEARWEEK(w.Date, 1) AS YearWeek, e.MuscleGroup,
       COUNT(*) AS TotalSets, SUM(s.Reps) AS TotalReps, SUM(s.Weight * s.Reps) AS TotalVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = 1
GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup
ORDER BY YearWeek DESC, TotalVolume DESC;
```
