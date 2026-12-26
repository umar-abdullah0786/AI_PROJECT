"""Relational platform schema. All records are for fictional academic demos."""
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import Column, String, DateTime, Date, Boolean, Float, Integer, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declared_attr
from app.db.base import Base

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def pk():
    return Column(String(36), primary_key=True, default=lambda: str(uuid4()))
def ref(table, nullable=False, index=True):
    return Column(String(36), ForeignKey(table), nullable=nullable, index=index)
def stamp():
    return Column(DateTime, default=now, nullable=False)
class Table:
    @declared_attr
    def __table_args__(cls):
        return {"mysql_engine":"InnoDB","mysql_charset":"utf8mb4","mysql_collate":"utf8mb4_unicode_ci"}

class User(Table, Base):
    __tablename__="users"
    id=pk()
    email=Column(String(191), unique=True, nullable=False)
    password_hash=Column(String(255), nullable=False)
    name=Column(String(120), nullable=False)
    role=Column(String(16), nullable=False, index=True)
    status=Column(String(20), default="active", nullable=False)
    created_at=stamp()
    last_login_at=Column(DateTime, nullable=True)

class Session(Table, Base):
    __tablename__="sessions"
    id=pk()
    user_id=ref("users.id")
    refresh_hash=Column(String(64), nullable=False)
    expires_at=Column(DateTime, nullable=False)
    revoked=Column(Boolean, default=False, nullable=False)
    created_at=stamp()

class PatientProfile(Table, Base):
    __tablename__="patient_profiles"
    user_id=Column(String(36), ForeignKey("users.id"), primary_key=True)
    patient_code=Column(String(32), unique=True, nullable=False)
    date_of_birth=Column(Date, nullable=True)
    sex_at_birth=Column(String(32), default="", nullable=False)
    blood_group=Column(String(12), default="", nullable=False)
    phone=Column(String(32), default="", nullable=False)
    emergency_contact=Column(String(160), default="", nullable=False)
    locale=Column(String(12), default="en", nullable=False)
    updated_at=stamp()

class DoctorProfile(Table, Base):
    __tablename__="doctor_profiles"
    user_id=Column(String(36), ForeignKey("users.id"), primary_key=True)
    specialization=Column(String(120), default="", nullable=False)
    license_number=Column(String(80), default="", nullable=False)
    workplace=Column(String(120), default="", nullable=False)
    verification_status=Column(String(24), default="pending", nullable=False)
    verification_reason=Column(Text, default="", nullable=False)
    approved_at=Column(DateTime, nullable=True)

class Consent(Table, Base):
    __tablename__="consents"
    id=pk()
    patient_id=ref("users.id")
    grantee_id=ref("users.id")
    purpose=Column(String(80), default="doctor_review", nullable=False)
    scope=Column(String(80), default="clinical_records", nullable=False)
    status=Column(String(20), default="active", nullable=False)
    granted_at=stamp()
    revoked_at=Column(DateTime, nullable=True)

class DoctorPatientLink(Table, Base):
    __tablename__="doctor_patient_links"
    __table_args__=(UniqueConstraint("doctor_id","patient_id",name="uq_doctor_patient"),{"mysql_engine":"InnoDB","mysql_charset":"utf8mb4","mysql_collate":"utf8mb4_unicode_ci"})
    id=pk()
    doctor_id=ref("users.id")
    patient_id=ref("users.id")
    consent_id=ref("consents.id")
    status=Column(String(20), default="active", nullable=False)
    start_at=stamp()
    end_at=Column(DateTime, nullable=True)

class Symptom(Table, Base):
    __tablename__="symptom_catalog"
    id=Column(String(80), primary_key=True)
    display_name=Column(String(120), nullable=False)
    body_region=Column(String(80), default="General", nullable=False)
    active=Column(Boolean, default=True, nullable=False)

class MedicalCondition(Table, Base):
    __tablename__="medical_conditions"
    id=pk()
    code=Column(String(100), unique=True, nullable=False)
    display_name=Column(String(160), nullable=False)
    source=Column(String(100),default="research_catalogue",nullable=False)
    active=Column(Boolean,default=True,nullable=False)

class PatientCondition(Table, Base):
    __tablename__="patient_conditions"
    id=pk()
    patient_id=ref("users.id")
    entered_by=ref("users.id")
    name=Column(String(160),nullable=False)
    status=Column(String(32),default="reported",nullable=False)
    onset_date=Column(Date,nullable=True)
    notes=Column(Text,default="",nullable=False)
    source_type=Column(String(32),nullable=False)
    created_at=stamp()

class Allergy(Table, Base):
    __tablename__="allergy_records"
    id=pk()
    patient_id=ref("users.id")
    entered_by=ref("users.id")
    substance=Column(String(160),nullable=False)
    reaction=Column(String(240),default="",nullable=False)
    severity=Column(String(24),default="unspecified",nullable=False)
    status=Column(String(24),default="reported",nullable=False)
    created_at=stamp()

