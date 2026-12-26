"""Convert public Synthea v3.4.0 files into anonymized academic training cases.
No personal demographics beyond within-simulator age needed to align the timeline.
Only history dated before the earliest possible symptom-onset date is used.
"""
import argparse,json,csv,hashlib,re
from pathlib import Path
from collections import Counter
import pandas as pd
import numpy as np
from pandas import DateOffset
from app.ml.context_features import norm,medicine_norm
CODES={
"8480-6":("systolic_bp","mm[Hg]"),"8462-4":("diastolic_bp","mm[Hg]"),"8867-4":("pulse","/min"),
"8310-5":("temperature","Cel"),"2708-6":("spo2","%"),"59408-5":("spo2","%"),"9279-1":("respiratory_rate","/min"),
"2339-0":("glucose","mg/dL"),"2345-7":("glucose","mg/dL"),"8302-2":("height","cm"),"29463-7":("weight","kg")}
def dates(s):return pd.to_datetime(s,format="mixed",errors="coerce",utc=True)
def symptoms(value):
    found=set()
    for item in str(value).split(";"):
        bits=item.split(":")
        if len(bits)>=2:
            try:
                if float(bits[1])>0:found.add(norm(bits[0]))
            except ValueError:pass
    return sorted(found-{""})
def main(folder,out):
    p=Path(folder); c=p/"csv";sym=pd.read_csv(p/"symptoms/csv/symptoms.csv")
    patients=pd.read_csv(c/"patients.csv",usecols=["Id","BIRTHDATE"]);birth=dict(zip(patients.Id,dates(patients.BIRTHDATE)))
    sym=sym[(sym.NUM_SYMPTOMS>0)&sym.PATHOLOGY.str.endswith("(disorder)",na=False)].copy()
    sym["symptoms"]=sym.SYMPTOMS.map(symptoms);sym=sym[sym.symptoms.map(bool)&(sym.AGE_BEGIN>=1)]
    sym["label"]=sym.PATHOLOGY.map(norm)
    sym["key"]=sym.symptoms.map(lambda s:";".join(s))
    sym=sym.drop_duplicates(["PATIENT","AGE_BEGIN","label","key"])
    groups=sym.groupby("label").PATIENT.nunique(); labels=set(groups[groups>=25].index)
    sym=sym[sym.label.isin(labels)]
    # History tables are grouped once. No post-cutoff events or target labels enter features.
    histories={}
    for filename,group in [("conditions","conditions"),("allergies","allergies"),("medications","medicines")]:
        d=pd.read_csv(c/(filename+".csv"),usecols=["PATIENT","START","DESCRIPTION"])
        d["START"]=dates(d.START);d=d.dropna(subset=["START","DESCRIPTION"])
        if group=="conditions":d=d[d.DESCRIPTION.str.endswith("(disorder)",na=False)]
        if group=="allergies":d=d[~d.DESCRIPTION.str.endswith("(finding)",na=False)]
        histories[group]={k:list(zip(g.START,g.DESCRIPTION)) for k,g in d.groupby("PATIENT")}
    obs=pd.read_csv(c/"observations.csv",usecols=["PATIENT","DATE","CODE","VALUE","UNITS"],dtype=str)
    obs=obs[obs.CODE.isin(CODES)].copy();obs["DATE"]=dates(obs.DATE);obs["VALUE"]=pd.to_numeric(obs.VALUE,errors="coerce")
    groups={}
    for r in obs.dropna(subset=["VALUE","DATE"]).itertuples(index=False):
        typ,unit=CODES[r.CODE];v=float(r.VALUE)
        if r.UNITS!=unit:
            if typ=="temperature" and r.UNITS=="[degF]":v=(v-32)*5/9
            else:continue
        if np.isfinite(v):groups.setdefault(r.PATIENT,[]).append((r.DATE,typ,v))
    # Retrospective simulated care setting, NOT clinical urgency / triage.
    encounter=pd.read_csv(c/"encounters.csv",usecols=["Id","ENCOUNTERCLASS"])
    cond=pd.read_csv(c/"conditions.csv",usecols=["PATIENT","ENCOUNTER","DESCRIPTION","START"])
    cond=cond.merge(encounter,left_on="ENCOUNTER",right_on="Id",how="inner")
    cond["START"]=dates(cond.START);cond["label"]=cond.DESCRIPTION.map(norm)
    mapping={"emergency":"emergency_visit","urgentcare":"doctor_visit","ambulatory":"doctor_visit","outpatient":"doctor_visit","virtual":"doctor_visit","wellness":"routine_visit"}
    cond["setting"]=cond.ENCOUNTERCLASS.map(mapping);cond=cond.dropna(subset=["START","setting"])
    care={k:list(zip(g.START,g.setting)) for k,g in cond.groupby(["PATIENT","label"])}
    rows=[]
    for r in sym.itertuples(index=False):
        if r.PATIENT not in birth or pd.isna(birth[r.PATIENT]):continue
        cutoff=birth[r.PATIENT]+DateOffset(years=int(r.AGE_BEGIN))
        settings={v for date,v in care.get((r.PATIENT,r.label),[]) if cutoff<=date<cutoff+DateOffset(years=1)}
        case={"group":hashlib.sha256(("synthea-demo:"+r.PATIENT).encode()).hexdigest()[:24],"label":r.label,"symptoms":r.symptoms,"care_setting":next(iter(settings)) if len(settings)==1 else ""}
        for group in histories:
            n=medicine_norm if group=="medicines" else norm
            # Only previously recorded items. Target labels excluded from condition history.
            case[group]=sorted({n(desc) for date,desc in histories[group].get(r.PATIENT,[]) if date<cutoff and n(desc) and not (group=="conditions" and n(desc) in labels)})
        # Last prior reading within one year. No future or same-cutoff observations.
        low=cutoff-DateOffset(years=1);latest={}
        for date,kind,val in groups.get(r.PATIENT,[]):
            if low<=date<cutoff and (kind not in latest or date>latest[kind][0]):latest[kind]=(date,val)
        case["vitals"]={k:round(v,3) for k,(_,v) in latest.items()}
        rows.append(case)
    with Path(out).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["group","label","symptoms","conditions","allergies","medicines","vitals","care_setting"]);w.writeheader()
        for case in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in case.items()})
    print("Cases",len(rows),"patients",len(set(r["group"] for r in rows)),"labels",Counter(r["label"] for r in rows))
    print("Matched simulator care settings:",Counter(r["care_setting"] for r in rows))
    print("Nonempty groups:",{g:sum(bool(r[g]) for r in rows) for g in ["symptoms","conditions","allergies","medicines","vitals"]})
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output_folder");a.add_argument("cases_csv");x=a.parse_args();main(x.output_folder,x.cases_csv)
