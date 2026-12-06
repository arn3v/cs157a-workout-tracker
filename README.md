# Workout Tracking Database System

**Course.** CS 157A, Introduction to Database Management Systems, Section 04, Fall 2026 at San José State University.  
**Instructor.** Dr. Tahereh Arabghalizi.  
**Team members.** Sujan Nandikol Sunilkumar (`017872517`) and Arnav Gupta (`018093374`).

## Overview

The Workout Tracking Database System is a three-tier Python and MySQL 8.0 web application for logging strength workouts, recording sets, detecting personal records, and reviewing training progress. Flask 3 renders Jinja2 HTML pages styled with Bootstrap 5. Application logic and data access run parameterized SQL straight through `mysql-connector-python` with no ORM. Data lives in a six-table Boyce-Codd Normal Form schema in MySQL 8.0 (`Users`, `Exercises`, `Programs`, `Workouts`, `Sets`, and `PersonalRecords`).

## Prerequisites

- **Recommended.** Docker Engine and Docker Compose v2. On macOS without Docker Desktop, run `colima start` for a local Docker daemon.
- **Local fallback without Docker.** Python 3.12 (`uv` or `venv`) and MySQL 8.0.

## Quick start with Docker Compose

```bash
git clone https://github.com/arn3v/cs157a-workout-tracker.git
cd cs157a-workout-tracker
cp .env.example .env
docker compose up --build -d
```

Open the app at `http://localhost:5050`. Host port `5050` maps to container port `5000` to avoid macOS AirPlay Receiver conflicts, and you can override `APP_PORT` in `.env`.

### Seeded demo accounts

All 16 seeded lifters share the password **`demo1234`**, stored as PBKDF2-SHA256 hashes.

- **Primary demo user.** `alex.rivera@example.com` and `demo1234`. Includes 14 logged workouts from September to November 2026 and PR progressions for Squat, Bench, Deadlift, and Overhead Press.
- **Isolation check user.** `maya.lin@example.com` and `demo1234`. Provides a separate history to test user-scoped SQL queries.

## Architecture and directory layout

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
    docker_init.sh         # First-boot container initializer for schema and seed data
    init_db.sh             # Disposable demo database reset script targeting workout_tracker_demo
```

## Dependencies and database configuration

### Python dependencies (`requirements.txt`)

- `Flask>=3.0,<4.0` handles HTTP routing and Jinja2 HTML rendering.
- `mysql-connector-python>=8.4,<10.0` connects directly to MySQL 8.0 with parameterized `%s` cursors and no ORM.
- `python-dotenv>=1.0,<2.0` loads `.env` environment settings.
- `Werkzeug>=3.0,<4.0` provides `pbkdf2:sha256` password hashing and verification.
- `pytest>=8.0,<9.0` runs the automated test suite.

### Environment variables (`.env`)

Copy `.env.example` to `.env`, and never commit `.env` to Git.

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

### Paths and permissions

- Shell scripts `scripts/init_db.sh` and `scripts/docker_init.sh` need execute permission (`chmod +x scripts/*.sh`).
- Docker Compose mounts `./db` read-only at `/opt/db` and `./scripts/docker_init.sh` read-only at `/docker-entrypoint-initdb.d/01_init.sh`.
- MySQL data persists in the named Docker volume `mysql_data`.

## Local MySQL setup outside Docker

Follow these steps when running against a local MySQL 8.0 install instead of Docker:

1. Start local MySQL 8.0 and create the `workout_app` user with privileges on `workout_tracker.*`:
   ```sql
   CREATE USER IF NOT EXISTS 'workout_app'@'localhost' IDENTIFIED BY 'workout_pass_dev';
   GRANT ALL PRIVILEGES ON workout_tracker.* TO 'workout_app'@'localhost';
   FLUSH PRIVILEGES;
   ```
2. Load the schema and seed data:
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

## Resetting the disposable demo database

`scripts/init_db.sh` refuses to wipe non-demo databases such as `workout_tracker`. Run this command to reset `workout_tracker_demo` back to the seeded baseline, where Alex's best `Back Squat` PR is `265.00 lb x 3`, and start the demo app against it:

```bash
./scripts/init_db.sh && docker compose -f docker-compose.yml -f docker-compose.demo.yml up -d
```

Switch the container back to the primary `workout_tracker` database:

```bash
docker compose up -d
```

Rebuild the Docker volume from scratch:

```bash
docker compose down -v
docker compose up --build -d
```

## Running automated tests

Start MySQL with `docker compose up -d mysql` or local MySQL, then run the host test suite:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

Alternatively, run `pytest` inside the `app` container:

```bash
docker compose exec app pytest -q
```

## BCNF schema overview

All six tables satisfy Boyce-Codd Normal Form, mark every column `NOT NULL`, and contain at least 15 seeded rows:

- **`Users`** (`UserID` PK, `Name`, `Email` UNIQUE, `PasswordHash`)
- **`Exercises`** (`ExerciseID` PK, `Name`, `MuscleGroup`, `Equipment`, UNIQUE `(Name, Equipment)`)
- **`Programs`** (`ProgramID` PK, `Name` UNIQUE, `DurationWeeks` CHECK `> 0`)
- **`Workouts`** (`WorkoutID` PK, `UserID` FK, `ProgramID` FK, `Date`, `Notes`)
- **`Sets`** (`SetID` PK, `WorkoutID` FK ON DELETE CASCADE, `ExerciseID` FK ON DELETE RESTRICT, `SetNumber`, `Weight`, `Reps`, UNIQUE `(WorkoutID, ExerciseID, SetNumber)`)
- **`PersonalRecords`** (`RecordID` PK, `UserID` FK, `ExerciseID` FK, `Weight`, `Reps`, `DateAchieved`)

See the ER diagram at [docs/er-diagram.png](docs/er-diagram.png) and the DDL at [db/create_schema.sql](docs/create_schema.sql).

## Known limitations

- **Coach role out of scope.** The proposal mentioned a secondary coach role, which has no table in the ER diagram and remains future work.
- **PR milestone history persistence.** Editing or deleting an older set leaves existing `PersonalRecords` rows intact. Lifters can delete incorrect milestones on the Personal Records page.
- **Volume unit convention.** Weights save as entered (`DECIMAL(6,2)`) and assume consistent pounds across sessions.
