# Blueprint phase coverage

Database decision: XAMPP MySQL/MariaDB supersedes PostgreSQL from the PDF. All phases use the same database, with portable UUID strings and UTC timestamps.

| Phase | Delivered demo functionality |
|---|---|
| 0 | Vite React TypeScript, FastAPI, MySQL/PyMySQL, SQLAlchemy, Alembic, health/readiness, navy/teal responsive design |
| 1 | Registration, Argon2ID hash, JWT access + rotating refresh sessions, logout/revoke, separate portals and role/server authorization |
| 2 | Patient profiles, conditions, allergies, medication, timestamped vital records and correction links |
| 3 | Searchable symptom catalogue, original Logistic Regression adapter, input/output snapshots, candidate score/explanation, experimental limitation, self-reported emergency bypass |
| 4 | Vitals charts, last/previous/change, recurrent symptom counts, health timeline; no unvalidated forecasting |
| 5 | Doctor directory, consent grant/revoke, assigned patient detail, assessment review, clinical note/amendment, clinician-entered medication/condition, follow-up |
| 6 | Admin counts, create/deactivate patient/doctor accounts, doctor approve/reject/suspend, oversight of link metadata, audit search, model registry; no unrestricted clinical access |
| 7 | Appointments request/confirm/reschedule/cancel/complete, notifications and in-app appointment reminders, private documents, explicit share, PDF summary/download |
| 8 | Local CSV import, text extraction, optional local Tesseract OCR, fixed non-medical help assistant. External wearable API and chat AI not connected; optional provider-dependent features are deliberately not simulated. |
| 9 | API/UI/regression tests, MySQL migration SQL, scoped access, Argon2id, refresh rotation, basic auth throttling, sanitized error handling, checksum-protected files, local-only settings, backup procedure. Independent clinical and deployment/security validation remain out of scope. |

The project is a fictional student demonstration. Do not deploy it publicly or use it for real patient data. Clinical-only functions require separate qualified clinician review. The clinical ruleset from the PDF is not invented or claimed validated; the model is unvalidated.
