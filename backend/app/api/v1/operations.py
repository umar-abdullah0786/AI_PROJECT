from datetime import timedelta
from fastapi import APIRouter,Depends,Query
from sqlalchemy import select,func
from app.core.security import *
from app.models.platform import *
from app.models.model_version import ModelVersion
from app.schemas.platform import *
from app.repositories.records import rows,records,record
from app.api.v1.patients import iso_utc
router=APIRouter(tags=["Appointments","Notifications","Administration"])

def appt_output(db,a):
    p=db.get(User,a.patient_id);d=db.get(User,a.doctor_id)
    return {**record(a),"patient_name":p.name,"doctor_name":d.name}
@router.get("/appointments")
def appointments(u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient","doctor")
    f=Appointment.patient_id==u.id if u.role=="patient" else Appointment.doctor_id==u.id
    return [appt_output(db,a) for a in rows(db,Appointment,f,order=Appointment.scheduled_at.desc())]
def check_slot(db,doctor_id,when,duration,exclude=None):
    if when<=now():fail(422,"Choose a future appointment time.")
    end=when+timedelta(minutes=duration)
    for a in rows(db,Appointment,Appointment.doctor_id==doctor_id,Appointment.status.in_(["requested","confirmed"]),Appointment.scheduled_at>=when-timedelta(minutes=120),Appointment.scheduled_at<end,limit=1000):
        if a.id!=exclude and a.scheduled_at+timedelta(minutes=a.duration)>when:fail(409,"Doctor has a conflicting appointment.")
@router.post("/appointments",status_code=201)
def appointment(item:AppointmentIn,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient","doctor")
    if not approved_doctor(db,item.doctor_id):fail(422,"Doctor must be approved.")
    if u.role=="patient":
        pid=u.id
        if item.patient_id and item.patient_id!=pid:fail(403,"Invalid patient.")
    else:
        if item.doctor_id!=u.id or not item.patient_id:fail(403,"Doctor can book only their own assigned patient.")
        pid=item.patient_id;patient_scope(db,u,pid,write=True,doctor_only=True)
    when=iso_utc(item.scheduled_at);check_slot(db,item.doctor_id,when,item.duration)
    a=Appointment(patient_id=pid,doctor_id=item.doctor_id,scheduled_at=when,duration=item.duration,reason=item.reason,location_or_mode=item.location_or_mode,status="requested" if u.role=="patient" else "confirmed")
    db.add(a);db.flush();notify(db,item.doctor_id if u.role=="patient" else pid,"Appointment scheduled","A fictional demo appointment was created.","appointment")
    audit(db,u,"appointment.create","appointment",a.id,pid);return appt_output(db,a)
@router.patch("/appointments/{aid}")
def change_appointment(aid:str,item:AppointmentPatch,u=Depends(current_user),db=Depends(get_db)):
    a=db.get(Appointment,aid)
    if not a or u.id not in (a.patient_id,a.doctor_id) or u.role not in ("patient","doctor"):fail(404,"Appointment not found.")
    if a.status in ("cancelled","completed"):fail(409,"Appointment is closed.")
    if u.role=="doctor" and not approved_doctor(db,u.id):fail(403,"Doctor not approved.")
    if u.role=="patient" and item.status not in ("requested","cancelled"):fail(403,"Only the doctor can confirm or complete visits.")
    if item.scheduled_at:
        when=iso_utc(item.scheduled_at);check_slot(db,a.doctor_id,when,a.duration,a.id);a.scheduled_at=when
    a.status=item.status
    notify(db,a.doctor_id if u.role=="patient" else a.patient_id,"Appointment updated","A demo appointment was updated.","appointment")
    audit(db,u,"appointment.update","appointment",a.id,a.patient_id,{"status":a.status});return appt_output(db,a)
@router.post("/appointments/{aid}/cancel")
def cancel(aid:str,u=Depends(current_user),db=Depends(get_db)):return change_appointment(aid,AppointmentPatch(status="cancelled"),u,db)

@router.get("/notifications")
def notifications(u=Depends(current_user),db=Depends(get_db)):
    if u.role in ("patient","doctor"):
        f=Appointment.patient_id==u.id if u.role=="patient" else Appointment.doctor_id==u.id
        for a in rows(db,Appointment,f,Appointment.status=="confirmed",Appointment.scheduled_at>=now(),Appointment.scheduled_at<=now()+timedelta(days=1)):
            body="Upcoming fictional appointment: "+a.id
            if not db.scalar(select(Notification).where(Notification.user_id==u.id,Notification.type=="reminder",Notification.body==body)):
                notify(db,u.id,"Appointment within 24 hours",body,"reminder")
        db.flush()
    return records(rows(db,Notification,Notification.user_id==u.id,order=Notification.created_at.desc()))
@router.patch("/notifications/{nid}/read")
def read_notification(nid:str,u=Depends(current_user),db=Depends(get_db)):
    n=db.get(Notification,nid)
    if not n or n.user_id!=u.id:fail(404,"Notification not found.")
    n.read_at=now();return record(n)

def admin(u):role(u,"admin")
@router.get("/admin/overview")
def admin_overview(u=Depends(current_user),db=Depends(get_db)):
    admin(u)
    return {"patients":db.scalar(select(func.count()).select_from(User).where(User.role=="patient")),
            "doctors":db.scalar(select(func.count()).select_from(User).where(User.role=="doctor")),
            "pending_doctors":db.scalar(select(func.count()).select_from(DoctorProfile).where(DoctorProfile.verification_status=="pending")),
            "assessments":db.scalar(select(func.count()).select_from(Assessment)),
            "appointments":db.scalar(select(func.count()).select_from(Appointment)),
            "audit_events":db.scalar(select(func.count()).select_from(AuditLog))}
@router.get("/admin/users")
def admin_users(q:str=Query("",max_length=120),limit:int=Query(100,ge=1,le=200),offset:int=Query(0,ge=0),u=Depends(current_user),db=Depends(get_db)):
    admin(u);filters=[User.email.contains(q,autoescape=True)] if q else []
    return [public_user(x,db) for x in rows(db,User,*filters,limit=limit,offset=offset,order=User.created_at.desc())]
@router.post("/admin/users",status_code=201)
def admin_create_user(item:Register,u=Depends(current_user),db=Depends(get_db)):
    admin(u)
    if not item.agree_demo or "@" not in item.email:fail(422,"Fictional demo account and email required.")
    if db.scalar(select(User).where(User.email==item.email.lower())):fail(409,"Email already registered.")
    a=User(name=item.name,email=item.email.lower(),password_hash=password_hash(item.password),role=item.role);db.add(a);db.flush()
    if item.role=="patient":db.add(PatientProfile(user_id=a.id,patient_code="DEMO-"+a.id[:8].upper()))
    else:db.add(DoctorProfile(user_id=a.id,specialization=item.specialization,license_number=item.license_number,workplace=item.workplace))
    db.flush();audit(db,u,"admin.user_create","user",a.id);return public_user(a,db)
@router.patch("/admin/users/{uid}")
def admin_patch(uid:str,item:UserPatch,u=Depends(current_user),db=Depends(get_db)):
    admin(u);target=db.get(User,uid)
    if not target:fail(404,"Account not found.")
    if target.role=="admin":fail(403,"Administrator accounts cannot be changed here.")
    target.status=item.status
    if item.status=="inactive":
        for s in rows(db,Session,Session.user_id==uid,limit=1000):s.revoked=True
    audit(db,u,"admin.user_status","user",uid,details={"status":item.status});return public_user(target,db)
@router.get("/admin/doctors")
def admin_doctors(u=Depends(current_user),db=Depends(get_db)):
    admin(u);return [{**record(d),"name":db.get(User,d.user_id).name,"email":db.get(User,d.user_id).email} for d in rows(db,DoctorProfile)]
@router.post("/admin/doctors/{uid}/verify")
def verify_doctor(uid:str,item:VerifyIn,u=Depends(current_user),db=Depends(get_db)):
    admin(u);d=db.get(DoctorProfile,uid)
    if not d:fail(404,"Doctor not found.")
    d.verification_status=item.status;d.verification_reason=item.reason;d.approved_at=now() if item.status=="approved" else None
    audit(db,u,"admin.doctor_verify","doctor",uid,details={"status":item.status})
    notify(db,uid,"Verification updated","Demo doctor verification status: "+item.status,"verification");return record(d)
@router.get("/admin/access")
def admin_access(u=Depends(current_user),db=Depends(get_db)):
    admin(u);return records(rows(db,DoctorPatientLink,order=DoctorPatientLink.start_at.desc()))
@router.get("/admin/audit-logs")
def admin_audit(q:str=Query("",max_length=80),limit:int=Query(100,ge=1,le=200),offset:int=Query(0,ge=0),u=Depends(current_user),db=Depends(get_db)):
    admin(u)
    return records(rows(db,AuditLog,*([AuditLog.action.contains(q,autoescape=True)] if q else []),order=AuditLog.created_at.desc(),limit=limit,offset=offset))
@router.get("/admin/models")
def admin_models(u=Depends(current_user),db=Depends(get_db)):
    admin(u);return records(rows(db,ModelVersion,order=ModelVersion.created_at.desc()),exclude=("artifact_location",))

@router.get("/help")
def help_topics(u=Depends(current_user)):
    return [{"topic":"privacy","question":"Who can see patient records?","answer":"Patients own their records. Approved doctors need active consent. Administrators see operational data, not clinical notes."},{"topic":"assessment","question":"What does an assessment mean?","answer":"It demonstrates the original research classifier on fictional data. Results are not clinically validated or diagnoses, and do not provide treatment advice."},{"topic":"vitals","question":"How are trends calculated?","answer":"The latest and previous stored measurements are compared in the same unit. No health forecast or interpretation is inferred."},{"topic":"documents","question":"How do reports and OCR work?","answer":"Generate a PDF summary, or upload a fictional PDF/image and extract text locally. Private documents are visible only to their owner, unless shared."},{"topic":"appointments","question":"How do appointments work?","answer":"Patients request appointments from approved doctors. Doctors may confirm, complete, or propose a new time."}]
