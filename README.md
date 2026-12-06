# Workout Tracking Database System

**Course:** CS 157A — Introduction to Database Management Systems, Section 04 (Fall 2026, San José State University)  
**Instructor:** Dr. Tahereh Arabghalizi  
**Team Members:**
- Sujan Nandikol Sunilkumar (Student ID: `017872517`)
- Arnav Gupta (Student ID: `018093374`)

## Overview

The Workout Tracking Database System is a three-tier Python and MySQL 8.0 web application for logging strength-training workouts, tracking individual sets, automatically detecting personal records (PRs), and analyzing training progress over time. Its presentation tier uses Flask 3, Jinja2, and Bootstrap 5 HTML forms; its application-logic/DAO tier uses parameterized SQL executed directly through `mysql-connector-python` (with no ORM); and its data tier runs on a six-table BCNF relational schema in MySQL 8.0 (`Users`, `Exercises`, `Programs`, `Workouts`, `Sets`, and `PersonalRecords`).

## Prerequisites

- **Recommended (Docker):** Docker Engine + Docker Compose v2 (on macOS without Docker Desktop, `colima start` provides a local account-free Docker daemon).
- **Local fallback (without Docker for app/tests):** Python 3.12 (`uv` or `venv`) and MySQL 8.0.

## Quick Start (Docker Compose)

```bash
git clone https://github.com/arn3v/cs157a-workout-tracker.git
cd cs157a-workout-tracker
cp .env.example .env
docker compose up --build -d
```

Open the application in your browser at:

- **URL:** `http://localhost:5050` (port `5050` is mapped to container port `5000` to avoid macOS ControlCenter / AirPlay Receiver conflicts on port `5000`; override `APP_PORT` in `.env` if needed).

### Seeded Demo Accounts

All 16 seeded fictional lifters share the demo password **`demo1234`** (stored as PBKDF2-SHA256 hashes):

- **Primary Demo User:** `alex.rivera@example.com` / `demo1234` (14 logged workouts across Sept–Nov 2026 and progressive Squat, Bench, Deadlift, and OHP PRs)
- **Isolation Check User:** `maya.lin@example.com` / `demo1234` (separate workout history used to verify user-scoped SQL queries)

## Architecture & Directory Layout

```text
cs157a-workout-tracker/
  README.md
  Dockerfile
  docker-compose.yml
  .env.example
  requirements.txt
  src/                     # Presentation tier (Flask 3 factory, blueprints, presenters, Jinja2 UI)
    app.py
    presenters/
    routes/
    templates/
    static/
  lib/                     # Application-logic & DAO tier (direct mysql-connector-python SQL, no ORM)
    db.py                  # Connection settings, transaction context manager, MySQL error translation
    auth.py                # PBKDF2-SHA256 hashing and verification
    queries.py             # Parameterized CRUD and report SQL constants
    repositories/          # Commented CRUD & filter/sort DAOs for all 6 tables + reports
    services/              # Atomic workout logging and automatic PR detection
  db/
    create_schema.sql      # Official BCNF DDL for all 6 tables, constraints, and indexes
    initialize_data.sql    # Official seed script (>= 15 rows per table, zero NULL columns)
    queries.sql            # Runnable verification, report, and custom search SQL queries
  tests/                   # Automated pytest suite (DAO, constraints, security, Flask routes)
  docs/                    # ER diagram, BCNF write-up, report, slide outline, demo & test logs
  scripts/
    docker_init.sh         # First-boot container initializer for schema + seed data
    init_db.sh             # Disposable demo database reset script (targets workout_tracker_demo)
```

## Dependencies & Database Configuration

### Python Dependencies (`requirements.txt`)

- `Flask>=3.0,<4.0` — HTTP routing and Jinja2 HTML rendering
- `mysql-connector-python>=8.4,<10.0` — Direct MySQL 8.0 driver (parameterized `%s` cursors; no ORM)
- `python-dotenv>=1.0,<2.0` — Loads `.env` environment settings
- `Werkzeug>=3.0,<4.0` — `pbkdf2:sha256` password hashing and verification
- `pytest>=8.0,<9.0` — Automated test runner

### Environment Variables (`.env`)

Copy `.env.example` to `.env` (never commit `.env` to Git):

