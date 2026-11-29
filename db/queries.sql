-- CS 157A Workout Tracking Database System
-- Demo, verification, CRUD, search/filter/sort, and reporting SQL queries.
-- Safe to run repeatedly against a seeded workout_tracker database.

USE workout_tracker;

-- ============================================================================
-- 1. SEED DATA INTEGRITY AUDITS (>= 15 rows per table, zero NULL fields)
-- ============================================================================
SELECT 'Users' AS TableName, COUNT(*) AS RowCount FROM Users
UNION ALL SELECT 'Exercises', COUNT(*) FROM Exercises
UNION ALL SELECT 'Programs', COUNT(*) FROM Programs
UNION ALL SELECT 'Workouts', COUNT(*) FROM Workouts
UNION ALL SELECT 'Sets', COUNT(*) FROM Sets
UNION ALL SELECT 'PersonalRecords', COUNT(*) FROM PersonalRecords;

SELECT
  (SELECT COUNT(*) FROM Users WHERE UserID IS NULL OR Name IS NULL OR Email IS NULL OR PasswordHash IS NULL) AS UsersNulls,
  (SELECT COUNT(*) FROM Exercises WHERE ExerciseID IS NULL OR Name IS NULL OR MuscleGroup IS NULL OR Equipment IS NULL) AS ExercisesNulls,
  (SELECT COUNT(*) FROM Programs WHERE ProgramID IS NULL OR Name IS NULL OR DurationWeeks IS NULL) AS ProgramsNulls,
  (SELECT COUNT(*) FROM Workouts WHERE WorkoutID IS NULL OR UserID IS NULL OR ProgramID IS NULL OR Date IS NULL OR Notes IS NULL) AS WorkoutsNulls,
  (SELECT COUNT(*) FROM Sets WHERE SetID IS NULL OR WorkoutID IS NULL OR ExerciseID IS NULL OR SetNumber IS NULL OR Weight IS NULL OR Reps IS NULL) AS SetsNulls,
  (SELECT COUNT(*) FROM PersonalRecords WHERE RecordID IS NULL OR UserID IS NULL OR ExerciseID IS NULL OR Weight IS NULL OR Reps IS NULL OR DateAchieved IS NULL) AS PRNulls;

-- ============================================================================
-- 2. PROPOSAL REPORT 1: WEEKLY VOLUME BY MUSCLE GROUP (JOIN + GROUP BY + HAVING)
--    Formula: Weekly Volume = SUM(Sets.Weight * Sets.Reps)
-- ============================================================================
SELECT
  YEARWEEK(w.Date, 1) AS YearWeek,
  MIN(w.Date) AS FirstSessionDate,
  e.MuscleGroup,
  COUNT(*) AS TotalSets,
  SUM(s.Reps) AS TotalReps,
  SUM(s.Weight * s.Reps) AS TotalVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = 1
GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup
HAVING SUM(s.Weight * s.Reps) >= 0
ORDER BY YearWeek DESC, TotalVolume DESC;

-- High-volume muscle group weeks only (HAVING > 1000 lb total tonnage)
SELECT
  YEARWEEK(w.Date, 1) AS YearWeek,
  e.MuscleGroup,
  SUM(s.Weight * s.Reps) AS TotalVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = 1
GROUP BY YEARWEEK(w.Date, 1), e.MuscleGroup
HAVING SUM(s.Weight * s.Reps) > 1000
ORDER BY YearWeek DESC, TotalVolume DESC;

-- ============================================================================
-- 3. PROPOSAL REPORT 2: PR HISTORY FOR ONE EXERCISE FOR ONE USER
-- ============================================================================
SELECT
  pr.RecordID,
  u.Name AS Lifter,
  e.Name AS Exercise,
  pr.Weight,
  pr.Reps,
  pr.DateAchieved
FROM PersonalRecords pr
JOIN Users u ON pr.UserID = u.UserID
JOIN Exercises e ON pr.ExerciseID = e.ExerciseID
WHERE pr.UserID = 1 AND pr.ExerciseID = 1
ORDER BY pr.DateAchieved ASC, pr.RecordID ASC;

-- Current best PR per exercise for User 1 using PR tie-break rule (Weight DESC, Reps DESC)
SELECT
  e.ExerciseID,
  e.Name AS Exercise,
  e.MuscleGroup,
  pr.Weight AS BestWeight,
  pr.Reps AS BestReps,
  pr.DateAchieved
FROM PersonalRecords pr
JOIN Exercises e ON pr.ExerciseID = e.ExerciseID
WHERE pr.UserID = 1
  AND pr.RecordID = (
    SELECT pr2.RecordID
    FROM PersonalRecords pr2
    WHERE pr2.UserID = pr.UserID AND pr2.ExerciseID = pr.ExerciseID
    ORDER BY pr2.Weight DESC, pr2.Reps DESC, pr2.DateAchieved DESC, pr2.RecordID DESC
    LIMIT 1
  )
