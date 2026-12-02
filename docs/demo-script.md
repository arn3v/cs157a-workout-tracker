# Live Demo & Presentation Script (12 Minutes)

**Presentation Slot:** Wednesday, December 2, 2026 (Section 04 Extra-Credit Slot — Confirmed)  
**Target Duration:** 12:00 (must stay strictly within **10–15 minutes**)  
**Delivery Rules:**
- **Do NOT read notes** during the talk or live demo; use key bullet points on slides as prompts.
- Each member speaks to their own part (Sujan: UI, overview, CRUD; Arnav: schema/BCNF, SQL, DAO, testing).
- If recording a backup Zoom video at any point, **keep both faces visible on camera**.

---

## Pre-Presentation Setup (Do 5 Minutes Before Starting)

1. Start Docker / Colima and launch the application against a freshly reset disposable demo database (`workout_tracker_demo`):
   ```bash
   ./scripts/init_db.sh && docker compose -f docker-compose.yml -f docker-compose.demo.yml up -d
   ```
2. Confirm `http://localhost:5050/login` loads cleanly in the browser.
3. Keep a terminal tab ready only if showing `db/queries.sql` or `git log` briefly.

---

## Timed Runbook

### Part 1 — Slides 1–11 (0:00 – 4:00)

- **0:00 – 1:30 | Sujan (Slides 1–5):**
  - Introduce the project title (*Workout Tracking Database System*), CS 157A Section 04, and roles.
  - Explain why lifters need a relational database instead of loose notes, who uses the system (authenticated lifters), and how PBKDF2-SHA256 login + `WHERE UserID = %s` keeps each lifter's workouts isolated.
- **1:30 – 3:15 | Arnav (Slides 6–8, 10–11):**
  - Walk through `er-diagram.png`: 6 tables, 6 relationships, `Sets` as the many-to-many junction between `Workouts` and `Exercises`, all columns `NOT NULL` (using `"Ad-hoc Training"` for unprogrammed workouts).
  - State BCNF clearly using the `Exercises.MuscleGroup` example.
  - Briefly preview the 3-tier Python + Flask + `mysql-connector-python` + MySQL 8.0 architecture (no ORM).
- **3:15 – 4:00 | Sujan (Slide 9 & Slide 12):**
  - Summarize CRUD + search/filter/sort + automatic PR detection, then announce the live demo on Slide 12.

---

### Part 2 — Live Application Demo (4:00 – 9:30)

Switch browser to `http://localhost:5050/login` (do not improvise clicks):

1. **Login (4:00 – 4:25 | Sujan):**
   - Sign in as `alex.rivera@example.com` / `demo1234`.
   - Point out the Dashboard (`SELECT`): Alex's recent workouts table and Current Best PRs (`Back Squat 265 lb x 3`, `Deadlift 295 lb x 3`).
2. **Browse, Search, Filter, Sort (4:25 – 5:10 | Sujan):**
   - Open **Exercises** -> filter `Muscle Group = Legs`, `Equipment = Barbell`, type `Squat` -> click **Apply Filters** -> show `Back Squat` result.
   - Briefly point out Add Exercise / Edit / Delete (and mention FK `RESTRICT` protects referenced exercises).
3. **Add Workout + Automatic PR Detection (5:10 – 6:30 | Sujan):**
   - Click **Log Workout** (`/workouts/new`).
   - Date: `2026-11-28`, Program: `Powerbuilding Foundation`, Notes: `In-class live demo squat PR`.
   - Row 1: `Back Squat`, Weight: `275`, Reps: `3`.
   - Click **Save Workout** -> point out the green saved message **and** the blue **"New PR achieved on Back Squat: 275.00 lb x 3 reps"** banner!
4. **Edit & Verify (6:30 – 7:20 | Sujan):**
   - On the workout detail page, click **Edit** on Set #1.
   - Change Weight from `275.00` to `280.00` and click **Save Set**.
   - Show the updated weight (`280.00 lb`) and updated session volume (`840 lb`) on screen.
5. **Delete & Verify Removal (7:20 – 8:00 | Sujan):**
   - Click **Delete Workout** (confirm prompt) -> automatically returns to `/workouts`.
   - Point out the flash confirmation (`Workout #25 and its sets were deleted`) and verify the demo workout is gone from the history table (`ON DELETE CASCADE` cleaned up its set).
6. **Custom SQL Search & Reports (8:00 – 9:30 | Arnav):**
   - Open **Reports & Search** (`/reports`).
   - Run Custom Set Search: `From Date = 2026-10-01`, `Min Weight = 200`, `Muscle Group = Legs`, `Sort By = Weight (High-Low)` -> click **Run Custom Search**.
   - Expand **"Show Parameterized SQL Query Executed"** for 5–10 seconds to show the direct `%s`-bound multi-table `JOIN` SQL.
   - Scroll briefly past **Weekly Volume by Muscle Group** (`SUM(Weight * Reps)`), **Monthly Workout Counts**, and **PR History for Back Squat**.

---

### Part 3 — Wrap-up & Slides 13–16 (9:30 – 12:00)

- **9:30 – 10:15 | Sujan (Slide 13):** Recap the 5 operations just demonstrated live (`SELECT`, `INSERT` + PR, `UPDATE`, `DELETE`, custom search).
- **10:15 – 11:15 | Arnav (Slides 14–15):** Highlight error handling (HTTP 503 when MySQL stops, FK protection), 20/20 automated `pytest` checks, and the seed data audit (>= 15 rows per table, 0 NULLs).
- **11:15 – 12:00 | Both (Slide 16):** Summarize conclusion + future enhancements (coach role, progression charts, kg/lb units) and invite instructor/class Q&A (leaves 3 minutes inside the 15-minute hard cap).