| Variable | Default in `.env.example` | Purpose |
| --- | --- | --- |
| `MYSQL_HOST` | `127.0.0.1` | Hostname for local `pytest` / local Python (`app` container overrides to `mysql`) |
| `MYSQL_PORT` | `3306` | Exposed MySQL TCP port |
| `MYSQL_DATABASE` | `workout_tracker` | Target MySQL database name |
| `MYSQL_USER` | `workout_app` | Application database user created by Docker Compose |
| `MYSQL_PASSWORD` | `workout_pass_dev` | Application user password |
| `MYSQL_ROOT_PASSWORD` | `root_pass_dev` | Root password used for schema initialization and container healthchecks |
| `FLASK_SECRET_KEY` | `replace-with-a-random-secret-key` | Flask signed session cookie key |
| `APP_PORT` | `5050` | Host port mapped to container port `5000` |

### Paths & Permissions

- Shell scripts `scripts/init_db.sh` and `scripts/docker_init.sh` require execute permission (`chmod +x scripts/*.sh`).
- Docker Compose mounts `./db` read-only at `/opt/db` and `./scripts/docker_init.sh` read-only into `/docker-entrypoint-initdb.d/01_init.sh`.
- MySQL data persists in the named Docker volume `mysql_data`.

## Local MySQL Fallback (Running App Outside Docker)

If running against a local MySQL 8.0 installation instead of Docker:

1. Start local MySQL 8.0 and create the `workout_app` user with privileges on `workout_tracker.*`:
   ```sql
   CREATE USER IF NOT EXISTS 'workout_app'@'localhost' IDENTIFIED BY 'workout_pass_dev';
   GRANT ALL PRIVILEGES ON workout_tracker.* TO 'workout_app'@'localhost';
   FLUSH PRIVILEGES;
   ```
2. Load schema and seed data:
   ```bash
   mysql -u root -p < db/create_schema.sql
   mysql -u root -p workout_tracker < db/initialize_data.sql
   ```
3. Create a Python 3.12 virtual environment, install packages, and start Flask:
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   python -m src.app
   ```

## Resetting the Disposable Demo Database

`scripts/init_db.sh` preserves the app's PR history behavior and refuses to wipe non-demo databases (such as `workout_tracker`). To reset the disposable `workout_tracker_demo` database back to the clean seeded state (`Back Squat` PR at `265.00 lb x 3`) and run the demo app against it:

```bash
./scripts/init_db.sh && docker compose -f docker-compose.yml -f docker-compose.demo.yml up -d
```

To switch the container back to the primary `workout_tracker` database:

```bash
docker compose up -d
```

Or rebuild the Docker volume from scratch:

```bash
docker compose down -v
docker compose up --build -d
```

## Running Automated Tests

With MySQL running (via `docker compose up -d mysql` or local MySQL):

```bash
# Using local Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

Or run `pytest` inside the running `app` container:

```bash
docker compose exec app pytest -q
```

## Schema Overview (BCNF)

All six tables satisfy Boyce–Codd Normal Form (BCNF), disallow `NULL` on every column (`NOT NULL`), and are populated with at least 15 rows per table:

- **`Users`** (`UserID` PK, `Name`, `Email` UNIQUE, `PasswordHash`)
- **`Exercises`** (`ExerciseID` PK, `Name`, `MuscleGroup`, `Equipment`, UNIQUE `(Name, Equipment)`)
- **`Programs`** (`ProgramID` PK, `Name` UNIQUE, `DurationWeeks` CHECK `> 0`)
- **`Workouts`** (`WorkoutID` PK, `UserID` FK, `ProgramID` FK, `Date`, `Notes`)
- **`Sets`** (`SetID` PK, `WorkoutID` FK ON DELETE CASCADE, `ExerciseID` FK ON DELETE RESTRICT, `SetNumber`, `Weight`, `Reps`, UNIQUE `(WorkoutID, ExerciseID, SetNumber)`)
- **`PersonalRecords`** (`RecordID` PK, `UserID` FK, `ExerciseID` FK, `Weight`, `Reps`, `DateAchieved`)

See the rendered ER diagram at [docs/er-diagram.png](docs/er-diagram.png) and full DDL in [db/create_schema.sql](db/create_schema.sql).

## Known Limitations

- **Coach role out of scope:** The proposal mentioned a secondary coach role, which has no table in the ER diagram and is deferred to future work.
- **PR milestone history persistence:** Editing or deleting an older set does not retroactively delete existing `PersonalRecords` milestone rows; users can manage individual PR entries from the Personal Records page if correcting an errant milestone.
- **Volume unit convention:** Weights are stored numerically as entered (`DECIMAL(6,2)`), assuming consistent pounds (`lb`) across a user's logged sessions.
