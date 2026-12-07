# Boyce-Codd Normal Form (BCNF) Justification

All six relations in `workout_tracker` satisfy Boyce-Codd Normal Form (BCNF): for every non-trivial functional dependency `X -> Y` holding in a relation, `X` is a superkey of that relation.

## Relations, Candidate Keys, and Functional Dependencies

### 1. `Users(UserID, Name, Email, PasswordHash)`

Candidate keys are `{UserID}` (primary key) and `{Email}` (`UNIQUE`).

Functional dependencies:

```
UserID -> Name, Email, PasswordHash
Email -> UserID, Name, PasswordHash
```

Every determinant (`UserID` and `Email`) is a candidate key and therefore a superkey, so `Users` is in BCNF.

### 2. `Exercises(ExerciseID, Name, MuscleGroup, Equipment)`

Candidate keys are `{ExerciseID}` (primary key) and `{Name, Equipment}` (`UNIQUE`).

Functional dependencies:

```
ExerciseID -> Name, MuscleGroup, Equipment
(Name, Equipment) -> ExerciseID, MuscleGroup
```

Both determinants (`ExerciseID` and `(Name, Equipment)`) are superkeys, so `Exercises` is in BCNF. `MuscleGroup` and `Equipment` are stored once on `Exercises` rather than repeated on every set or personal record.

### 3. `Programs(ProgramID, Name, DurationWeeks)`

Candidate keys are `{ProgramID}` (primary key) and `{Name}` (`UNIQUE`).

Functional dependencies:

```
ProgramID -> Name, DurationWeeks
Name -> ProgramID, DurationWeeks
```

Every non-trivial left-hand side (`ProgramID`, `Name`) is a superkey, so `Programs` is in BCNF. `Program.Name` and `DurationWeeks` are not duplicated on `Workouts`.

### 4. `Workouts(WorkoutID, UserID, ProgramID, Date, Notes)`

The only candidate key is `{WorkoutID}` (primary key).

Functional dependencies:

```
WorkoutID -> UserID, ProgramID, Date, Notes
```

`WorkoutID` is the sole non-trivial determinant and is the primary key, so `Workouts` is in BCNF. User names and program names are referenced through foreign keys rather than stored on `Workouts`.

### 5. `Sets(SetID, WorkoutID, ExerciseID, SetNumber, Weight, Reps)`

Candidate keys are `{SetID}` (primary key) and `{WorkoutID, ExerciseID, SetNumber}` (`UNIQUE`).

Functional dependencies:

```
SetID -> WorkoutID, ExerciseID, SetNumber, Weight, Reps
(WorkoutID, ExerciseID, SetNumber) -> SetID, Weight, Reps
```

Both `SetID` and `(WorkoutID, ExerciseID, SetNumber)` are candidate keys and therefore superkeys, so `Sets` is in BCNF. Because muscle group and equipment depend on `ExerciseID` (not on `SetID`), keeping them on `Exercises` eliminates partial and transitive dependencies.

### 6. `PersonalRecords(RecordID, UserID, ExerciseID, Weight, Reps, DateAchieved)`

The only candidate key is `{RecordID}` (primary key).

Functional dependencies:

```
RecordID -> UserID, ExerciseID, Weight, Reps, DateAchieved
```

`RecordID` uniquely identifies each historical PR milestone and is the sole non-trivial determinant, so every determinant is a superkey and `PersonalRecords` is in BCNF. `(UserID, ExerciseID)` is intentionally *not* unique because `PersonalRecords` retains chronological PR history rather than overwriting a single row.

## Review Notes (ER Diagram vs. Schema)

Checked `docs/er-diagram.mmd` and this document against `db/create_schema.sql`:

- The ER diagram previously tagged both `Name` and `Equipment` on `Exercises` with `UK` individually, whereas the schema defines a single composite constraint `UNIQUE (Name, Equipment)`. Each column alone is *not* unique (for example, the schema allows a `Bench Press` row for both `Barbell` and `Dumbbell`), so the candidate key is `{Name, Equipment}`, as listed above. Updated `docs/er-diagram.mmd` to label the composite `UNIQUE` keys on both `Exercises` and `Sets` explicitly (matching `docs/er-diagram.png` and `db/create_schema.sql`).
- `Workouts.ProgramID` is never NULL. Sessions that do not belong to a training block reference the seeded `Ad-hoc Training` program (`ProgramID = 1`). This keeps the zero-`NULL` rule without adding a nullable foreign key, and it does not add any new functional dependency to `Workouts`.
- PR rows in `PersonalRecords` could in theory be recomputed from `Sets`, so the table is a deliberate history log rather than a normalization requirement. It still satisfies BCNF because `RecordID` is the only determinant; keeping it separate lets us store the exact date each PR milestone was reached even if older sets are later edited or deleted.
