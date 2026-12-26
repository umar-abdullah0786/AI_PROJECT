"""Idempotent synthetic demo seed, never run against real clinical records."""
from hashlib import sha256
from datetime import timedelta
from pathlib import Path
from sqlalchemy import select
from app.db.session import session_factory
from app.models import *
from app.core.security import password_hash
from app.ml.adapter import catalogue,model_version,library
DEMO_PASSWORD="DemoPass123!"
def seed(db):
    digest=model_version()
    if not db.scalar(select(ModelVersion).where(ModelVersion.version==digest)):
        db.add(ModelVersion(model_name="Logistic Regression",version=digest,artifact_location="legacy/models/final_model.joblib",validation_status="experimental_not_clinically_validated",metrics_summary="304 unique training rows; 132 symptoms; 41 conditions; 41/42 published test overlap.",active=False))
    for key in catalogue():
        if not db.get(Symptom,key):db.add(Symptom(id=key,display_name=key.replace("_"," ").title()))
    bundle,_=library()
    for label in bundle["classes"]:
        if not db.scalar(select(MedicalCondition).where(MedicalCondition.code==label)):
            db.add(MedicalCondition(code=label,display_name=label))
    users={}
    for name,email,role_ in [("Demo Administrator","admin@medisense.test","admin"),("Dr. Amina Demo","doctor@medisense.test","doctor"),("Dr. Bilal Demo","doctor2@medisense.test","doctor"),("Sara Demo","patient@medisense.test","patient"),("Ali Demo","patient2@medisense.test","patient"),("Noor Demo","patient3@medisense.test","patient")]:
        u=db.scalar(select(User).where(User.email==email))
        if not u:
            u=User(name=name,email=email,role=role_,password_hash=password_hash(DEMO_PASSWORD))
            db.add(u);db.flush()
            if role_=="patient":db.add(PatientProfile(user_id=u.id,patient_code="DEMO-"+u.id[:8].upper()))
            if role_=="doctor":db.add(DoctorProfile(user_id=u.id,specialization="General practice (fictional)",license_number="DEMO-"+u.id[:8],workplace="Demo clinic",verification_status="approved" if email=="doctor@medisense.test" else "pending"))
        users[email]=u
    db.flush();p=users["patient@medisense.test"];doctor=users["doctor@medisense.test"]
    if not db.scalar(select(DoctorPatientLink).where(DoctorPatientLink.patient_id==p.id,DoctorPatientLink.doctor_id==doctor.id)):
        c=Consent(patient_id=p.id,grantee_id=doctor.id);db.add(c);db.flush();db.add(DoctorPatientLink(patient_id=p.id,doctor_id=doctor.id,consent_id=c.id))
    if not db.scalar(select(Vital).where(Vital.patient_id==p.id)):
        for typ,unit,values in [("pulse","bpm",[72,76,74,78,73]),("temperature","°C",[36.6,36.8,36.7,36.9,36.7]),("weight","kg",[62,62.1,62.3,62.2,62.4]),("spo2","%",[98,97,98,99,98])]:
            for i,v in enumerate(values):db.add(Vital(patient_id=p.id,entered_by=p.id,vital_type=typ,value=v,unit=unit,measured_at=now()-timedelta(days=4-i),source="patient_entered",notes="Fictional seed"))
        db.add(Allergy(patient_id=p.id,entered_by=p.id,substance="Fictional example allergen",reaction="Demo record"))
        db.add(Appointment(patient_id=p.id,doctor_id=doctor.id,scheduled_at=now()+timedelta(days=2),status="confirmed",reason="Fictional follow-up"))
        db.add(Notification(user_id=p.id,type="welcome",title="Welcome to MediSense",body="Fictional academic demonstration. Record only synthetic data."))
    db.flush()
def main():
    with session_factory()() as db,db.begin():seed(db)
    print("Synthetic accounts, catalogue, and demo records seeded. See README for login.")
if __name__=="__main__":main()
