from datetime import timezone
from fastapi import APIRouter,Depends,Query,UploadFile,File
from sqlalchemy import select
from app.core.security import *
from app.models.platform import *
from app.schemas.platform import *
from app.repositories.records import rows,record,records
from app.analytics.trends import describe
import csv,io

router=APIRouter(tags=["Patient records","Doctor consent"])
def pid_of(u,pid):return u.id if pid=="me" and u.role=="patient" else pid
def scoped(db,u,pid,**kwargs):
    pid=pid_of(u,pid);p=patient_scope(db,u,pid,**kwargs);return pid,p
def prof(db,p):
    u=db.get(User,p.user_id);return {**record(p),"name":u.name,"email":u.email}
def iso_utc(dt):
    if dt is None:return None
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt

@router.get("/patients/{pid}")
def get_profile(pid:str,u=Depends(current_user),db=Depends(get_db)):
    _,p=scoped(db,u,pid);return prof(db,p)
@router.patch("/patients/me")
def update_profile(item:Profile,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient");p=patient_scope(db,u,u.id,write=True);u.name=item.name
    for k,v in item.model_dump(exclude={"name"}).items():setattr(p,k,v)
    p.updated_at=now();audit(db,u,"profile.update","patient",u.id,u.id);return prof(db,p)

@router.get("/doctors")
def doctors(u=Depends(current_user),db=Depends(get_db)):
    out=[]
    for p in rows(db,DoctorProfile,DoctorProfile.verification_status=="approved"):
        d=db.get(User,p.user_id)
        if d and d.status=="active":out.append({"id":d.id,"name":d.name,"specialization":p.specialization,"workplace":p.workplace})
    return out
@router.get("/doctors/me/profile")
def doctor_profile(u=Depends(current_user),db=Depends(get_db)):
    role(u,"doctor");return {**record(db.get(DoctorProfile,u.id)),"name":u.name}
@router.get("/doctors/me/patients")
def assigned(u=Depends(current_user),db=Depends(get_db)):
    role(u,"doctor")
    if not approved_doctor(db,u.id):return []
    result=[]
    for link in rows(db,DoctorPatientLink,DoctorPatientLink.doctor_id==u.id,DoctorPatientLink.status=="active"):
        c=db.get(Consent,link.consent_id);p=db.get(PatientProfile,link.patient_id);a=db.get(User,link.patient_id)
        if c and c.status=="active" and not c.revoked_at and p and a and a.status=="active":result.append({"id":a.id,"name":a.name,"patient_code":p.patient_code,"granted_at":link.start_at})
    return result
@router.get("/patients/me/access")
def access_list(u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient");out=[]
    for link in rows(db,DoctorPatientLink,DoctorPatientLink.patient_id==u.id):
        doctor=db.get(User,link.doctor_id)
        out.append({**record(link),"doctor_name":doctor.name})
    return out
@router.post("/patients/me/access",status_code=201)
def grant(item:DoctorAccess,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient")
    if not approved_doctor(db,item.doctor_id):fail(422,"Choose an approved doctor.")
    link=db.scalar(select(DoctorPatientLink).where(DoctorPatientLink.patient_id==u.id,DoctorPatientLink.doctor_id==item.doctor_id).with_for_update())
    if link and link.status=="active":fail(409,"Access is already active.")
    c=Consent(patient_id=u.id,grantee_id=item.doctor_id);db.add(c);db.flush()
    if link:link.consent_id=c.id;link.status="active";link.start_at=now();link.end_at=None
    else:link=DoctorPatientLink(patient_id=u.id,doctor_id=item.doctor_id,consent_id=c.id);db.add(link)
    db.flush();audit(db,u,"consent.granted","consent",c.id,u.id)
    notify(db,item.doctor_id,"New record permission","A patient gave you permission to view health records.","consent")
    return record(link)
@router.post("/patients/me/access/{link_id}/revoke")
def revoke(link_id:str,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient");link=db.get(DoctorPatientLink,link_id)
    if not link or link.patient_id!=u.id:fail(404,"Access link not found.")
    link.status="revoked";link.end_at=now();c=db.get(Consent,link.consent_id);c.status="revoked";c.revoked_at=now()
    audit(db,u,"consent.revoked","consent",c.id,u.id);return {"ok":True}

@router.get("/patients/{pid}/conditions")
def conditions(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);return records(rows(db,PatientCondition,PatientCondition.patient_id==pid,order=PatientCondition.created_at.desc()))
@router.post("/patients/{pid}/conditions",status_code=201)
def condition(pid:str,item:ConditionIn,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True)
    r=PatientCondition(patient_id=pid,entered_by=u.id,source_type="clinician_entered" if u.role=="doctor" else "patient_reported",**item.model_dump())
    db.add(r);db.flush();audit(db,u,"condition.add","condition",r.id,pid);return record(r)
@router.get("/patients/{pid}/allergies")
def allergies(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);return records(rows(db,Allergy,Allergy.patient_id==pid,order=Allergy.created_at.desc()))
@router.post("/patients/{pid}/allergies",status_code=201)
def allergy(pid:str,item:AllergyIn,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True);r=Allergy(patient_id=pid,entered_by=u.id,**item.model_dump());db.add(r);db.flush();audit(db,u,"allergy.add","allergy",r.id,pid);return record(r)
@router.get("/patients/{pid}/medications")
def medications(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);return records(rows(db,Medication,Medication.patient_id==pid,order=Medication.created_at.desc()))
@router.post("/patients/{pid}/medications",status_code=201)
def medication(pid:str,item:MedicationIn,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True)
    r=Medication(patient_id=pid,entered_by=u.id,source_type="clinician_entered" if u.role=="doctor" else "patient_reported",**item.model_dump())
    db.add(r);db.flush();audit(db,u,"medication.add","medication",r.id,pid);return record(r)

@router.get("/patients/{pid}/vitals")
def vitals(pid:str,limit:int=Query(200,ge=1,le=200),offset:int=Query(0,ge=0),u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);return records(rows(db,Vital,Vital.patient_id==pid,limit=limit,offset=offset,order=Vital.measured_at.desc()))
def add_vital(db,u,pid,item):
    if item.source=="clinician_entered" and u.role!="doctor":fail(403,"Only doctors can add doctor-entered readings.")
    if u.role=="doctor" and item.source=="patient_entered":item.source="clinician_entered"
    if item.corrected_from_id:
        old=db.get(Vital,item.corrected_from_id)
        if not old or old.patient_id!=pid or old.vital_type!=item.vital_type:fail(422,"Choose the reading you want to fix.")
        if db.scalar(select(Vital).where(Vital.corrected_from_id==old.id)):fail(409,"This reading has already been fixed.")
    data=item.model_dump();data["measured_at"]=iso_utc(item.measured_at)
    r=Vital(patient_id=pid,entered_by=u.id,**data);db.add(r);db.flush();audit(db,u,"vital.add","vital",r.id,pid);return r
@router.post("/patients/{pid}/vitals",status_code=201)
def create_vital(pid:str,item:VitalIn,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True);return record(add_vital(db,u,pid,item))
@router.post("/patients/{pid}/vitals/import",status_code=201)
async def import_vitals(pid:str,file:UploadFile=File(...),u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True)
    if not (file.filename or "").lower().endswith(".csv"):fail(422,"Choose a file with the .csv ending.")
    raw=await file.read(200001)
    if len(raw)>200000:fail(413,"Choose a CSV file smaller than 200 KB.")
    try:
        data=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        if not data or len(data)>200:raise ValueError("Use between 1 and 200 rows.")
        items=[VitalIn.model_validate({**{k:r[k] for k in ("vital_type","value","unit","measured_at")},"source":"device_import"}) for r in data]
    except (ValueError,KeyError,UnicodeError):fail(422,"The CSV must have these columns: vital_type, value, unit and measured_at.")
    for item in items:add_vital(db,u,pid,item)
    return {"imported":len(items)}
@router.get("/patients/{pid}/vitals/trends")
def trends(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid)
    return describe(rows(db,Vital,Vital.patient_id==pid,limit=1000,order=Vital.measured_at.desc()),rows(db,Assessment,Assessment.patient_id==pid,limit=500,order=Assessment.created_at.desc()))
@router.get("/patients/{pid}/clinical-notes")
def notes(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);return records(rows(db,ClinicalNote,ClinicalNote.patient_id==pid,order=ClinicalNote.created_at.desc()))
@router.post("/patients/{pid}/clinical-notes",status_code=201)
def create_note(pid:str,item:NoteIn,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True,doctor_only=True)
    if item.amended_from_id:
        prev=db.get(ClinicalNote,item.amended_from_id)
        if not prev or prev.patient_id!=pid or prev.doctor_id!=u.id:fail(422,"Invalid amendment target.")
    r=ClinicalNote(patient_id=pid,doctor_id=u.id,**item.model_dump());db.add(r);db.flush();audit(db,u,"note.add","note",r.id,pid)
    notify(db,pid,"New doctor note","A doctor added a note.","clinical_note");return record(r)
@router.get("/patients/{pid}/timeline")
def timeline(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid);out=[]
    configs=[(Vital,"vital",lambda x:f"{x.vital_type}: {x.value} {x.unit}"),(Assessment,"assessment",lambda x:x.status),(ClinicalNote,"clinical note",lambda x:x.note_type),(Appointment,"appointment",lambda x:x.status),(PatientCondition,"condition",lambda x:x.name),(Allergy,"allergy",lambda x:x.substance),(Medication,"medication",lambda x:x.name),(MedicalDocument,"document",lambda x:x.file_name)]
    for cls,kind,label in configs:
        for x in rows(db,cls,cls.patient_id==pid,limit=100,order=cls.created_at.desc()):
            if cls is MedicalDocument and u.role=="doctor" and x.access_scope!="shared":continue
            out.append({"id":x.id,"type":kind,"label":label(x),"created_at":x.created_at})
    return sorted(out,key=lambda x:x["created_at"],reverse=True)[:200]
