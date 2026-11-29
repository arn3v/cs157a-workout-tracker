# Test and Validation Log

## Phase 3 — Seed Verification and SQL Query Execution

- **Date:** 2026-11-28
- **Environment:** Docker `mysql:8.0` container (`workout_tracker_mysql`), `mysql-connector-python` / `mysql` CLI
- **Command:** `docker exec -i workout_tracker_mysql mysql -u workout_app -pworkout_pass_dev workout_tracker < db/queries.sql`
- **Result:** Exit code 0 (all queries succeeded)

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
2. **PR History (`Back Squat`, ExerciseID 1):**
   - `2026-09-21`: `205.00 x 5`
   - `2026-10-05`: `225.00 x 5`
   - `2026-10-19`: `225.00 x 6`
   - `2026-11-02`: `245.00 x 5`
   - `2026-11-16`: `265.00 x 3`
3. **Monthly Workout Counts:**
   - `2026-11`: `7` workouts (`3` programs)
   - `2026-10`: `5` workouts (`2` programs)
   - `2026-09`: `2` workouts (`1` program)
4. **Workouts in Program 5 (`Powerbuilding Foundation`):** 5 sessions returned with set counts and session tonnage (`4410.00`, `3710.00`, `2800.00`, `2540.00`, `1200.00`).
5. **Custom Search (Sets >= 200 lb, `2026-10-01` to `2026-11-30`):** 13 sets returned (Leg Press `360.00 x 8`, Deadlift `295.00 x 3`, Squat `265.00 x 3`, etc.).
6. **Transactional CRUD Demo:** `INSERT` Workout + Set -> `SELECT` -> `UPDATE` Set (`275.00 x 3` to `280.00 x 4`) -> `DELETE` Workout (cascade) -> `ROLLBACK` verified `0` leftover rows.
