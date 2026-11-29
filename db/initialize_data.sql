-- CS 157A Workout Tracking Database System
-- Seed dataset: >= 15 rows per table, zero NULL columns, realistic strength progression.
-- Demo credentials for all seeded users: password = "demo1234"

USE workout_tracker;

-- 1. Users (16 fictional lifters; PasswordHash corresponds to "demo1234")
INSERT INTO Users (UserID, Name, Email, PasswordHash) VALUES
  (1,  'Alex Rivera',    'alex.rivera@example.com',    'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (2,  'Maya Lin',       'maya.lin@example.com',       'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (3,  'Jordan Patel',   'jordan.patel@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (4,  'Elena Brooks',   'elena.brooks@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (5,  'Marcus Chen',    'marcus.chen@example.com',    'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (6,  'Priya Nair',     'priya.nair@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (7,  'Devon Carter',   'devon.carter@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (8,  'Sofia Morales',  'sofia.morales@example.com',  'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (9,  'Noah Bennett',   'noah.bennett@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (10, 'Hannah Kim',     'hannah.kim@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (11, 'Liam OConnor',   'liam.oconnor@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (12, 'Zara Ahmed',     'zara.ahmed@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (13, 'Ethan Cooper',   'ethan.cooper@example.com',   'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (14, 'Chloe Park',     'chloe.park@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (15, 'Owen Grant',     'owen.grant@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5'),
  (16, 'Nora Silva',     'nora.silva@example.com',     'pbkdf2:sha256:1000000$pI2sxnceu0WCKXOI$1069f4e0e6702154851e22294ebc592e6e8b908eaa0b29b400bfc42736f221c5');

-- 2. Exercises (24 movements across major muscle groups and equipment types)
INSERT INTO Exercises (ExerciseID, Name, MuscleGroup, Equipment) VALUES
  (1,  'Back Squat',                   'Legs',      'Barbell'),
  (2,  'Bench Press',                  'Chest',     'Barbell'),
  (3,  'Conventional Deadlift',        'Back',      'Barbell'),
  (4,  'Overhead Press',               'Shoulders', 'Barbell'),
  (5,  'Barbell Row',                  'Back',      'Barbell'),
  (6,  'Romanian Deadlift',            'Legs',      'Barbell'),
  (7,  'Incline Dumbbell Press',       'Chest',     'Dumbbell'),
  (8,  'Dumbbell Lateral Raise',       'Shoulders', 'Dumbbell'),
  (9,  'Dumbbell Bicep Curl',          'Arms',      'Dumbbell'),
  (10, 'Bulgarian Split Squat',        'Legs',      'Dumbbell'),
  (11, 'Lat Pulldown',                 'Back',      'Cable'),
  (12, 'Seated Cable Row',             'Back',      'Cable'),
  (13, 'Tricep Rope Pushdown',         'Arms',      'Cable'),
  (14, 'Cable Face Pull',              'Shoulders', 'Cable'),
  (15, 'Leg Press',                    'Legs',      'Machine'),
  (16, 'Seated Leg Curl',              'Legs',      'Machine'),
  (17, 'Chest Fly Machine',            'Chest',     'Machine'),
  (18, 'Pull-Up',                      'Back',      'Bodyweight'),
  (19, 'Parallel Bar Dip',             'Chest',     'Bodyweight'),
  (20, 'Hanging Leg Raise',            'Core',      'Bodyweight'),
  (21, 'Ab Wheel Rollout',             'Core',      'Bodyweight'),
  (22, 'Kettlebell Swing',             'Legs',      'Kettlebell'),
  (23, 'Kettlebell Goblet Squat',      'Legs',      'Kettlebell'),
  (24, 'EZ-Bar Skull Crusher',         'Arms',      'Barbell');

-- 3. Programs (16 programs, including "Ad-hoc Training" for standalone workouts)
INSERT INTO Programs (ProgramID, Name, DurationWeeks) VALUES
  (1,  'Ad-hoc Training',             4),
  (2,  'Linear Strength 5x5',         12),
  (3,  'Push Pull Legs Hypertrophy',  8),
  (4,  'Upper Lower Split',           10),
  (5,  'Powerbuilding Foundation',    12),
  (6,  'Full Body Three-Day',         6),
  (7,  'Hypertrophy Upper Focus',     8),
  (8,  'Squat Specialization',        6),
  (9,  'Deadlift Mastery Block',      8),
  (10, 'Bench Peak Cycle',            6),
  (11, 'Athletic Conditioning',       8),
  (12, 'Bodyweight Essentials',       4),
  (13, 'Dumbbell Home Strength',      8),
  (14, 'Kettlebell Power Block',      6),
  (15, 'Posterior Chain Builder',     10),
  (16, 'Deload and Mobility Week',    1);

-- 4. Workouts (24 sessions across Sept, Oct, and Nov 2026)
INSERT INTO Workouts (WorkoutID, UserID, ProgramID, Date, Notes) VALUES
  (1,  1, 2, '2026-09-21', 'Week 1 Squat and Bench opener, clean bar speed'),
  (2,  1, 2, '2026-09-25', 'Week 1 Deadlift and OHP base session'),
  (3,  1, 2, '2026-10-05', 'Week 3 Squat progression at 225 lb'),
  (4,  1, 2, '2026-10-07', 'Week 3 Bench and Row volume focus'),
  (5,  1, 2, '2026-10-09', 'Week 3 Overhead Press and accessory arms'),
  (6,  1, 3, '2026-10-19', 'Lower hypertrophy block, Squat 225 lb for 6 reps'),
  (7,  1, 3, '2026-10-23', 'Pull day with 275 lb Deadlift PR'),
  (8,  1, 5, '2026-11-02', 'Heavy Squat top set 245 lb, solid depth'),
  (9,  1, 5, '2026-11-04', 'Upper push day, Bench hit 165 lb x 5'),
  (10, 1, 5, '2026-11-06', 'Shoulders and back accessories, OHP 105 lb x 5'),
  (11, 1, 5, '2026-11-16', 'Peak Squat single/triple prep at 265 lb x 3'),
  (12, 1, 5, '2026-11-18', 'Peak Bench day 175 lb x 4 plus dumbbell volume'),
  (13, 1, 1, '2026-11-20', 'Ad-hoc heavy Deadlift test 295 lb x 3'),
  (14, 1, 4, '2026-11-24', 'Upper pump and core work before Thanksgiving'),
  (15, 2, 4, '2026-10-06', 'Maya Lower A Squat 135 lb x 5 baseline'),
  (16, 2, 4, '2026-10-13', 'Maya Upper A Bench 95 lb x 5 and Lat Pulldown'),
  (17, 2, 4, '2026-10-27', 'Maya Lower B Squat 155 lb x 5 and RDL'),
  (18, 2, 4, '2026-11-10', 'Maya Bench progression 105 lb x 5'),
  (19, 2, 4, '2026-11-19', 'Maya Squat PR 170 lb x 3 with paused reps'),
  (20, 3, 2, '2026-10-18', 'Jordan full body barbell session'),
  (21, 3, 2, '2026-11-14', 'Jordan Squat 205 lb x 5 and Pull-Ups'),
  (22, 4, 6, '2026-11-08', 'Elena kettlebell and dumbbell circuit'),
  (23, 5, 3, '2026-11-15', 'Marcus heavy pull and posterior chain'),
  (24, 6, 12,'2026-11-22', 'Priya bodyweight strength and core stability');

-- 5. Sets (64 logged sets with progressive overload)
INSERT INTO Sets (SetID, WorkoutID, ExerciseID, SetNumber, Weight, Reps) VALUES
  -- Workout 1 (Alex, 2026-09-21)
  (1,  1, 1,  1, 185.00, 5),
  (2,  1, 1,  2, 205.00, 5),
  (3,  1, 2,  1, 135.00, 5),
  (4,  1, 2,  2, 145.00, 5),
  -- Workout 2 (Alex, 2026-09-25)
  (5,  2, 3,  1, 225.00, 5),
  (6,  2, 3,  2, 255.00, 5),
  (7,  2, 4,  1, 85.00,  5),
  -- Workout 3 (Alex, 2026-10-05)
  (8,  3, 1,  1, 205.00, 5),
  (9,  3, 1,  2, 225.00, 5),
  (10, 3, 15, 1, 320.00, 10),
  (11, 3, 20, 1, 0.00,   12),
  -- Workout 4 (Alex, 2026-10-07)
  (12, 4, 2,  1, 145.00, 5),
  (13, 4, 2,  2, 155.00, 5),
  (14, 4, 5,  1, 135.00, 8),
  (15, 4, 5,  2, 145.00, 8),
  -- Workout 5 (Alex, 2026-10-09)
  (16, 5, 4,  1, 95.00,  5),
  (17, 5, 8,  1, 20.00,  12),
  (18, 5, 9,  1, 30.00,  10),
  (19, 5, 13, 1, 50.00,  12),
  -- Workout 6 (Alex, 2026-10-19)
  (20, 6, 1,  1, 225.00, 6),
  (21, 6, 6,  1, 185.00, 8),
  (22, 6, 16, 1, 110.00, 12),
  -- Workout 7 (Alex, 2026-10-23)
  (23, 7, 3,  1, 255.00, 5),
  (24, 7, 3,  2, 275.00, 5),
  (25, 7, 11, 1, 130.00, 10),
  (26, 7, 12, 1, 120.00, 10),
  -- Workout 8 (Alex, 2026-11-02)
  (27, 8, 1,  1, 225.00, 5),
  (28, 8, 1,  2, 245.00, 5),
  (29, 8, 10, 1, 45.00,  10),
  -- Workout 9 (Alex, 2026-11-04)
  (30, 9, 2,  1, 155.00, 5),
  (31, 9, 2,  2, 165.00, 5),
  (32, 9, 7,  1, 55.00,  10),
  (33, 9, 17, 1, 130.00, 12),
  -- Workout 10 (Alex, 2026-11-06)
  (34, 10, 4,  1, 105.00, 5),
  (35, 10, 14, 1, 45.00,  15),
  (36, 10, 18, 1, 0.00,   10),
  -- Workout 11 (Alex, 2026-11-16)
  (37, 11, 1,  1, 245.00, 3),
  (38, 11, 1,  2, 265.00, 3),
  (39, 11, 15, 1, 360.00, 8),
  -- Workout 12 (Alex, 2026-11-18)
  (40, 12, 2,  1, 165.00, 4),
  (41, 12, 2,  2, 175.00, 4),
  (42, 12, 7,  1, 60.00,  8),
  (43, 12, 24, 1, 70.00,  10),
  -- Workout 13 (Alex, 2026-11-20)
  (44, 13, 3,  1, 275.00, 3),
  (45, 13, 3,  2, 295.00, 3),
  (46, 13, 5,  1, 155.00, 8),
  -- Workout 14 (Alex, 2026-11-24)
  (47, 14, 19, 1, 0.00,   12),
  (48, 14, 9,  1, 35.00,  10),
  (49, 14, 21, 1, 0.00,   15),
  -- Workout 15..19 (Maya, User 2)
  (50, 15, 1,  1, 135.00, 5),
  (51, 16, 2,  1, 95.00,  5),
  (52, 16, 11, 1, 90.00,  10),
  (53, 17, 1,  1, 155.00, 5),
  (54, 17, 6,  1, 135.00, 8),
  (55, 18, 2,  1, 105.00, 5),
  (56, 19, 1,  1, 170.00, 3),
  -- Workout 20..21 (Jordan, User 3)
  (57, 20, 1,  1, 185.00, 5),
  (58, 20, 2,  1, 135.00, 5),
  (59, 21, 1,  1, 205.00, 5),
  (60, 21, 18, 1, 0.00,   8),
  -- Workout 22 (Elena, User 4)
  (61, 22, 22, 1, 35.00,  15),
  (62, 22, 23, 1, 45.00,  12),
  -- Workout 23 (Marcus, User 5)
  (63, 23, 3,  1, 315.00, 3),
  -- Workout 24 (Priya, User 6)
  (64, 24, 18, 1, 0.00,   9);

-- 6. PersonalRecords (19 chronological PRs consistent with logged Sets)
INSERT INTO PersonalRecords (RecordID, UserID, ExerciseID, Weight, Reps, DateAchieved) VALUES
  -- Alex (User 1) Back Squat progression
  (1,  1, 1, 205.00, 5, '2026-09-21'),
  (2,  1, 1, 225.00, 5, '2026-10-05'),
  (3,  1, 1, 225.00, 6, '2026-10-19'),
  (4,  1, 1, 245.00, 5, '2026-11-02'),
  (5,  1, 1, 265.00, 3, '2026-11-16'),
  -- Alex (User 1) Bench Press progression
  (6,  1, 2, 145.00, 5, '2026-09-21'),
  (7,  1, 2, 155.00, 5, '2026-10-07'),
  (8,  1, 2, 165.00, 5, '2026-11-04'),
  (9,  1, 2, 175.00, 4, '2026-11-18'),
  -- Alex (User 1) Deadlift progression
  (10, 1, 3, 255.00, 5, '2026-09-25'),
  (11, 1, 3, 275.00, 5, '2026-10-23'),
  (12, 1, 3, 295.00, 3, '2026-11-20'),
  -- Alex (User 1) Overhead Press progression
  (13, 1, 4, 85.00,  5, '2026-09-25'),
  (14, 1, 4, 95.00,  5, '2026-10-09'),
  (15, 1, 4, 105.00, 5, '2026-11-06'),
  -- Maya (User 2) Squat & Bench progression
  (16, 2, 1, 135.00, 5, '2026-10-06'),
  (17, 2, 1, 155.00, 5, '2026-10-27'),
  (18, 2, 1, 170.00, 3, '2026-11-19'),
  (19, 2, 2, 95.00,  5, '2026-10-13'),
  (20, 2, 2, 105.00, 5, '2026-11-10'),
  -- Jordan (User 3) & Marcus (User 5)
  (21, 3, 1, 185.00, 5, '2026-10-18'),
  (22, 3, 1, 205.00, 5, '2026-11-14'),
  (23, 5, 3, 315.00, 3, '2026-11-15');