class Medication(Table, Base):
    __tablename__="medication_records"
    id=pk()
    patient_id=ref("users.id")
    entered_by=ref("users.id")
    name=Column(String(160),nullable=False)
    dose=Column(String(80),default="",nullable=False)
    route=Column(String(80),default="",nullable=False)
    frequency=Column(String(120),default="",nullable=False)
    instructions=Column(Text,default="",nullable=False)
    status=Column(String(24),default="reported",nullable=False)
    source_type=Column(String(32),nullable=False)
    created_at=stamp()

class Vital(Table, Base):
    __tablename__="vital_records"
    id=pk()
    patient_id=ref("users.id")
    entered_by=ref("users.id")
    vital_type=Column(String(32),nullable=False,index=True)
    value=Column(Float,nullable=False)
    unit=Column(String(20),nullable=False)
    measured_at=Column(DateTime,nullable=False,index=True)
    source=Column(String(32),nullable=False)
    notes=Column(Text,default="",nullable=False)
    corrected_from_id=ref("vital_records.id",nullable=True)
    created_at=stamp()

class Assessment(Table, Base):
    __tablename__="assessments"
    id=pk()
    patient_id=ref("users.id")
    created_by=ref("users.id")
    severity=Column(String(24),nullable=False)
    onset=Column(DateTime,nullable=True)
    duration_text=Column(String(120),default="",nullable=False)
    frequency=Column(String(80),default="",nullable=False)
    narrative=Column(Text,default="",nullable=False)
    input_snapshot=Column(JSON,nullable=False)
    output_snapshot=Column(JSON,nullable=False)
    model_version=Column(String(64),nullable=False)
    rules_version=Column(String(64),nullable=False)
    status=Column(String(24),default="pending_review",nullable=False)
    reviewed_by=ref("users.id",nullable=True)
    reviewed_at=Column(DateTime,nullable=True)
    created_at=stamp()

class AssessmentSymptom(Table, Base):
    __tablename__="assessment_symptoms"
    id=pk()
    assessment_id=ref("assessments.id")
    symptom_id=Column(String(80),ForeignKey("symptom_catalog.id"),nullable=False,index=True)
    severity=Column(String(24),nullable=False)

class PredictionCandidate(Table, Base):
    __tablename__="prediction_candidates"
    id=pk()
    assessment_id=ref("assessments.id")
    condition_code=Column(String(160),nullable=False)
    rank=Column(Integer,nullable=False)
    raw_score=Column(Float,nullable=False)
    score_type=Column(String(32),default="raw_model_score",nullable=False)

class ClinicalNote(Table, Base):
    __tablename__="clinical_notes"
    id=pk()
    patient_id=ref("users.id")
    doctor_id=ref("users.id")
    note_type=Column(String(24),nullable=False)
    body=Column(Text,nullable=False)
    amended_from_id=ref("clinical_notes.id",nullable=True)
    created_at=stamp()

class Appointment(Table, Base):
    __tablename__="appointments"
    id=pk()
    patient_id=ref("users.id")
    doctor_id=ref("users.id")
    scheduled_at=Column(DateTime,nullable=False,index=True)
    duration=Column(Integer,default=30,nullable=False)
    status=Column(String(24),default="requested",nullable=False)
    reason=Column(String(240),default="",nullable=False)
    location_or_mode=Column(String(120),default="Campus demo clinic",nullable=False)
    created_at=stamp()

class MedicalDocument(Table, Base):
    __tablename__="medical_documents"
    id=pk()
    patient_id=ref("users.id")
    uploaded_by=ref("users.id")
    file_name=Column(String(191),nullable=False)
    storage_key=Column(String(80),unique=True,nullable=False)
    mime_type=Column(String(48),nullable=False)
    size_bytes=Column(Integer,nullable=False)
    checksum=Column(String(64),nullable=False)
    access_scope=Column(String(24),default="private",nullable=False)
    kind=Column(String(24),default="document",nullable=False)
    created_at=stamp()

class Notification(Table, Base):
    __tablename__="notifications"
    id=pk()
    user_id=ref("users.id")
    type=Column(String(32),nullable=False)
    title=Column(String(120),nullable=False)
    body=Column(String(300),nullable=False)
    read_at=Column(DateTime,nullable=True)
    created_at=stamp()

class AuditLog(Table, Base):
    __tablename__="audit_logs"
    id=pk()
    actor_id=ref("users.id",nullable=True)
    action=Column(String(80),nullable=False,index=True)
    entity_type=Column(String(80),nullable=False)
    entity_id=Column(String(80),nullable=True)
    patient_id=ref("users.id",nullable=True)
    created_at=stamp()
    details=Column(JSON,nullable=False,default=dict)
