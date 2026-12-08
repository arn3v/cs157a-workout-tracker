"""Centralized parameterized SQL statements executed via mysql-connector-python.

Every query uses %s parameter placeholders so user input is always bound safely
by the database driver rather than interpolated into SQL strings.
"""

# ---------------------------------------------------------------------------
# Users CRUD & Authentication
# ---------------------------------------------------------------------------
SELECT_USER_BY_EMAIL = """
    SELECT UserID, Name, Email, PasswordHash
    FROM Users
    WHERE Email = %s
"""

SELECT_USER_BY_ID = """
    SELECT UserID, Name, Email, PasswordHash
    FROM Users
    WHERE UserID = %s
"""

SELECT_ALL_USERS = """
    SELECT UserID, Name, Email
    FROM Users
    ORDER BY UserID ASC
"""

INSERT_USER = """
    INSERT INTO Users (Name, Email, PasswordHash)
    VALUES (%s, %s, %s)
"""

UPDATE_USER_PROFILE = """
    UPDATE Users
    SET Name = %s, Email = %s
    WHERE UserID = %s
"""

DELETE_USER_BY_ID = """
    DELETE FROM Users
    WHERE UserID = %s
"""

# ---------------------------------------------------------------------------
# Exercises CRUD + Search / Filter / Sort
# ---------------------------------------------------------------------------
SELECT_EXERCISE_BY_ID = """
    SELECT ExerciseID, Name, MuscleGroup, Equipment
    FROM Exercises
    WHERE ExerciseID = %s
"""

SELECT_DISTINCT_MUSCLE_GROUPS = """
    SELECT DISTINCT MuscleGroup
    FROM Exercises
    ORDER BY MuscleGroup ASC
"""

SELECT_DISTINCT_EQUIPMENT = """
    SELECT DISTINCT Equipment
    FROM Exercises
    ORDER BY Equipment ASC
"""

SELECT_EXERCISE_COUNTS_BY_MUSCLE = """
    SELECT MuscleGroup, COUNT(*) AS ExerciseCount
    FROM Exercises
    GROUP BY MuscleGroup
    ORDER BY MuscleGroup ASC
"""

INSERT_EXERCISE = """
    INSERT INTO Exercises (Name, MuscleGroup, Equipment)
    VALUES (%s, %s, %s)
"""

UPDATE_EXERCISE = """
    UPDATE Exercises
    SET Name = %s, MuscleGroup = %s, Equipment = %s
    WHERE ExerciseID = %s
"""

DELETE_EXERCISE = """
    DELETE FROM Exercises
    WHERE ExerciseID = %s
"""

# ---------------------------------------------------------------------------
# Programs CRUD
# ---------------------------------------------------------------------------
SELECT_ALL_PROGRAMS = """
    SELECT
      p.ProgramID,
      p.Name,
      p.DurationWeeks,
      COUNT(w.WorkoutID) AS LoggedWorkouts
    FROM Programs p
    LEFT JOIN Workouts w ON p.ProgramID = w.ProgramID AND w.UserID = %s
    GROUP BY p.ProgramID, p.Name, p.DurationWeeks
    ORDER BY p.Name ASC
"""

SELECT_PROGRAM_BY_ID = """
    SELECT ProgramID, Name, DurationWeeks
    FROM Programs
    WHERE ProgramID = %s
"""

SELECT_PROGRAM_BY_NAME = """
    SELECT ProgramID, Name, DurationWeeks
    FROM Programs
    WHERE Name = %s
"""

INSERT_PROGRAM = """
    INSERT INTO Programs (Name, DurationWeeks)
    VALUES (%s, %s)
"""

UPDATE_PROGRAM = """
    UPDATE Programs
    SET Name = %s, DurationWeeks = %s
    WHERE ProgramID = %s
"""

DELETE_PROGRAM = """
    DELETE FROM Programs
    WHERE ProgramID = %s
"""

# ---------------------------------------------------------------------------
# Workouts CRUD (always scoped to authenticated UserID)
# ---------------------------------------------------------------------------
SELECT_WORKOUT_BY_ID_FOR_USER = """
    SELECT
      w.WorkoutID,
      w.UserID,
      w.ProgramID,
      p.Name AS ProgramName,
      w.Date,
      w.Notes
    FROM Workouts w
    JOIN Programs p ON w.ProgramID = p.ProgramID
    WHERE w.WorkoutID = %s AND w.UserID = %s
"""

INSERT_WORKOUT = """
    INSERT INTO Workouts (UserID, ProgramID, Date, Notes)
    VALUES (%s, %s, %s, %s)
"""

UPDATE_WORKOUT_FOR_USER = """
    UPDATE Workouts
    SET ProgramID = %s, Date = %s, Notes = %s
    WHERE WorkoutID = %s AND UserID = %s
"""

DELETE_WORKOUT_FOR_USER = """
    DELETE FROM Workouts
    WHERE WorkoutID = %s AND UserID = %s
"""

