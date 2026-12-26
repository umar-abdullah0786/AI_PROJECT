# Original project review and initial foundation plan

## ZIP inspection

The supplied archive was about 225 MB (19,431 entries), dominated by a Windows .venv, Git internals and caches. The actual app lives under Symptom-Triage-Assistant-Project/medical-ml-assistant.

| Original source | Actual responsibility |
|---|---|
| app.py | Streamlit interface, symptom selection, English/Urdu UI, explanations and downloadable summaries |
| src/data.py | CSV load, column/label cleaning, deduplicate, experimental team-defined urgency tiers |
| src/augment.py | Symptom dropout for training folds |
| src/train_eval.py | Comparison of Decision Tree, KNN, Logistic Regression and ANN/MLP, nested CV and final bundle |
| src/predict.py | Exact symptom vector construction, model loading, prediction, raw scores, contribution-by-occlusion and follow-up questions |
| models/final_model.joblib | Existing trained Logistic Regression, classes, ordered symptoms, profiles, tiers and parameters |
| data/training_data.csv / test_data.csv | Original supplied public disease-symptom data |
| tests/test_core.py | 8 original regression/data checks |
| reports/results.json | Original research evaluation metadata |

The deployed pickle records scikit-learn 1.9.1; original archive's .venv advertises 1.10.0. Pin the artifact's serialization version rather than assuming the archived environment is correct. Preserve original model bytes and ordered symptom keys. The baseline uses the model bundle's own symptom list to generate its binary input vector, not a newly sorted catalogue. The ordered list exactly matches the cleaned dataset feature order, 132 features. Training: 4,920 rows, 304 unique rows, 41 conditions. The original published test set has 42 rows; 41 patterns also occur in training. This is not an independent clinical benchmark. Neither raw model probabilities nor team-defined tiers constitute clinical validation.

The original ML research source, data, model, report metadata, asset and original tests are retained in legacy/. The virtual environment, caches, .git history, large intermediate evaluation artifact and original report/screenshots were excluded because they are not needed to run the code. The two inputs remain unchanged.

## File-level plan

- Root: database/01_setup_xampp.sql, .gitignore and README.md.
- Backend: app/main.py, core/config.py, db/base.py, db/session.py, api/v1/router.py and status.py, schemas/status.py, models/model_version.py, db/seed.py, alembic.ini and migration files, environment and requirements files, tests.
- Frontend: package.json, package-lock.json, tsconfig.json, vite.config.ts, index.html, src/main.tsx, app/App.tsx, shared Logo and StatusCards components, Overview/SystemStatus/Roadmap pages, API client, CSS tokens and frontend tests.
- Legacy: selectively extracted code/assets/data/model; new frozen inference fixture and regression tests, exact model-version requirements.
- Documentation: original review, generated MySQL SQL, README setup and verification report.

The PDF specified the first implementation as Phase 0. This current full release adds the subsequent phases on top of that foundation; see PHASE_COVERAGE.md for actual implementation and limitations.

## Decisions carried from blueprint

React handles presentation, FastAPI is the sole data-access boundary, MySQL/MariaDB stores records (the user selected XAMPP instead of PostgreSQL), and model code is isolated from HTTP and data access. Use UUIDs and UTC timestamps. Establish authorization/consent before enabling patient data. Keep assessments immutable/versioned and separate descriptive trends from unvalidated forecasting.
