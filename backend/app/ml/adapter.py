"""Original research model wrapper. Never clinically validated; synthetic demo only."""
from pathlib import Path
import hashlib,sys
from functools import lru_cache
from app.core.config import get_settings
BASE=Path(__file__).resolve().parents[3]/"legacy"
MODEL=BASE/"models/final_model.joblib"
RULES_VERSION="demo-self-reported-emergency-v1"
LIMITATION="Academic research demonstration, not medical advice or diagnosis. Raw model scores are uncalibrated; the synthetic dataset is not clinically validated. Do not use for real care."
@lru_cache
def library():
    sys.path.insert(0,str(BASE))
    from src.predict import load_bundle, predict
    return load_bundle(),predict
def model_version():
    return hashlib.sha256(MODEL.read_bytes()).hexdigest()
def catalogue():
    b,_=library();return list(b["symptoms"])
def infer(symptoms,emergency=False):
    if emergency:
        return {"model_name":"Not run","possible_conditions":[],"red_flags":["Self-reported emergency"],"triage_level":"Emergency self-reported; seek local emergency assistance now. Do not wait for this app.","contributing_inputs":[],"follow_up_questions":[],"limitations":LIMITATION,"inconclusive":True}
    if not get_settings().demo_mode:
        raise RuntimeError("Research model is disabled.")
    b,predict=library()
    r=predict(symptoms,bundle=b)
    return {"model_name":"Logistic Regression","possible_conditions":[{"condition":d["disease"],"raw_score":d["prob"]} for d in r["top"]],
      "triage_level":"No clinical urgency recommendation; original research tier: "+r["urgency_name"],"red_flags":[],
      "contributing_inputs":[{"symptom":s,"score_change":v} for s,v in r["why"]],"follow_up_questions":r["follow_up"],"limitations":LIMITATION,"inconclusive":r["inconclusive"]}
