# Possible Presentation Q&A Notes

Review these plain-language answers together before December 2 so either team member can respond confidently without reading notes.

### 1. Why is this schema in BCNF?
Every non-trivial functional dependency `X → Y` has a superkey on the left side. For example:
- In `Exercises`, `ExerciseID` (and `(Name, Equipment)`) determines `MuscleGroup` and `Equipment`. We do *not* store `MuscleGroup` inside `Sets` or `PersonalRecords`—if we did, `ExerciseID → MuscleGroup` would hold without `ExerciseID` being a superkey of `Sets`, violating BCNF and creating update anomalies.
- In `Users`, both `UserID` and `Email` (`UNIQUE`) are candidate keys, so both functional dependencies have a superkey on the left, which still satisfies BCNF.

### 2. Why are there zero NULL columns—even for `Workouts.ProgramID`?
The project specification forbids `NULL` fields across every seeded row and column. Instead of making `Workouts.ProgramID` nullable for standalone workouts, we created a standard program row `'Ad-hoc Training'` (`ProgramID = 1`) and enforce `NOT NULL` on all 28 columns across all 6 tables.

### 3. Why does `Sets` exist instead of a direct `Workouts`–`Exercises` table without a PK?
A workout can include multiple exercises, and an exercise appears in many workouts—that is a many-to-many relationship. `Sets` resolves it into two `1:N` relationships (`Workouts 1:N Sets` and `Exercises 1:N Sets`) while storing set-specific attributes (`SetNumber`, `Weight`, `Reps`) and enforcing `UNIQUE (WorkoutID, ExerciseID, SetNumber)`.

### 4. What happens on deletes (`CASCADE` vs `RESTRICT`)?
- Deleting a `Workout` uses `ON DELETE CASCADE` on `Sets.WorkoutID`, so all child sets for that workout disappear automatically without leaving orphan sets.
- Deleting an `Exercise` or `Program` uses `ON DELETE RESTRICT`, so MySQL blocks deletion if existing workouts, sets, or PRs still reference it, and our DAO translates MySQL error `1451` into a clear flash alert.

### 5. How do the three tiers connect without an ORM?
1. **Presentation tier (`src/`):** Flask routes receive HTML form submissions and call Python service/repository functions.
2. **Application logic / DAO tier (`lib/`):** `lib/db.py` calls `mysql.connector.connect()` directly using `.env` settings, creates a dictionary cursor inside a `try / commit / rollback / finally` context manager, executes explicit SQL strings from `lib/queries.py` with `%s` placeholders, and closes the cursor and connection.
3. **Data tier (`db/`):** MySQL 8.0 executes the SQL and enforces constraints.

### 6. How do you prevent SQL injection when supporting dynamic sorting and filtering?
- Every filter value (`Name LIKE %s`, `MuscleGroup = %s`, `Weight >= %s`, `UserID = %s`) is passed as a separate parameter tuple to `cursor.execute(sql, params)` so `mysql-connector-python` escapes/binds it safely.
- Dynamic `ORDER BY` choices (`sort_by`) are looked up in a fixed Python dictionary allow-list (for example, `_EXERCISE_SORT_MAP`); raw query strings are never interpolated into SQL.

### 7. How does automatic Personal Record (PR) detection work?
Inside the same database transaction that inserts or updates a set, `lib/services/pr_service.py` queries the current best row in `PersonalRecords` for `(UserID, ExerciseID)`. A new PR row is appended if no prior PR exists, if `Weight > best_weight`, or if `Weight == best_weight` and `Reps > best_reps`. Keeping each milestone row enables full PR progression history.

### 8. What happens if the MySQL database is stopped while the web app is running?
`lib/db.py` catches `mysql.connector.Error` (`CR_CONN_HOST_ERROR`, `InterfaceError`, etc.) and raises `DatabaseConnectionError`. Flask's `@app.errorhandler(DatabaseConnectionError)` catches it and renders `errors/db_error.html` with HTTP `503` and a clear recovery message rather than crashing with a Python stack trace.
