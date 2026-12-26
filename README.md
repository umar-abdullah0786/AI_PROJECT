
MediSense AI — Health Records and Symptom Assessment (XAMPP MySQL/MariaDB)
START HERE. This is a full-stack academic project with Patient, Doctor and Admin portals and a context-aware Random Forest model. It is an educational research prototype, not a medical device, diagnosis system or production healthcare service. Use fictional information only.

1. Required software
Windows with XAMPP (Apache + MySQL/MariaDB + phpMyAdmin)
Python 3.12 (use the Windows Python launcher, py -3.12)
Node.js 20.19+ or 22.12+ and npm
VS Code or another editor
Optional: Tesseract OCR installed and on Windows PATH (only if using scanned document OCR)
No Docker or PostgreSQL needed. The React frontend and FastAPI backend are separate processes; Apache is used for phpMyAdmin, not for running React or Python.

2. Database setup in XAMPP
Open XAMPP Control Panel; start Apache and MySQL.
Open http://localhost/phpmyadmin.
Select the SQL tab at server level and run the included database/01_setup_xampp.sql (paste the file contents or import it).
The script creates the database medisense and its local database-scoped user. It does not drop any existing data. Check that the database appears at left.
If you have a different MySQL port, user or password, change DATABASE_URL in backend/.env below.
Do not import the generated migration SQL separately. Alembic will create all tables and upgrade an existing Phase 0 database automatically.

3. Backend (PowerShell terminal 1)
Open the extracted medisense-ai folder in VS Code. From its root:

cd backend
py -3.12 -m venv .venv
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m app.ml.context_model
$env:CONTEXT_MODEL_ENABLED="true"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
The Random Forest artifact is included in this repository, so you do not need to retrain it. The registration command adds the supported symptoms and model version to your own local MySQL database. To enable the context model permanently, add or update CONTEXT_MODEL_ENABLED=true in backend/.env (do not commit that file). The PowerShell environment variable in the commands above enables it for that terminal session.

The seed is idempotent; it creates fictional users, a symptom/condition catalogue and sample health records. If you already configured .env, do not overwrite it. For a new local secret, use py -3.12 -c "import secrets; print(secrets.token_urlsafe(48))" and set JWT_SECRET in .env. The example database account and JWT secret are local demo defaults only.

Verify: http://localhost:8000/health, http://localhost:8000/api/v1/status, http://localhost:8000/docs (interactive API).

4. Frontend (PowerShell terminal 2)
From the project root in a second terminal:

cd frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev
Open http://localhost:5173. If the frontend can't connect, ensure the backend process is running on port 8000 and MySQL on port 3306 (or the port configured in .env).

For a Linux/macOS development setup, use python3.12 -m venv .venv, cp .env.example .env and ./.venv/bin/python instead of the PowerShell commands. The database is still MySQL/MariaDB.

5. Demo logins
All accounts are fictional and are created by the seed. Password for each is DemoPass123!.

Role	Email	Demo workflow
Patient	patient@medisense.test	Records, vitals, assessment, reports, consent
Doctor (approved)	doctor@medisense.test	Authorized Sara Demo records, review, notes, appointments
Admin	admin@medisense.test	Users, doctor verification, audit and model registry
Patient 2	patient2@medisense.test	Independent record access; no initial doctor consent
Patient 3	patient3@medisense.test	Independent account
Doctor 2 (pending)	doctor2@medisense.test	Admin verification workflow
The login screen can autofill the first three demo accounts. Register a fictional patient or doctor to exercise registration. Doctors need admin approval, and patient record access requires active patient-granted consent; neither approval alone nor admin status grants clinical access.

6. Demonstration sequence
Patient: sign in, open Import health report, upload a sample PDF or enter health history manually. Review and confirm extracted details before saving. Add recent health readings and view the trend charts and timeline.
Select supported fictional symptoms and acknowledge the research limitations. The Random Forest ranks three possible simulator-condition labels using recognized records and symptoms. Select a self-reported emergency to demonstrate the model bypass. Model scores are not medically validated probabilities.
Grant an approved doctor access, request an appointment, upload a fictional document and generate a protected PDF summary. Share the report with the assigned doctor explicitly.
Doctor: sign in, open assigned patients, view records and trends, review an assessment with a note, add clinician-entered records, and confirm/reschedule appointments.
Admin: verify the pending fictional doctor, create/deactivate accounts, inspect consent metadata and audit logs, and view model metadata.
Revoke doctor consent as the patient; the doctor can no longer access that patient's records or shared document.
Import fictional wearable measurements via CSV (columns: vital_type,value,unit,measured_at). For example, pulse,75,bpm,2026-12-24T10:00:00Z. Use the exact units shown in the UI.
Use PDF text extraction or optional local OCR for documents and the Help Center's non-medical platform FAQ.
7. Machine learning model: Context Random Forest
The current demo uses a trained RandomForestClassifier with 220 decision trees and 15 simulated condition classes. Each tree learns patterns using sampled training data and features. The forest combines the trees' predictions and ranks up to three condition candidates.

Model inputs
Input	Supported features
Selected symptoms	39 indicators
Previous health conditions	127 indicators
Allergies	19 indicators
Medicine history	128 indicators
Recent vital readings	9 values and 9 missing-value flags
Only recognized features are passed to the trained model. The patient reviews report text and confirms structured fields before the records are saved. Unknown terms can be stored in the health record but are not treated as model evidence.

