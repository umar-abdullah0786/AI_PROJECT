CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_foundation

CREATE TABLE model_versions (
    id CHAR(32) NOT NULL, 
    model_name VARCHAR(100) NOT NULL, 
    version VARCHAR(64) NOT NULL, 
    artifact_location TEXT NOT NULL, 
    validation_status VARCHAR(64) NOT NULL, 
    metrics_summary TEXT NOT NULL, 
    active BOOL NOT NULL, 
    created_at DATETIME NOT NULL DEFAULT now(), 
    PRIMARY KEY (id), 
    CONSTRAINT uq_model_name_version UNIQUE (model_name, version)
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_unicode_ci;

INSERT INTO alembic_version (version_num) VALUES ('0001_foundation');

-- Running upgrade 0001_foundation -> 0002_platform

CREATE TABLE medical_conditions (
    id VARCHAR(36) NOT NULL, 
    code VARCHAR(100) NOT NULL, 
    display_name VARCHAR(160) NOT NULL, 
    source VARCHAR(100) NOT NULL, 
    active BOOL NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (code)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE TABLE symptom_catalog (
    id VARCHAR(80) NOT NULL, 
    display_name VARCHAR(120) NOT NULL, 
    body_region VARCHAR(80) NOT NULL, 
    active BOOL NOT NULL, 
    PRIMARY KEY (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE TABLE users (
    id VARCHAR(36) NOT NULL, 
    email VARCHAR(191) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    `role` VARCHAR(16) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    created_at DATETIME NOT NULL, 
    last_login_at DATETIME, 
    PRIMARY KEY (id), 
    UNIQUE (email)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_users_role ON users (`role`);

CREATE TABLE allergy_records (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    entered_by VARCHAR(36) NOT NULL, 
    substance VARCHAR(160) NOT NULL, 
    reaction VARCHAR(240) NOT NULL, 
    severity VARCHAR(24) NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(entered_by) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_allergy_records_entered_by ON allergy_records (entered_by);

CREATE INDEX ix_allergy_records_patient_id ON allergy_records (patient_id);

CREATE TABLE appointments (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    doctor_id VARCHAR(36) NOT NULL, 
    scheduled_at DATETIME NOT NULL, 
    duration INTEGER NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    reason VARCHAR(240) NOT NULL, 
    location_or_mode VARCHAR(120) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(doctor_id) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_appointments_doctor_id ON appointments (doctor_id);

CREATE INDEX ix_appointments_patient_id ON appointments (patient_id);

CREATE INDEX ix_appointments_scheduled_at ON appointments (scheduled_at);

CREATE TABLE assessments (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    created_by VARCHAR(36) NOT NULL, 
    severity VARCHAR(24) NOT NULL, 
    onset DATETIME, 
    duration_text VARCHAR(120) NOT NULL, 
    frequency VARCHAR(80) NOT NULL, 
    narrative TEXT NOT NULL, 
    input_snapshot JSON NOT NULL, 
    output_snapshot JSON NOT NULL, 
    model_version VARCHAR(64) NOT NULL, 
    rules_version VARCHAR(64) NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    reviewed_by VARCHAR(36), 
    reviewed_at DATETIME, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(created_by) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id), 
    FOREIGN KEY(reviewed_by) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_assessments_created_by ON assessments (created_by);

CREATE INDEX ix_assessments_patient_id ON assessments (patient_id);

CREATE INDEX ix_assessments_reviewed_by ON assessments (reviewed_by);

CREATE TABLE audit_logs (
    id VARCHAR(36) NOT NULL, 
    actor_id VARCHAR(36), 
    action VARCHAR(80) NOT NULL, 
    entity_type VARCHAR(80) NOT NULL, 
    entity_id VARCHAR(80), 
    patient_id VARCHAR(36), 
    created_at DATETIME NOT NULL, 
    details JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(actor_id) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_actor_id ON audit_logs (actor_id);

CREATE INDEX ix_audit_logs_patient_id ON audit_logs (patient_id);

CREATE TABLE clinical_notes (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    doctor_id VARCHAR(36) NOT NULL, 
    note_type VARCHAR(24) NOT NULL, 
    body TEXT NOT NULL, 
    amended_from_id VARCHAR(36), 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(amended_from_id) REFERENCES clinical_notes (id), 
    FOREIGN KEY(doctor_id) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_clinical_notes_amended_from_id ON clinical_notes (amended_from_id);

CREATE INDEX ix_clinical_notes_doctor_id ON clinical_notes (doctor_id);

CREATE INDEX ix_clinical_notes_patient_id ON clinical_notes (patient_id);

CREATE TABLE consents (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    grantee_id VARCHAR(36) NOT NULL, 
    purpose VARCHAR(80) NOT NULL, 
    scope VARCHAR(80) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    granted_at DATETIME NOT NULL, 
    revoked_at DATETIME, 
    PRIMARY KEY (id), 
    FOREIGN KEY(grantee_id) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_consents_grantee_id ON consents (grantee_id);

CREATE INDEX ix_consents_patient_id ON consents (patient_id);

CREATE TABLE doctor_profiles (
    user_id VARCHAR(36) NOT NULL, 
    specialization VARCHAR(120) NOT NULL, 
    license_number VARCHAR(80) NOT NULL, 
    workplace VARCHAR(120) NOT NULL, 
    verification_status VARCHAR(24) NOT NULL, 
    verification_reason TEXT NOT NULL, 
    approved_at DATETIME, 
    PRIMARY KEY (user_id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE TABLE medical_documents (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    uploaded_by VARCHAR(36) NOT NULL, 
    file_name VARCHAR(191) NOT NULL, 
    storage_key VARCHAR(80) NOT NULL, 
    mime_type VARCHAR(48) NOT NULL, 
    size_bytes INTEGER NOT NULL, 
    checksum VARCHAR(64) NOT NULL, 
    access_scope VARCHAR(24) NOT NULL, 
    kind VARCHAR(24) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id), 
    FOREIGN KEY(uploaded_by) REFERENCES users (id), 
    UNIQUE (storage_key)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_medical_documents_patient_id ON medical_documents (patient_id);

CREATE INDEX ix_medical_documents_uploaded_by ON medical_documents (uploaded_by);

CREATE TABLE medication_records (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    entered_by VARCHAR(36) NOT NULL, 
    name VARCHAR(160) NOT NULL, 
    dose VARCHAR(80) NOT NULL, 
    route VARCHAR(80) NOT NULL, 
    frequency VARCHAR(120) NOT NULL, 
    instructions TEXT NOT NULL, 
    status VARCHAR(24) NOT NULL, 
    source_type VARCHAR(32) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(entered_by) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_medication_records_entered_by ON medication_records (entered_by);

CREATE INDEX ix_medication_records_patient_id ON medication_records (patient_id);

CREATE TABLE notifications (
    id VARCHAR(36) NOT NULL, 
    user_id VARCHAR(36) NOT NULL, 
    type VARCHAR(32) NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    body VARCHAR(300) NOT NULL, 
    read_at DATETIME, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE patient_conditions (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    entered_by VARCHAR(36) NOT NULL, 
    name VARCHAR(160) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    onset_date DATE, 
    notes TEXT NOT NULL, 
    source_type VARCHAR(32) NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(entered_by) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_patient_conditions_entered_by ON patient_conditions (entered_by);

CREATE INDEX ix_patient_conditions_patient_id ON patient_conditions (patient_id);

CREATE TABLE patient_profiles (
    user_id VARCHAR(36) NOT NULL, 
    patient_code VARCHAR(32) NOT NULL, 
    date_of_birth DATE, 
    sex_at_birth VARCHAR(32) NOT NULL, 
    blood_group VARCHAR(12) NOT NULL, 
    phone VARCHAR(32) NOT NULL, 
    emergency_contact VARCHAR(160) NOT NULL, 
    locale VARCHAR(12) NOT NULL, 
    updated_at DATETIME NOT NULL, 
    PRIMARY KEY (user_id), 
    FOREIGN KEY(user_id) REFERENCES users (id), 
    UNIQUE (patient_code)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE TABLE sessions (
    id VARCHAR(36) NOT NULL, 
    user_id VARCHAR(36) NOT NULL, 
    refresh_hash VARCHAR(64) NOT NULL, 
    expires_at DATETIME NOT NULL, 
    revoked BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_sessions_user_id ON sessions (user_id);

CREATE TABLE vital_records (
    id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    entered_by VARCHAR(36) NOT NULL, 
    vital_type VARCHAR(32) NOT NULL, 
    value FLOAT NOT NULL, 
    unit VARCHAR(20) NOT NULL, 
    measured_at DATETIME NOT NULL, 
    source VARCHAR(32) NOT NULL, 
    notes TEXT NOT NULL, 
    corrected_from_id VARCHAR(36), 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(corrected_from_id) REFERENCES vital_records (id), 
    FOREIGN KEY(entered_by) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_vital_records_corrected_from_id ON vital_records (corrected_from_id);

CREATE INDEX ix_vital_records_entered_by ON vital_records (entered_by);

CREATE INDEX ix_vital_records_measured_at ON vital_records (measured_at);

CREATE INDEX ix_vital_records_patient_id ON vital_records (patient_id);

CREATE INDEX ix_vital_records_vital_type ON vital_records (vital_type);

CREATE TABLE assessment_symptoms (
    id VARCHAR(36) NOT NULL, 
    assessment_id VARCHAR(36) NOT NULL, 
    symptom_id VARCHAR(80) NOT NULL, 
    severity VARCHAR(24) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(assessment_id) REFERENCES assessments (id), 
    FOREIGN KEY(symptom_id) REFERENCES symptom_catalog (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_assessment_symptoms_assessment_id ON assessment_symptoms (assessment_id);

CREATE INDEX ix_assessment_symptoms_symptom_id ON assessment_symptoms (symptom_id);

CREATE TABLE doctor_patient_links (
    id VARCHAR(36) NOT NULL, 
    doctor_id VARCHAR(36) NOT NULL, 
    patient_id VARCHAR(36) NOT NULL, 
    consent_id VARCHAR(36) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    start_at DATETIME NOT NULL, 
    end_at DATETIME, 
    PRIMARY KEY (id), 
    FOREIGN KEY(consent_id) REFERENCES consents (id), 
    FOREIGN KEY(doctor_id) REFERENCES users (id), 
    FOREIGN KEY(patient_id) REFERENCES users (id), 
    CONSTRAINT uq_doctor_patient UNIQUE (doctor_id, patient_id)
)CHARSET=utf8mb4 ENGINE=InnoDB;

CREATE INDEX ix_doctor_patient_links_consent_id ON doctor_patient_links (consent_id);

CREATE INDEX ix_doctor_patient_links_doctor_id ON doctor_patient_links (doctor_id);

CREATE INDEX ix_doctor_patient_links_patient_id ON doctor_patient_links (patient_id);

CREATE TABLE prediction_candidates (
    id VARCHAR(36) NOT NULL, 
    assessment_id VARCHAR(36) NOT NULL, 
    condition_code VARCHAR(160) NOT NULL, 
    `rank` INTEGER NOT NULL, 
    raw_score FLOAT NOT NULL, 
    score_type VARCHAR(32) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(assessment_id) REFERENCES assessments (id)
)CHARSET=utf8mb4 ENGINE=InnoDB COLLATE utf8mb4_unicode_ci;

CREATE INDEX ix_prediction_candidates_assessment_id ON prediction_candidates (assessment_id);

UPDATE alembic_version SET version_num='0002_platform' WHERE alembic_version.version_num = '0001_foundation';

