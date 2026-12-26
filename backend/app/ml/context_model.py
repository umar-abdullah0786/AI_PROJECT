"""Opt-in Synthea-trained multi-input Random Forest; educational use only."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from datetime import timedelta
import json,joblib,numpy as np
from sqlalchemy import select
from app.core.config import get_settings
from app.models import Symptom,PatientCondition,Allergy,Medication,Vital,ModelVersion,now
from app.db.session import session_factory
from app.ml.context_features import feature_dict
MODEL=Path(__file__).parent/"context_assets/context_model.joblib"
NAME="Context Random Forest (synthetic research)"
LIMIT="Educational use only. Learned from simulated patients, not clinically validated. Scores are uncalibrated; this is not a medical diagnosis or an urgency recommendation."
def enabled():return bool(getattr(get_settings(),"context_model_enabled",False))
@lru_cache(maxsize=1)
def bundle():return joblib.load(MODEL)
def version():return sha256(MODEL.read_bytes()).hexdigest()
def symptom_catalog():
    return {"ctx_"+sha256(s.encode()).hexdigest()[:20]:s for f in bundle()["known_features"] if f.startswith("symptom::") for s in [f.split("::",1)[1]]}
def install(db):
    b=bundle()
    for sid,display in symptom_catalog().items():
        s=db.get(Symptom,sid)
        if not s:db.add(Symptom(id=sid,display_name=display.capitalize(),active=True))
    digest=version()
    if not db.scalar(select(ModelVersion).where(ModelVersion.version==digest)):
        m=b["metrics"]
        db.add(ModelVersion(model_name=NAME,version=digest,artifact_location="app/ml/context_assets/context_model.joblib",validation_status="synthetic_demo_not_clinically_validated",metrics_summary=f'{m["cases"]} simulator cases; {m["patient_groups"]} disjoint patient groups; {len(b["classes"])} simulated condition labels. Test accuracy on simulator only: {m["full_context"]["accuracy"]:.1%}.',active=False))
def record_context(db,pid,vital_ids=()):
    """Read only authenticated patient's records, as-of current time."""
    cut=now()
    c=db.scalars(select(PatientCondition).where(PatientCondition.patient_id==pid,PatientCondition.created_at<=cut)).all()
    a=db.scalars(select(Allergy).where(Allergy.patient_id==pid,Allergy.created_at<=cut)).all()
    m=db.scalars(select(Medication).where(Medication.patient_id==pid,Medication.created_at<=cut)).all()
    all_v=db.scalars(select(Vital).where(Vital.patient_id==pid,Vital.measured_at<=cut,Vital.measured_at>=cut-timedelta(days=365))).all()
    corrected={v.corrected_from_id for v in all_v if v.corrected_from_id}
    picked={}
    for v in all_v:
        if v.id in corrected or (vital_ids and v.id not in vital_ids):continue
        if v.vital_type not in picked or picked[v.vital_type].measured_at<v.measured_at:picked[v.vital_type]=v
    return {"conditions":[x.name for x in c],"allergies":[x.substance for x in a],"medicines":[x.name for x in m],"vitals":{k:v.value for k,v in picked.items()}}
def predict_case(context):
    b=bundle();known=set(b["known_features"]);vec=b["vectorizer"];model=b["model"]
    raw=feature_dict(context,set(b["exclude_conditions"]));features={k:v for k,v in raw.items() if k in known}
    if not any(k.startswith("symptom::") for k in features):raise ValueError("Select at least one symptom supported by the new model.")
    coverage={}
    for group in ("symptom","condition","allergy","medicine","vital"):
        coverage[group]={"used":sum(k.startswith(group+"::") for k in features),"available":sum(k.startswith(group+"::") for k in raw)}
    p=model.predict_proba(vec.transform([features]))[0];order=np.argsort(-p);winner=order[0]
    top=[{"condition":str(b["classes"][i]).capitalize(),"raw_score":float(p[i])} for i in order[:3]]
    # Group ablation: score change is model influence, not causation.
    influenced=[]
    for group in ("symptom","condition","allergy","medicine","vital"):
        if coverage[group]["used"]==0:continue
        dropped={k:v for k,v in features.items() if not k.startswith(group+"::") and not (group=="vital" and k.startswith("vital_present::"))}
        new=float(model.predict_proba(vec.transform([dropped]))[0][winner])
        label={"symptom":"Selected symptoms","condition":"Health history","allergy":"Allergy history","medicine":"Medicine history","vital":"Health readings"}[group]
        influenced.append({"symptom":label,"score_change":float(p[winner])-new})
    summary=" Model inputs used: "+", ".join(f'{v["used"]} {g}' for g,v in coverage.items())+". Unrecognized or missing records are not treated as medical evidence."
    # The simulated visit-setting classifier missed all held-out emergency cases.
    # It is intentionally not deployed as an urgency model.
    triage="Doctor review is needed to determine urgency. The research model does not classify a patient as normal or safe to wait."
    result={"model_name":NAME,"possible_conditions":top,"triage_level":triage,"red_flags":[],"contributing_inputs":influenced,"follow_up_questions":[],"limitations":LIMIT+summary,"inconclusive":float(p[winner])<0.5,"context_coverage":coverage}
    snapshot={"recognized_model_features":features,"context_coverage":coverage,"model_version":version()}
    return result,snapshot
def infer_context(db,pid,symptom_ids,vital_ids=()):
    catalog=symptom_catalog()
    if any(s not in catalog for s in symptom_ids):raise ValueError("Use symptoms from the new model catalogue.")
    ctx=record_context(db,pid,vital_ids);ctx["symptoms"]=[catalog[s] for s in symptom_ids]
    return predict_case(ctx)
def main():
    with session_factory()() as db,db.begin():install(db)
    print("Registered the context model and its supported symptoms. Existing records and old model were preserved.")
if __name__=="__main__":main()
