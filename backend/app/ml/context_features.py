"""Shared, versioned text normalization and feature construction for the academic model."""
import re
from math import isfinite

VITALS={"systolic_bp":"mmHg","diastolic_bp":"mmHg","pulse":"bpm","temperature":"°C","spo2":"%","respiratory_rate":"breaths/min","glucose":"mg/dL","height":"cm","weight":"kg"}
def norm(value):
    text=str(value or "").lower().replace("_"," ")
    text=re.sub(r"\s*\((disorder|finding|situation|organism|substance|product|qualifier value|morphologic abnormality)\)\s*$","",text)
    return re.sub(r"[^\w]+"," ",text,flags=re.UNICODE).strip()
def medicine_norm(value):
    # Keep the recorded ingredient wording, not the dose or route.
    text=str(value or "")
    text=re.split(r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|unit|unt|%)\b",text,1,flags=re.I)[0]
    return norm(text)
def feature_dict(case,exclude_conditions=frozenset()):
    f={}
    for group,key,normalizer in [("symptom","symptoms",norm),("condition","conditions",norm),("allergy","allergies",norm),("medicine","medicines",medicine_norm)]:
        for raw in case.get(key,[]):
            n=normalizer(raw)
            if n and not (group=="condition" and n in exclude_conditions):f[group+"::"+n]=1.0
    for kind,v in case.get("vitals",{}).items():
        if kind in VITALS:
            try:
                value=float(v)
                if isfinite(value):
                    f["vital::"+kind]=value
                    f["vital_present::"+kind]=1.0
            except (ValueError,TypeError):pass
    return f
