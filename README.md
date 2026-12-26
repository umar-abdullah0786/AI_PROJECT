# MediSense AI — Full academic platform (XAMPP MySQL/MariaDB)

**START HERE.** This is one complete source ZIP for the academic demonstration, implementing the main Patient, Doctor and Admin workflows from the MediSense AI blueprint. It is an educational research prototype, not a medical device, diagnosis system or production healthcare service. Use fictional information only.

## 1. Required software

- Windows with XAMPP (Apache + MySQL/MariaDB + phpMyAdmin)
- Python 3.12 (use the Windows Python launcher, `py -3.12`)
- Node.js 20.19+ or 22.12+ and npm
- VS Code or another editor
- Optional: Tesseract OCR installed and on Windows PATH (only if using scanned document OCR)

No Docker or PostgreSQL needed. The React frontend and FastAPI backend are separate processes; Apache is used for phpMyAdmin, not for running React or Python.

## 2. Database setup in XAMPP

1. Open XAMPP Control Panel; start **Apache** and **MySQL**.
2. Open http://localhost/phpmyadmin.
3. Select the SQL tab at server level and run the included `database/01_setup_xampp.sql` (paste the file contents or import it).
4. The script creates the database `medisense` and its local database-scoped user. It does not drop any existing data. Check that the database appears at left.
5. If you have a different MySQL port, user or password, change DATABASE_URL in `backend/.env` below.

Do **not** import the generated migration SQL separately. Alembic will create all tables and upgrade an existing Phase 0 database automatically.

## 3. Backend (PowerShell terminal 1)

Open the extracted **medisense-ai** folder in VS Code. From its root:

```powershell
cd backend
py -3.12 -m venv .venv
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The seed is idempotent; it creates fictional users, a symptom/condition catalogue and sample health records. If you already configured `.env`, do not overwrite it. For a new local secret, use `py -3.12 -c "import secrets; print(secrets.token_urlsafe(48))"` and set JWT_SECRET in `.env`. The example database account and JWT secret are local demo defaults only.

Verify: http://localhost:8000/health, http://localhost:8000/api/v1/status, http://localhost:8000/docs (interactive API).

## 4. Frontend (PowerShell terminal 2)

From the project root in a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev
```

Open **http://localhost:5173**. If the frontend can't connect, ensure the backend process is running on port 8000 and MySQL on port 3306 (or the port configured in .env).

For a Linux/macOS development setup, use `python3.12 -m venv .venv`, `cp .env.example .env` and `./.venv/bin/python` instead of the PowerShell commands. The database is still MySQL/MariaDB.

## 5. Demo logins

All accounts are fictional and are created by the seed. Password for each is **DemoPass123!**.

| Role | Email | Demo workflow |
|---|---|---|
| Patient | patient@medisense.test | Records, vitals, assessment, reports, consent |
| Doctor (approved) | doctor@medisense.test | Authorized Sara Demo records, review, notes, appointments |
| Admin | admin@medisense.test | Users, doctor verification, audit and model registry |
| Patient 2 | patient2@medisense.test | Independent record access; no initial doctor consent |
| Patient 3 | patient3@medisense.test | Independent account |
| Doctor 2 (pending) | doctor2@medisense.test | Admin verification workflow |

The login screen can autofill the first three demo accounts. Register a fictional patient or doctor to exercise registration. Doctors need admin approval, and patient record access requires active patient-granted consent; neither approval alone nor admin status grants clinical access.

## 6. Demonstration sequence

1. **Patient:** sign in, edit profile, record conditions/allergies/medication and vitals, then view the live trend charts and timeline.
2. Assess fictional symptoms and acknowledge the research limitations. Select a self-reported emergency to demonstrate that the model does not run. Candidate labels are uncalibrated, not a diagnosis.
3. Grant an approved doctor access, request an appointment, upload a fictional document and generate a protected PDF summary. Share the report with the assigned doctor explicitly.
4. **Doctor:** sign in, open assigned patients, view records and trends, review an assessment with a note, add clinician-entered records, and confirm/reschedule appointments.
5. **Admin:** verify the pending fictional doctor, create/deactivate accounts, inspect consent metadata and audit logs, and view model metadata.
6. Revoke doctor consent as the patient; the doctor can no longer access that patient's records or shared document.
7. Import fictional wearable measurements via CSV (columns: vital_type,value,unit,measured_at). For example, `pulse,75,bpm,2026-12-24T10:00:00Z`. Use the exact units shown in the UI.
8. Use PDF text extraction or optional local OCR for documents and the Help Center's non-medical platform FAQ.

## 7. Scope and limitations

Core Phases 0–7 are implemented in this source release: auth, patient records, symptom research adapter, history analytics, doctor portal, admin portal, appointments, notifications and reports. Phase 8 includes CSV device import, text extraction, optional local OCR via Tesseract, and a deterministic platform help assistant. Live wearable integrations, external chatbot APIs, email/SMS delivery and clinical validation require separate credentials, approvals and testing; they are not faked as working features. A clinical future-disease forecast is intentionally disabled. Phase 9 includes tests, access controls, hashed credentials, token revocation, audit records, file access/checksums, development-only configuration and backup instructions. Production deployment, penetration testing, clinical review and real-data validation are not complete.

Emergency handling is a self-reported demo flag, not a clinically reviewed triage ruleset. Original experimental model scores and team-defined tiers are exposed only as unvalidated research output. The original model is preserved byte-for-byte, using its own ordered features; the benchmark has substantial overlap with training data. No treatment is recommended or prescribed by AI. Real patient data, actual treatment decisions, or clinical forecasting must never be entered or attempted.

## 8. Tests and database verification

Backend (activate the same environment or use its executable):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q tests
$env:RUN_MYSQL_INTEGRATION="1"
.\.venv\Scripts\python.exe -m pytest -q tests/test_mysql_integration.py
Remove-Item Env:RUN_MYSQL_INTEGRATION
.\.venv\Scripts\python.exe -m alembic check
```

The opt-in MySQL test requires a running, migrated, seeded XAMPP database. Default workflow tests use a disposable in-memory SQLite database only for exercising the HTTP contracts and authorization; application configuration requires MySQL/MariaDB and SQL is compiled for that dialect.

Frontend:

```powershell
cd frontend
npm test
npm run build
```

Original ML regression:

```powershell
cd legacy
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-regression.txt
.\.venv\Scripts\python.exe -m pytest -q tests
```

The original classifier artifact was serialized in scikit-learn 1.9.1; it is pinned to that version. Never load arbitrary joblib files.

## 9. Project tree

```text
medisense-ai/
  backend/
    app/api/v1/       Auth, patient, assessment, operations, documents
    app/core/         Settings, token/role/access checks
    app/models/       Relational schema and model registry
    app/schemas/      Pydantic input validation
    app/repositories/ Scoped data helpers
    app/services/     Protected files and PDF generation
    app/ml/           Original classifier adapter
    app/analytics/    Descriptive trends
    app/db/           MySQL connection and fictional seed
    alembic/          Foundation + full platform migrations
    tests/            API, workflow and compatibility tests
  frontend/
    src/app/          Responsive role-specific navigation and sign-in
    src/features/     Patient, doctor and admin workflows
    src/services/     Typed API client
    src/styles/       Navy/teal responsive design
  database/           XAMPP database setup script
  legacy/             Original ML research and regression fixtures
  docs/               Design decision, phase coverage, tests, SQL and backups
```

Read docs/PHASE_COVERAGE.md, docs/VERIFICATION.md, docs/DATABASE_DECISION.md and docs/BACKUP_AND_SECURITY.md for details.
