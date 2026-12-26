from fastapi import APIRouter,Depends,Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from app.core.security import *
from app.models.platform import *
from app.schemas.platform import AssessmentIn,ReviewIn
from app.repositories.records import rows,records,record
from app.ml.adapter import infer,model_version,RULES_VERSION
from app.ml import context_model
from app.api.v1.patients import iso_utc,pid_of

router=APIRouter(tags=["Experimental assessments"])
@router.get("/symptoms")
def symptom_list(q:str=Query("",max_length=80),u=Depends(current_user),db=Depends(get_db)):
    filters=[Symptom.active==True]
    if context_model.enabled():
        filters.append(Symptom.id.in_(list(context_model.symptom_catalog())))
    else:
        filters.append(~Symptom.id.startswith("ctx_"))
    if q:filters.append(Symptom.display_name.contains(q,autoescape=True))
    return records(rows(db,Symptom,*filters,limit=200,order=Symptom.display_name))
@router.get("/symptoms/search")
def symptom_search(q:str=Query("",max_length=80),u=Depends(current_user),db=Depends(get_db)):return symptom_list(q,u,db)
@router.post("/assessments",status_code=201)
def create(item:AssessmentIn,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient");patient_scope(db,u,u.id,write=True)
    if not item.demo_ack or not get_settings().demo_mode:fail(400,"Confirm that you understand this is a learning tool.")
    selected=list(dict.fromkeys(item.symptom_ids))
    if len(selected)!=len(item.symptom_ids):fail(422,"Each symptom can be selected only once.")
    for symptom in selected:
        s=db.get(Symptom,symptom)
        if not s or not s.active:fail(422,"Choose a symptom from the list.")
    for vid in item.vital_record_ids:
        v=db.get(Vital,vid)
        if not v or v.patient_id!=u.id:fail(422,"Choose a saved health reading from this account.")
    context_snapshot=None
    if item.emergency:
        result=infer(selected,True);version="not_run"
    elif context_model.enabled():
        try:
            result,context_snapshot=context_model.infer_context(db,u.id,selected,item.vital_record_ids)
            version=context_model.version()
        except ValueError as exc:fail(422,str(exc))
        except Exception:fail(503,"Context research model unavailable.")
    else:
        try: result=infer(selected);version=model_version()
        except Exception:fail(503,"The symptom check is not available right now. Try again later.")
    snap=jsonable_encoder(item)
    if context_snapshot is not None:snap["model_context"]=context_snapshot
    a=Assessment(patient_id=u.id,created_by=u.id,severity=item.severity,onset=iso_utc(item.onset),duration_text=item.duration_text,frequency=item.frequency,narrative=item.additional_notes,input_snapshot=snap,output_snapshot=result,model_version=version,rules_version=RULES_VERSION)
    db.add(a);db.flush()
    for s in selected:db.add(AssessmentSymptom(assessment_id=a.id,symptom_id=s,severity=item.severity))
    for i,d in enumerate(result["possible_conditions"],1):db.add(PredictionCandidate(assessment_id=a.id,condition_code=d["condition"],raw_score=d["raw_score"],rank=i))
    audit(db,u,"assessment.create","assessment",a.id,u.id)
    return record(a)
@router.get("/assessments")
def list_assessments(patient_id:str="me",u=Depends(current_user),db=Depends(get_db)):
    pid=pid_of(u,patient_id);patient_scope(db,u,pid)
    return records(rows(db,Assessment,Assessment.patient_id==pid,order=Assessment.created_at.desc()))
@router.get("/assessments/{aid}")
def get_assessment(aid:str,u=Depends(current_user),db=Depends(get_db)):
    a=db.get(Assessment,aid)
    if not a:fail(404,"Assessment not found.")
    patient_scope(db,u,a.patient_id);return record(a)
@router.post("/assessments/{aid}/review")
def review(aid:str,item:ReviewIn,u=Depends(current_user),db=Depends(get_db)):
    a=db.get(Assessment,aid)
    if not a:fail(404,"Assessment not found.")
    patient_scope(db,u,a.patient_id,write=True,doctor_only=True)
    a.status="reviewed";a.reviewed_by=u.id;a.reviewed_at=now()
    n=ClinicalNote(patient_id=a.patient_id,doctor_id=u.id,note_type="general",body="Symptom check "+aid+": "+item.note)
    db.add(n);audit(db,u,"assessment.review","assessment",aid,a.patient_id);notify(db,a.patient_id,"Symptom check reviewed","A doctor reviewed your symptom check.","assessment")
    return record(a)
