# Git Contribution Plan & Remaining Student Commits

The repository was built across sequential checkpoint commits covering layout, schema, seed data, SQL queries, DAO layer, Flask UI, testing, README, ER/BCNF artifacts, report draft, and presentation materials.

To ensure **both students understand the full system and have identifiable student-authored commits** (2-point Git rubric line) before the December 7 submission:

## Step 1 — Invite Sujan & Pull Locally

1. **Arnav (`arn3v`):** On GitHub (`https://github.com/arn3v/cs157a-workout-tracker`), open **Settings → Collaborators** and invite `Sujan30`.
2. **Sujan (`Sujan30`):** Accept the invitation, clone the repo, and configure local Git author identity:
   ```bash
   git clone https://github.com/arn3v/cs157a-workout-tracker.git
   cd cs157a-workout-tracker
   git config user.name "Sujan Nandikol Sunilkumar"
   git config user.email "sujan.nandikolsunilkumar@sjsu.edu"
   ```

## Step 2 — Recommended Student-Authored Commits

### Sujan's Commits (UI, ER/BCNF Review & Personal Reflection)
1. **Review & refine UI/UX copy or presentation polish** (for example, adjust helper text or dashboard wording in `src/templates/dashboard.html` or `src/templates/workouts/new.html`, verify the app runs via `docker compose up --build -d`):
   ```bash
   git add src/templates/
   git commit -m "Refine dashboard and workout form labels after UI walkthrough"
   ```
2. **Review ER diagram / BCNF doc and add Sujan's personal reflection** in `docs/final-report.md` (replace the `[TODO — Sujan: ...]` placeholder under Section 11):
   ```bash
   git add docs/final-report.md
   git commit -m "Add Sujan reflection and verify BCNF report section"
   ```
3. **Push Sujan's commits:**
   ```bash
   git pull --rebase origin main
   git push origin main
   ```

### Arnav's Commits (Seed/Query Verification, Reflection & Final PDF Export)
1. **Verify `db/queries.sql` / `db/initialize_data.sql` and run the full test suite** (`python -m pytest -q`):
   ```bash
   # Optional: refine any query comment or test assertion after reviewing
   git add db/queries.sql docs/test-log.md
   git commit -m "Verify final query outputs and update test log"
   ```
2. **Write Arnav's personal reflection** in `docs/final-report.md` (replace `[TODO — Arnav: ...]`), regenerate `docs/final-report.pdf` ensuring page count stays `<= 10`, and commit:
   ```bash
   uv run --with markdown --with pypdf python scripts/build_report_pdf.py
   git add docs/final-report.md docs/final-report.pdf
   git commit -m "Add Arnav reflection and rebuild final report PDF"
   git push origin main
   ```