Training and testing
The dataset is generated using Synthea v3.4.0, not real patient records. The split is by synthetic patient group, so no patient occurs in both training and test sets.

Split	Patient groups	Episodes
Training (75% by groups)	465	5,486
Testing (25% by groups)	156	1,871
Total	621	7,357
Model	Held-out accuracy	Macro F1
Random Forest, symptoms only	64.14%	0.755
Random Forest, all five input groups	94.60%	0.800
The all-input model scored 30.46 percentage points higher on the same held-out synthetic test cases. Its top-three accuracy was 100% on that test set. These numbers describe simulator data only and do not establish real-world diagnostic accuracy or clinical safety. The old Logistic Regression used a different dataset; its results are not directly comparable. The original Logistic Regression model is retained as a fallback when context mode is disabled, and historical assessments retain their model versions.

Model files included
File (under backend/app/ml/)	Purpose
context_model.py	Loads the model, registers it in MySQL and ranks results
context_features.py	Converts recognized inputs into numerical features
context_report.py	Supports reviewed PDF import
context_assets/context_model.joblib	Trained Random Forest artifact (about 4.2 MB)
context_assets/training_cases.csv	Derived synthetic training/evaluation data
context_assets/context_metrics.json	Test scores and evaluation details
context_assets/train_context.py	Training script
context_assets/prepare_synthea.py	Dataset preparation script
Optional reproducible retraining from the backend folder:

.\.venv\Scripts\python.exe -m app.ml.context_assets.train_context app/ml/context_assets/training_cases.csv app/ml/context_assets/context_model.joblib
.\.venv\Scripts\python.exe -m app.ml.context_model
Do not load untrusted joblib artifacts. The separate simulated visit-setting model missed all six held-out emergency visits and is not deployed. The context model does not predict clinical urgency; an authorized doctor must review results. Educational use only.

8. Scope and limitations
Core Phases 0–7 are implemented in this source release: auth, patient records, symptom research adapter, history analytics, doctor portal, admin portal, appointments, notifications and reports. Phase 8 includes CSV device import, text extraction, optional local OCR via Tesseract, and a deterministic platform help assistant. Live wearable integrations, external chatbot APIs, email/SMS delivery and clinical validation require separate credentials, approvals and testing; they are not faked as working features. A clinical future-disease forecast is intentionally disabled. Phase 9 includes tests, access controls, hashed credentials, token revocation, audit records, file access/checksums, development-only configuration and backup instructions. Production deployment, penetration testing, clinical review and real-data validation are not complete.

Emergency handling is a self-reported demo flag, not a clinically reviewed triage ruleset. The context model ranks simulated condition labels and requests doctor review; it cannot decide whether someone is normal, safe to wait, or experiencing a medical emergency. The legacy research model is preserved, and its original benchmark had substantial overlap with training data. No treatment is recommended or prescribed by AI. Real patient data, actual treatment decisions, or clinical forecasting must never be entered or attempted.

9. Tests and database verification
Backend (activate the same environment or use its executable):

cd backend
.\.venv\Scripts\python.exe -m pytest -q tests
$env:RUN_MYSQL_INTEGRATION="1"
.\.venv\Scripts\python.exe -m pytest -q tests/test_mysql_integration.py
Remove-Item Env:RUN_MYSQL_INTEGRATION
.\.venv\Scripts\python.exe -m alembic check
The opt-in MySQL test requires a running, migrated, seeded XAMPP database. Default workflow tests use a disposable in-memory SQLite database only for exercising the HTTP contracts and authorization; application configuration requires MySQL/MariaDB and SQL is compiled for that dialect.

Frontend:

cd frontend
npm test
npm run build
Original ML regression:

cd legacy
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-regression.txt
.\.venv\Scripts\python.exe -m pytest -q tests
The original classifier artifact was serialized in scikit-learn 1.9.1; it is pinned to that version. Never load arbitrary joblib files.

10. Project tree
medisense-ai/
  backend/
    app/api/v1/       Auth, patient, assessment, operations, documents
    app/core/         Settings, token/role/access checks
    app/models/       Relational schema and model registry
    app/schemas/      Pydantic input validation
    app/repositories/ Scoped data helpers
    app/services/     Protected files and PDF generation
    app/ml/           Context Random Forest, report import, and legacy adapter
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
After the context upgrade, 13 backend tests and 3 frontend tests passed; the production frontend build succeeded. One live MySQL integration test was skipped in automated verification. The context workflow was tested using a disposable SQLite database.

Read docs/PHASE_COVERAGE.md, docs/VERIFICATION.md, docs/DATABASE_DECISION.md and docs/BACKUP_AND_SECURITY.md for details.

11. Updating an existing GitHub project
Commit the new model code, trained artifact, synthetic dataset, metrics, report import UI, tests, and README to the existing Git repository. The included .gitignore excludes .env, .venv, node_modules, dist, and backend/private_storage/. Do not commit genuine credentials, medical records, database dumps, or personal documents.

From the project root, review the changes before pushing:

git status --short
git add -A
git diff --cached --name-only
git commit -m "Add context Random Forest model and update README"
git push
Before committing, cancel any unwanted staged file with git restore --staged <path>. Do not commit secrets even if they are already tracked. If you have an existing clone, run git pull, start XAMPP MySQL, and repeat the backend model registration command. New clones should follow Sections 2–4 above. Each developer uses their own local MySQL database and their own .env; Git does not share local database contents.

