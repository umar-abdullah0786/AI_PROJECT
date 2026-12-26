
MediSense AI — Context-Aware Symptom Assessment
Air University, Kamra Campus — Department of Computer Science — Artificial Intelligence (BSCS-F24B VB) Complex Computing Activity (CCA), Fall 2026 — Instructor: Mustajab Hussain

Team: Umar Abdullah (245387), Jawad Mustafa (245195)

A full-stack health management application with separate Patient, Doctor and Admin dashboards. Patients can upload a sample health report or enter their health history manually, record vital readings and select current symptoms. The AI model ranks three possible simulated conditions using all five supported input groups. A doctor can review the saved result after the patient grants permission.

This is an educational project, not a medical diagnosis, prescription or clinically validated triage service. Use sample data only.

Algorithms
Random Forest: the main, context-aware model (220 decision trees, 15 simulated condition classes).
Logistic Regression: the original symptom-only model, retained as a fallback and for historical assessments.
Decision Tree, KNN and ANN (MLP): comparison algorithms from the original symptom-only research project.
The new Random Forest learns from five input groups: selected symptoms, previous health conditions, allergies, medicines and recent vital readings. It combines the results of many decision trees to rank condition candidates.

Model results
Model	Test accuracy	Macro F1
Random Forest (symptoms only)	64.14%	0.755
Random Forest (all five inputs)	94.60%	0.800
Dataset	Patient groups	Records
Training (75% by patient group)	465	5,486
Testing (25% by patient group)	156	1,871
Total	621	7,357
The context model improved test accuracy by 30.46 percentage points on the same held-out synthetic dataset. No patient group appears in both sets. The results are not clinical accuracy, and the original Logistic Regression scores are not directly comparable because they use a different dataset.

Quick start
Requirements: XAMPP (MySQL/MariaDB and Apache), Python 3.12, Node.js and npm.

Start Apache and MySQL in XAMPP. Open phpMyAdmin and run database/01_setup_xampp.sql.
Open the project in VS Code.
Backend (PowerShell terminal 1)

cd backend
py -3.12 -m venv .venv
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m app.ml.context_model
$env:CONTEXT_MODEL_ENABLED="true"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
Keep your own MySQL connection settings in backend/.env. Add CONTEXT_MODEL_ENABLED=true to that file for permanent local activation. Never upload your private .env to GitHub. The trained model is included, so retraining is not required. If you already have the project installed, register the model and restart the backend.

Frontend (PowerShell terminal 2, from project root)

cd frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev
Open http://localhost:5173.

Example
Sign in as a sample patient.
Upload a sample PDF report or add your health history manually.
Review and save recognized conditions, allergies and medicines.
Add health readings and select current symptoms.
View three possible simulated condition candidates and their model scores.
Give an approved doctor access to review the saved result.
The model does not decide clinical urgency. A self-reported emergency bypasses the model, and doctor review is needed to determine urgency.

Layout
Path	Purpose
frontend/	React, TypeScript and Tailwind CSS dashboards
backend/app/api/v1/	FastAPI endpoints
backend/app/models/	SQLAlchemy database models
backend/app/ml/context_model.py	Random Forest inference and registration
backend/app/ml/context_features.py	Feature preparation
backend/app/ml/context_report.py	Reviewed PDF report import
backend/app/ml/context_assets/context_model.joblib	Trained model
backend/app/ml/context_assets/training_cases.csv	Synthetic dataset
backend/app/ml/context_assets/context_metrics.json	Model test results
backend/app/ml/context_assets/train_context.py	Model training script
backend/tests/	Backend automated tests
database/	XAMPP MySQL setup
legacy/	Original ML experiments and Logistic Regression model
docs/	Project and verification documentation
Data source
The new context model uses simulated patients from Synthea v3.4.0. The original symptom-only project used the public Disease Prediction from Symptoms dataset. The new model uses a separate synthetic dataset and is not clinically validated.

Links
Frontend: http://localhost:5173
API documentation: http://localhost:8000/docs
Database: http://localhost/phpmyadmin