ORDER BY pr.Weight DESC, e.Name ASC;

-- ============================================================================
-- 4. PROPOSAL REPORT 3: WORKOUT COUNT PER MONTH FOR ONE USER
-- ============================================================================
SELECT
  DATE_FORMAT(w.Date, '%Y-%m') AS Month,
  COUNT(*) AS WorkoutCount,
  COUNT(DISTINCT w.ProgramID) AS ProgramsUsed
FROM Workouts w
WHERE w.UserID = 1
GROUP BY DATE_FORMAT(w.Date, '%Y-%m')
ORDER BY Month DESC;

-- ============================================================================
-- 5. PROPOSAL REPORT 4: WORKOUTS FOR A GIVEN PROGRAM AND USER
-- ============================================================================
SELECT
  w.WorkoutID,
  p.Name AS ProgramName,
  w.Date,
  w.Notes,
  COUNT(s.SetID) AS SetCount,
  COALESCE(SUM(s.Weight * s.Reps), 0.00) AS SessionVolume
FROM Workouts w
JOIN Programs p ON w.ProgramID = p.ProgramID
LEFT JOIN Sets s ON w.WorkoutID = s.WorkoutID
WHERE w.UserID = 1 AND w.ProgramID = 5
GROUP BY w.WorkoutID, p.Name, w.Date, w.Notes
ORDER BY w.Date DESC;

-- ============================================================================
-- 6. PROPOSAL REPORT 5: EXERCISE LIBRARY SEARCH, FILTER, AND SORT
-- ============================================================================
SELECT
  ExerciseID,
  Name,
  MuscleGroup,
  Equipment
FROM Exercises
WHERE MuscleGroup = 'Legs'
  AND Equipment = 'Barbell'
  AND Name LIKE '%Squat%'
ORDER BY Name ASC;

-- ============================================================================
-- 7. CUSTOM DEMO SEARCH / FILTER QUERIES
-- ============================================================================
-- 7A. Heavy sets filter: date range + minimum weight for User 1
SELECT
  w.Date,
  e.Name AS Exercise,
  e.MuscleGroup,
  s.SetNumber,
  s.Weight,
  s.Reps,
  (s.Weight * s.Reps) AS SetVolume
FROM Sets s
JOIN Workouts w ON s.WorkoutID = w.WorkoutID
JOIN Exercises e ON s.ExerciseID = e.ExerciseID
WHERE w.UserID = 1
  AND w.Date BETWEEN '2026-10-01' AND '2026-11-30'
  AND s.Weight >= 200.00
ORDER BY s.Weight DESC, w.Date DESC;

-- 7B. Neglected exercises: exercises not trained by User 1 in the last 21 days
SELECT
  e.ExerciseID,
  e.Name,
  e.MuscleGroup,
  e.Equipment,
  MAX(w.Date) AS LastTrainedDate
FROM Exercises e
LEFT JOIN Sets s ON e.ExerciseID = s.ExerciseID
LEFT JOIN Workouts w ON s.WorkoutID = w.WorkoutID AND w.UserID = 1
GROUP BY e.ExerciseID, e.Name, e.MuscleGroup, e.Equipment
HAVING MAX(w.Date) < DATE_SUB('2026-11-28', INTERVAL 21 DAY) OR MAX(w.Date) IS NULL
ORDER BY LastTrainedDate ASC, e.Name ASC;

-- ============================================================================
-- 8. TRANSACTIONAL CRUD DEMO (Rolled back so seed data remains clean)
-- ============================================================================
START TRANSACTION;

INSERT INTO Workouts (UserID, ProgramID, Date, Notes)
VALUES (1, 1, '2026-11-28', 'Demo transaction check workout');
SET @demo_workout_id = LAST_INSERT_ID();

INSERT INTO Sets (WorkoutID, ExerciseID, SetNumber, Weight, Reps)
VALUES (@demo_workout_id, 1, 1, 275.00, 3);
SET @demo_set_id = LAST_INSERT_ID();

SELECT w.WorkoutID, w.Date, w.Notes, s.SetID, s.Weight, s.Reps
FROM Workouts w
JOIN Sets s ON w.WorkoutID = s.WorkoutID
WHERE w.WorkoutID = @demo_workout_id;

UPDATE Sets
SET Weight = 280.00, Reps = 4
WHERE SetID = @demo_set_id;

SELECT SetID, Weight, Reps FROM Sets WHERE SetID = @demo_set_id;

DELETE FROM Workouts WHERE WorkoutID = @demo_workout_id;

SELECT COUNT(*) AS RemainingDemoWorkouts
FROM Workouts
WHERE WorkoutID = @demo_workout_id;

ROLLBACK;