# ---------------------------------------------------------------------------
# Sets CRUD (always verified against workout ownership)
# ---------------------------------------------------------------------------
SELECT_SETS_FOR_WORKOUT = """
    SELECT
      s.SetID,
      s.WorkoutID,
      s.ExerciseID,
      e.Name AS ExerciseName,
      e.MuscleGroup,
      e.Equipment,
      s.SetNumber,
      s.Weight,
      s.Reps,
      (s.Weight * s.Reps) AS SetVolume
    FROM Sets s
    JOIN Exercises e ON s.ExerciseID = e.ExerciseID
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE s.WorkoutID = %s AND w.UserID = %s
    ORDER BY e.Name ASC, s.SetNumber ASC, s.SetID ASC
"""

SELECT_SET_BY_ID_FOR_USER = """
    SELECT
      s.SetID,
      s.WorkoutID,
      s.ExerciseID,
      s.SetNumber,
      s.Weight,
      s.Reps,
      w.Date AS WorkoutDate,
      w.UserID
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE s.SetID = %s AND w.UserID = %s
"""

SELECT_NEXT_SET_NUMBER = """
    SELECT COALESCE(MAX(SetNumber), 0) + 1 AS NextSetNumber
    FROM Sets
    WHERE WorkoutID = %s AND ExerciseID = %s
"""

INSERT_SET = """
    INSERT INTO Sets (WorkoutID, ExerciseID, SetNumber, Weight, Reps)
    VALUES (%s, %s, %s, %s, %s)
"""

UPDATE_SET_FOR_USER = """
    UPDATE Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    SET s.ExerciseID = %s, s.SetNumber = %s, s.Weight = %s, s.Reps = %s
    WHERE s.SetID = %s AND w.UserID = %s
"""

DELETE_SET_FOR_USER = """
    DELETE s
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE s.SetID = %s AND w.UserID = %s
"""

SELECT_SETS_FOR_WORKOUT_PR_SYNC = """
    SELECT s.ExerciseID, s.Weight, s.Reps, w.Date AS WorkoutDate
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE s.WorkoutID = %s AND w.UserID = %s
"""

SELECT_BEST_SET_FOR_USER_EXERCISE = """
    SELECT s.Weight, s.Reps, w.Date AS WorkoutDate
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE w.UserID = %s AND s.ExerciseID = %s
    ORDER BY s.Weight DESC, s.Reps DESC, w.Date DESC, s.SetID DESC
    LIMIT 1
"""

COUNT_MATCHING_SETS_FOR_PR = """
    SELECT COUNT(*) AS MatchCount
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    WHERE w.UserID = %s
      AND s.ExerciseID = %s
      AND s.Weight = %s
      AND s.Reps = %s
      AND w.Date = %s
"""

# ---------------------------------------------------------------------------
# PersonalRecords CRUD & Automatic PR Evaluation
# ---------------------------------------------------------------------------
SELECT_CURRENT_BEST_PR = """
    SELECT RecordID, UserID, ExerciseID, Weight, Reps, DateAchieved
    FROM PersonalRecords
    WHERE UserID = %s AND ExerciseID = %s
    ORDER BY Weight DESC, Reps DESC, DateAchieved DESC, RecordID DESC
    LIMIT 1
"""

SELECT_PR_HISTORY_FOR_USER_EXERCISE = """
    SELECT
      pr.RecordID,
      pr.UserID,
      pr.ExerciseID,
      e.Name AS ExerciseName,
      e.MuscleGroup,
      pr.Weight,
      pr.Reps,
      pr.DateAchieved
    FROM PersonalRecords pr
    JOIN Exercises e ON pr.ExerciseID = e.ExerciseID
    WHERE pr.UserID = %s AND pr.ExerciseID = %s
    ORDER BY pr.DateAchieved ASC, pr.RecordID ASC
"""

SELECT_ALL_CURRENT_PRS_FOR_USER = """
    SELECT
      pr.RecordID,
      pr.ExerciseID,
      e.Name AS ExerciseName,
      e.MuscleGroup,
      e.Equipment,
      pr.Weight,
      pr.Reps,
      pr.DateAchieved
    FROM PersonalRecords pr
    JOIN Exercises e ON pr.ExerciseID = e.ExerciseID
    WHERE pr.UserID = %s
      AND pr.RecordID = (
        SELECT pr2.RecordID
        FROM PersonalRecords pr2
        WHERE pr2.UserID = pr.UserID AND pr2.ExerciseID = pr.ExerciseID
        ORDER BY pr2.Weight DESC, pr2.Reps DESC, pr2.DateAchieved DESC, pr2.RecordID DESC
        LIMIT 1
      )
    ORDER BY pr.DateAchieved DESC, pr.Weight DESC
"""

INSERT_PERSONAL_RECORD = """
    INSERT INTO PersonalRecords (UserID, ExerciseID, Weight, Reps, DateAchieved)
    VALUES (%s, %s, %s, %s, %s)
"""

