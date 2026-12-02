# CS 157A Canvas Submission & Presentation Checklist

**Important Rule:** Every team member (**Sujan** and **Arnav**) **must submit every assignment individually** on Canvas (`https://sjsu.instructure.com/courses/1632567`), even though you share one project repository.

---

## 1. Extra-Credit Live In-Class Presentation — Wednesday, December 2, 2026

- **Slot Status:** **Confirmed** for Section 04 (10–15 minutes, working application required).
- **Pre-Class Readiness:**
  - [ ] Start Docker (`colima start` if needed) and run `./scripts/init_db.sh && docker compose -f docker-compose.yml -f docker-compose.demo.yml up -d` before class so the disposable `workout_tracker_demo` database has fresh seed data (`Back Squat` PR at `265 lb x 3`).
  - [ ] Confirm `http://localhost:5050` loads `alex.rivera@example.com` / `demo1234`.
  - [ ] Upload `docs/Workout_Tracker_Presentation.pptx` to Google Slides (or open in PowerPoint) and verify all 16 slides display cleanly.
  - [ ] Rehearse the 12-minute timed script (`docs/demo-script.md`) **without reading notes**.
  - [ ] Review `docs/qa-notes.md` so both members can explain BCNF, keys, FKs, three-tier connections, and direct SQL.
  - [ ] Never refer to the project as a Java application (it is **Python 3.12 + Flask 3 + `mysql-connector-python` + MySQL 8.0**).
  - *(Note: Because the December 2 live in-class slot is confirmed, you upload **only the slides** for Canvas assignment `7835726`—no recorded Zoom video is required. If anything unexpectedly prevents presenting live, record a 10–15 minute Zoom video with both faces visible on camera and submit both the video link and slides.)*

---

## 2. Canvas Assignment 1: Project Presentation + Slides (`7835726`, 20 pts)

- **Deadline:** Monday, December 7, 2026, 11:59 PM Pacific Time
- [ ] **Sujan** individually uploads the final slide deck (`.pptx` or exported PDF/Google Slides link as specified on Canvas).
- [ ] **Arnav** individually uploads the same final slide deck.

---

## 3. Canvas Assignment 2: Final Project Report and Code (`7835730`, 45 pts)

- **Deadline:** Monday, December 7, 2026, 11:59 PM Pacific Time
- [ ] Both **Sujan** and **Arnav** write their own genuine reflections under Section 11 in `docs/final-report.md`.
- [ ] Rebuild `docs/final-report.pdf` (`uv run --with markdown --with pypdf python scripts/build_report_pdf.py`) and verify **page count is `<= 10` pages**.
- [ ] Verify both names, student IDs, and `@sjsu.edu` emails appear on Page 1 of `docs/final-report.pdf`.
- [ ] Both **Sujan** and **Arnav** push their own commits to GitHub (see `docs/git-contribution-plan.md`).
- [ ] Verify clean zip (`Nandikol_Gupta_CS157A_WorkoutTracker.zip`) contains no `.env`, `.venv`, or `__pycache__` if uploading a zip alongside/instead of the GitHub link.
- [ ] **Sujan** individually submits `final-report.pdf` + code zip / GitHub repository link on Canvas.
- [ ] **Arnav** individually submits `final-report.pdf` + code zip / GitHub repository link on Canvas.
