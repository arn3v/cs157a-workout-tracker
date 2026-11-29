-- CS 157A Workout Tracking Database System
-- BCNF relational schema for MySQL 8.0
-- All columns across all six tables are NOT NULL.

CREATE DATABASE IF NOT EXISTS workout_tracker
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE workout_tracker;

DROP TABLE IF EXISTS PersonalRecords;
DROP TABLE IF EXISTS Sets;
DROP TABLE IF EXISTS Workouts;
DROP TABLE IF EXISTS Programs;
DROP TABLE IF EXISTS Exercises;
DROP TABLE IF EXISTS Users;

-- 1. Users: Registered lifters who authenticate and own workouts and PRs.
CREATE TABLE Users (
  UserID        INT AUTO_INCREMENT PRIMARY KEY,
  Name          VARCHAR(100) NOT NULL,
  Email         VARCHAR(255) NOT NULL,
  PasswordHash  VARCHAR(255) NOT NULL,
  CONSTRAINT uq_users_email UNIQUE (Email),
  CONSTRAINT chk_users_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_users_email_nonempty CHECK (CHAR_LENGTH(TRIM(Email)) > 0),
  CONSTRAINT chk_users_hash_nonempty CHECK (CHAR_LENGTH(TRIM(PasswordHash)) > 0)
) ENGINE=InnoDB;

-- 2. Exercises: Standardized exercise library with muscle group and equipment.
CREATE TABLE Exercises (
  ExerciseID    INT AUTO_INCREMENT PRIMARY KEY,
  Name          VARCHAR(100) NOT NULL,
  MuscleGroup   VARCHAR(50)  NOT NULL,
  Equipment     VARCHAR(50)  NOT NULL,
  CONSTRAINT uq_exercises_name_equipment UNIQUE (Name, Equipment),
  CONSTRAINT chk_exercises_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_exercises_muscle_nonempty CHECK (CHAR_LENGTH(TRIM(MuscleGroup)) > 0),
  CONSTRAINT chk_exercises_equipment_nonempty CHECK (CHAR_LENGTH(TRIM(Equipment)) > 0)
) ENGINE=InnoDB;

-- 3. Programs: Training programs (including "Ad-hoc Training" for standalone sessions).
CREATE TABLE Programs (
  ProgramID      INT AUTO_INCREMENT PRIMARY KEY,
  Name           VARCHAR(100) NOT NULL,
  DurationWeeks  INT NOT NULL,
  CONSTRAINT uq_programs_name UNIQUE (Name),
  CONSTRAINT chk_programs_name_nonempty CHECK (CHAR_LENGTH(TRIM(Name)) > 0),
  CONSTRAINT chk_programs_duration_positive CHECK (DurationWeeks > 0)
) ENGINE=InnoDB;

-- 4. Workouts: Individual training sessions linked to one user and one program.
CREATE TABLE Workouts (
  WorkoutID     INT AUTO_INCREMENT PRIMARY KEY,
  UserID        INT NOT NULL,
  ProgramID     INT NOT NULL,
  Date          DATE NOT NULL,
  Notes         VARCHAR(255) NOT NULL,
  CONSTRAINT chk_workouts_notes_nonempty CHECK (CHAR_LENGTH(TRIM(Notes)) > 0),
  CONSTRAINT fk_workouts_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_workouts_program
    FOREIGN KEY (ProgramID) REFERENCES Programs(ProgramID)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 5. Sets: Individual logged sets linking a workout to an exercise.
CREATE TABLE Sets (
  SetID         INT AUTO_INCREMENT PRIMARY KEY,
  WorkoutID     INT NOT NULL,
  ExerciseID    INT NOT NULL,
  SetNumber     INT NOT NULL,
  Weight        DECIMAL(6,2) NOT NULL,
  Reps          INT NOT NULL,
  CONSTRAINT uq_sets_workout_exercise_setnum UNIQUE (WorkoutID, ExerciseID, SetNumber),
  CONSTRAINT chk_sets_setnumber_positive CHECK (SetNumber > 0),
  CONSTRAINT chk_sets_weight_nonnegative CHECK (Weight >= 0),
  CONSTRAINT chk_sets_reps_positive CHECK (Reps > 0),
  CONSTRAINT fk_sets_workout
    FOREIGN KEY (WorkoutID) REFERENCES Workouts(WorkoutID)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_sets_exercise
    FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 6. PersonalRecords: Historical personal record milestones per user and exercise.
CREATE TABLE PersonalRecords (
  RecordID      INT AUTO_INCREMENT PRIMARY KEY,
  UserID        INT NOT NULL,
  ExerciseID    INT NOT NULL,
  Weight        DECIMAL(6,2) NOT NULL,
  Reps          INT NOT NULL,
  DateAchieved  DATE NOT NULL,
  CONSTRAINT chk_pr_weight_nonnegative CHECK (Weight >= 0),
  CONSTRAINT chk_pr_reps_positive CHECK (Reps > 0),
  CONSTRAINT fk_pr_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_pr_exercise
    FOREIGN KEY (ExerciseID) REFERENCES Exercises(ExerciseID)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

-- Recommended indexes for reporting, filtering, and foreign-key lookups.
CREATE INDEX idx_sets_workout ON Sets(WorkoutID);
CREATE INDEX idx_sets_exercise ON Sets(ExerciseID);
CREATE INDEX idx_workouts_user_date ON Workouts(UserID, Date);
CREATE INDEX idx_workouts_program ON Workouts(ProgramID);
CREATE INDEX idx_pr_user_ex_date ON PersonalRecords(UserID, ExerciseID, DateAchieved);
CREATE INDEX idx_exercises_muscle_equip ON Exercises(MuscleGroup, Equipment);