UPDATE_PERSONAL_RECORD_FOR_USER = """
    UPDATE PersonalRecords
    SET Weight = %s, Reps = %s, DateAchieved = %s
    WHERE RecordID = %s AND UserID = %s
"""

DELETE_PERSONAL_RECORD_FOR_USER = """
    DELETE FROM PersonalRecords
    WHERE RecordID = %s AND UserID = %s
"""

DELETE_MATCHING_PERSONAL_RECORDS = """
    DELETE FROM PersonalRecords
    WHERE UserID = %s
      AND ExerciseID = %s
      AND Weight = %s
      AND Reps = %s
      AND DateAchieved = %s
"""

UPDATE_MATCHING_PERSONAL_RECORD_DATE = """
    UPDATE PersonalRecords
    SET DateAchieved = %s
    WHERE UserID = %s
      AND ExerciseID = %s
      AND Weight = %s
      AND Reps = %s
      AND DateAchieved = %s
"""

# ---------------------------------------------------------------------------
# Proposal Reports & Custom Search Queries
# ---------------------------------------------------------------------------
REPORT_WEEKLY_VOLUME_BY_MUSCLE = """
    SELECT
      YEARWEEK(w.Date, 1) AS YearWeek,
      MIN(w.Date) AS WeekStartDate,
      e.MuscleGroup,
      COUNT(*) AS TotalSets,
      SUM(s.Reps) AS TotalReps,
      SUM(s.Weight * s.Reps) AS TotalVolume
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    JOIN Exercises e ON s.ExerciseID = e.ExerciseID
    WHERE w.UserID = %s
    GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup
    HAVING SUM(s.Weight * s.Reps) >= %s
    ORDER BY YearWeek DESC, TotalVolume DESC
"""

REPORT_MONTHLY_WORKOUT_COUNTS = """
    SELECT
      DATE_FORMAT(w.Date, '%Y-%m') AS Month,
      COUNT(*) AS WorkoutCount,
      COUNT(DISTINCT w.ProgramID) AS ProgramsUsed
    FROM Workouts w
    WHERE w.UserID = %s
    GROUP BY DATE_FORMAT(w.Date, '%Y-%m')
    ORDER BY Month DESC
"""

REPORT_WORKOUTS_BY_PROGRAM = """
    SELECT
      w.WorkoutID,
      p.ProgramID,
      p.Name AS ProgramName,
      w.Date,
      w.Notes,
      COUNT(s.SetID) AS SetCount,
      COALESCE(SUM(s.Weight * s.Reps), 0.00) AS SessionVolume
    FROM Workouts w
    JOIN Programs p ON w.ProgramID = p.ProgramID
    LEFT JOIN Sets s ON w.WorkoutID = s.WorkoutID
    WHERE w.UserID = %s AND w.ProgramID = %s
    GROUP BY w.WorkoutID, p.ProgramID, p.Name, w.Date, w.Notes
    ORDER BY w.Date DESC, w.WorkoutID DESC
"""

REPORT_NEGLECTED_EXERCISES = """
    SELECT
      e.ExerciseID,
      e.Name,
      e.MuscleGroup,
      e.Equipment,
      MAX(w.Date) AS LastTrainedDate
    FROM Exercises e
    LEFT JOIN Sets s ON e.ExerciseID = s.ExerciseID
    LEFT JOIN Workouts w ON s.WorkoutID = w.WorkoutID AND w.UserID = %s
    GROUP BY e.ExerciseID, e.Name, e.MuscleGroup, e.Equipment
    HAVING MAX(w.Date) < DATE_SUB(CURDATE(), INTERVAL %s DAY) OR MAX(w.Date) IS NULL
    ORDER BY LastTrainedDate ASC, e.Name ASC
"""

# ---------------------------------------------------------------------------
# Dashboard summary queries
# ---------------------------------------------------------------------------

REPORT_VOLUME_BY_MUSCLE_ALL_TIME = """
    SELECT
      e.MuscleGroup,
      COUNT(*) AS TotalSets,
      COALESCE(SUM(s.Weight * s.Reps), 0.00) AS TotalVolume
    FROM Sets s
    JOIN Workouts w ON s.WorkoutID = w.WorkoutID
    JOIN Exercises e ON s.ExerciseID = e.ExerciseID
    WHERE w.UserID = %s
    GROUP BY e.MuscleGroup
    ORDER BY TotalVolume DESC, TotalSets DESC, e.MuscleGroup ASC
"""

REPORT_PR_HISTORY_FOR_USER = """
    SELECT
      pr.ExerciseID,
      pr.Weight,
      pr.Reps,
      pr.DateAchieved
    FROM PersonalRecords pr
    WHERE pr.UserID = %s
    ORDER BY pr.ExerciseID ASC, pr.DateAchieved ASC, pr.RecordID ASC
"""
