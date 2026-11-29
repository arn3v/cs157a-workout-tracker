# Slide Deck Outline (16 Slides)

Deck file: [Workout_Tracker_Presentation.pptx](Workout_Tracker_Presentation.pptx)  
Target duration: **12 minutes** (hard cap: **15 minutes**).

| Slide # | Title | Speaker | Key Visual / Content |
| ---: | --- | --- | --- |
| 1 | Title Slide | Sujan | Project title, CS 157A Section 04, Dr. Arabghalizi, Dec 2, 2026, team names & roles (Python 3.12 + Flask 3 + MySQL 8.0) |
| 2 | Agenda | Sujan | Roadmap of problem, schema, features, live demo, testing, and future work |
| 3 | Introduction & System Overview | Sujan | What the system tracks across 6 tables + three-tier Python/MySQL stack |
| 4 | Objectives & Motivation | Sujan | Why relational SQL beats ad-hoc notes; integrity constraints & analytics |
| 5 | Users & How They Access the System | Sujan | `/login` & `/register`, PBKDF2-SHA256 hashing, session `UserID` SQL isolation |
| 6 | Entity-Relationship Diagram (BCNF) | Arnav | Full `docs/er-diagram.png` showing PK, FK, UK, NOT NULL, and 1:N cardinalities |
| 7 | Tables, Keys & Cardinalities | Arnav | Summary table of all 6 tables, FKs (`CASCADE`/`RESTRICT`), and `"Ad-hoc Training"` no-NULL rule |
| 8 | Boyce–Codd Normal Form (BCNF) | Arnav | Superkey justification + concrete example: `MuscleGroup` lives on `Exercises`, not `Sets` |
| 9 | Key Features — Add, View, Update, Delete | Sujan | Overview of CRUD operations across workouts, sets, exercises, and programs |
| 10 | Unique Features — Search, Auto PRs & Reports | Arnav | Automatic PR comparison rule, multi-criteria search/filter/sort, weekly volume & monthly counts |
| 11 | Three-Tier Architecture & Direct Driver | Arnav | Embedded `docs/architecture-diagram.png`; direct `mysql-connector-python` without ORM |
| 12 | Live Application Demo | Both | Demo checkpoint slide listing the exact 7-step flow before switching to `http://localhost:5050` |
| 13 | Demo Recap — Verified SQL Operations | Sujan | Recap of SELECT, INSERT + PR alert, UPDATE, DELETE + cascade verify, and custom search |
| 14 | Non-Functional Requirements & Error Handling | Arnav | PBKDF2 hashing, `%s` parameterized SQL, HTTP 503 when MySQL stops, Docker Compose |
| 15 | Testing & Sample Data Verification | Arnav | 20/20 pytest pass, seed audit table (16, 24, 16, 24, 64, 23 rows; 0 NULLs) |
| 16 | Conclusion, Future Work & Q&A | Both | Summary + Coach role, charts, kg/lb toggle + Q&A prompt |
