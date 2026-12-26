"""Structured health-report import. Review is mandatory; no free-text clinical inference."""
from datetime import datetime,timezone
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field
from pypdf import PdfReader
from app.core.security import current_user,get_db,role,patient_scope,fail,audit
from app.models import MedicalDocument,PatientCondition,Allergy,Medication,AuditLog
from app.api.v1.patients import add_vital
from app.schemas.platform import ConditionIn,AllergyIn,MedicationIn,VitalIn
from app.services.files import path_for
from sqlalchemy import select
router=APIRouter(prefix="/context",tags=["Reviewed report import"])

class Preview(BaseModel):
    document_id:str
    conditions:list[ConditionIn]=Field(default_factory=list,max_length=50)
    allergies:list[AllergyIn]=Field(default_factory=list,max_length=50)
    medicines:list[MedicationIn]=Field(default_factory=list,max_length=50)
    vitals:list[VitalIn]=Field(default_factory=list,max_length=100)
class Confirm(Preview):
    confirmed:bool

def own_pdf(db,u,did):
    role(u,"patient");d=db.get(MedicalDocument,did)
    if not d or d.patient_id!=u.id:fail(404,"Report not found.")
    patient_scope(db,u,u.id)
    return d

@router.get("/report-preview/{did}")
def preview(did:str,u=Depends(current_user),db=Depends(get_db)):
    d=own_pdf(db,u,did)
    if d.mime_type!="application/pdf":fail(422,"Use PDF text extraction, or enter the records manually.")
    try:
        reader=PdfReader(str(path_for(d)))
        if reader.is_encrypted:fail(422,"Encrypted reports are not supported.")
        txt="\n".join(p.extract_text() or "" for p in list(reader.pages)[:15])[:15000]
    except Exception:fail(422,"Unable to read text. Use the existing OCR feature or enter records manually.")
    out={"document_id":did,"conditions":[],"allergies":[],"medicines":[],"vitals":[]}
    errors=[]
    # Only explicit lines in the supported template. No guessed medical content.
    for line in txt.splitlines():
        k,sep,val=line.strip().partition(":")
        if not sep or not val.strip():continue
        try:
            if k.lower()=="condition":out["conditions"].append(ConditionIn(name=val.strip()).model_dump(mode="json"))
            elif k.lower()=="allergy":out["allergies"].append(AllergyIn(substance=val.strip()).model_dump(mode="json"))
            elif k.lower() in ("medicine","medication"):out["medicines"].append(MedicationIn(name=val.strip()).model_dump(mode="json"))
            elif k.lower()=="vital":
                kind,value,unit,date=[x.strip() for x in val.split(",",3)]
                v=VitalIn(vital_type=kind,value=value,unit=unit,measured_at=date,source="patient_entered")
                out["vitals"].append(v.model_dump(mode="json"))
        except Exception:errors.append("One line did not match the template and was skipped.")
    audit(db,u,"report.preview","document",did,u.id)
    return {"preview":Preview.model_validate(out).model_dump(mode="json"),"extracted_text":txt,"warnings":errors+["Check and edit every entry before saving. Unknown or scanned report formats require manual review."]}

@router.post("/report-confirm",status_code=201)
def confirm(item:Confirm,u=Depends(current_user),db=Depends(get_db)):
    d=own_pdf(db,u,item.document_id)
    if not item.confirmed:fail(422,"Please confirm the reviewed entries before saving.")
    if db.scalar(select(AuditLog).where(AuditLog.patient_id==u.id,AuditLog.entity_id==d.id,AuditLog.action=="report.confirm")):fail(409,"This report has already been imported.")
    for x in item.conditions:db.add(PatientCondition(patient_id=u.id,entered_by=u.id,source_type="patient_reported",**x.model_dump()))
    for x in item.allergies:db.add(Allergy(patient_id=u.id,entered_by=u.id,**x.model_dump()))
    for x in item.medicines:db.add(Medication(patient_id=u.id,entered_by=u.id,source_type="patient_reported",**x.model_dump()))
    for x in item.vitals:
        x.source="patient_entered";add_vital(db,u,u.id,x)
    audit(db,u,"report.confirm","document",d.id,u.id)
    return {"saved":{"conditions":len(item.conditions),"allergies":len(item.allergies),"medicines":len(item.medicines),"vitals":len(item.vitals)}}
