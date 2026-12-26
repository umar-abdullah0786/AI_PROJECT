"""Train/evaluate Random Forest with grouped patient split; preserve a symptoms-only comparator."""
import csv,json,argparse,hashlib
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import sklearn
from sklearn.feature_extraction import DictVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, f1_score, classification_report, top_k_accuracy_score
import joblib
from app.ml.context_features import feature_dict

def read_cases(path):
    with open(path,encoding="utf-8") as f:
        return [{**r,**{k:json.loads(r[k]) for k in ("symptoms","conditions","allergies","medicines","vitals")}} for r in csv.DictReader(f)]
def train(path,out):
    cases=read_cases(path);y=np.array([r["label"] for r in cases]);groups=np.array([r["group"] for r in cases])
    labels=set(y);raw=[feature_dict(r,labels) for r in cases]
    train_idx,test_idx=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=83).split(raw,y,groups))
    train_groups=set(groups[train_idx]);test_groups=set(groups[test_idx]);assert not train_groups&test_groups
    if set(y[train_idx])!=labels or set(y[test_idx])!=labels:raise RuntimeError("Each label requires patients in both splits.")
    freq=Counter(k for i in train_idx for k in raw[i]);keys={k for k,n in freq.items() if n>=5}
    def fit(selected):
        clean=[{k:v for k,v in d.items() if k in selected} for d in raw]
        vec=DictVectorizer(sparse=True);xt=vec.fit_transform([clean[i] for i in train_idx]);xv=vec.transform([clean[i] for i in test_idx])
        m=RandomForestClassifier(n_estimators=220,max_depth=20,min_samples_leaf=3,class_weight="balanced_subsample",random_state=83,n_jobs=4)
        m.fit(xt,y[train_idx]);pred=m.predict(xv);p=m.predict_proba(xv)
        metrics={"accuracy":float(accuracy_score(y[test_idx],pred)),"macro_f1":float(f1_score(y[test_idx],pred,average="macro")),"top3_accuracy":float(top_k_accuracy_score(y[test_idx],p,k=3,labels=m.classes_))}
        return vec,m,metrics,pred
    vec,model,full,pred=fit(keys);_,_,baseline,_=fit({k for k in keys if k.startswith("symptom::")})
    importance=defaultdict(float)
    for name,v in zip(vec.get_feature_names_out(),model.feature_importances_):importance[name.split("::")[0]]+=float(v)
    metrics={"dataset":"Synthea v3.4.0 synthetic illness episodes, source simulation not clinical validation","cases":len(cases),"patient_groups":len(set(groups)),"train_cases":len(train_idx),"test_cases":len(test_idx),"train_groups":len(train_groups),"test_groups":len(test_groups),"overlap_patient_groups":len(train_groups&test_groups),"class_counts":dict(Counter(y.tolist())),"test_classification_report":classification_report(y[test_idx],pred,output_dict=True,zero_division=0),"full_context":full,"symptom_only":baseline,"group_feature_importance":dict(importance),"features_per_group":dict(Counter(k.split("::")[0] for k in vec.get_feature_names_out())),"context_nonempty_cases":{g:sum(bool(r[g]) for r in cases) for g in ["conditions","allergies","medicines","vitals"]},"sklearn_version":sklearn.__version__,"data_sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest()}
    # Visit-setting model is evaluated separately; this is NOT a labelled urgency dataset.
    care=np.array([r.get("care_setting","") for r in cases])
    ca=[i for i in train_idx if care[i]];cb=[i for i in test_idx if care[i]]
    care_classes={"emergency_visit","doctor_visit","routine_visit"};care_model=None
    metrics["care_setting"]={"meaning":"Retrospective simulator encounter setting, not urgency or normal health.","train_counts":dict(Counter(care[ca])),"test_counts":dict(Counter(care[cb]))}
    if set(care[ca])==care_classes and set(care[cb])==care_classes:
        care_model=RandomForestClassifier(n_estimators=220,max_depth=14,min_samples_leaf=2,class_weight="balanced_subsample",random_state=83,n_jobs=4)
        care_model.fit(vec.transform([raw[i] for i in ca]),care[ca])
        cp=care_model.predict(vec.transform([raw[i] for i in cb]))
        metrics["care_setting"]["classification_report"]=classification_report(care[cb],cp,output_dict=True,zero_division=0)
        metrics["care_setting"]["macro_f1"]=float(f1_score(care[cb],cp,average="macro"))
        metrics["care_setting"]["accuracy"]=float(accuracy_score(care[cb],cp))
    bundle={"model":model,"vectorizer":vec,"classes":list(model.classes_),"exclude_conditions":sorted(labels),"known_features":list(vec.get_feature_names_out()),"metrics":metrics}
    joblib.dump(bundle,out,compress=3);Path(out).with_name("context_metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in metrics.items() if k!="test_classification_report"},indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("cases_csv");parser.add_argument("output_model");a=parser.parse_args();train(a.cases_csv,a.output_model)
