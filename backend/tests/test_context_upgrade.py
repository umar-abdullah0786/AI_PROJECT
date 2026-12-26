from io import BytesIO
from reportlab.pdfgen import canvas
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine,event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.core.security import get_db
from app.db.base import Base
from app.db.seed import seed
from app.core.config import get_settings
from app.ml import context_model
from app.models import *

def test_context_model_and_reviewed_report(tmp_path):
    e=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    @event.listens_for(e,"connect")
    def fk(c,_):c.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(e);S=sessionmaker(bind=e,expire_on_commit=False)
    with S() as db,db.begin():seed(db);context_model.install(db)
    def override():
        with S() as db:
            try:yield db;db.commit()
            except Exception:db.rollback();raise
    app.dependency_overrides[get_db]=override
    config=get_settings();old=config.storage_dir;config.storage_dir=tmp_path;config.context_model_enabled=True
    try:
        with TestClient(app) as c:
            auth=c.post("/api/v1/auth/login",json={"email":"patient@medisense.test","password":"DemoPass123!"})
            assert auth.status_code==200
            h={"Authorization":"Bearer "+auth.json()["access_token"]}
            # A structured synthetic report contains known features from the trained model.
            b=context_model.bundle()
            keys=b["known_features"]
            history=next(k.split("::",1)[1] for k in keys if k.startswith("condition::"))
            allergy=next(k.split("::",1)[1] for k in keys if k.startswith("allergy::"))
            medicine=next(k.split("::",1)[1] for k in keys if k.startswith("medicine::"))
            f=BytesIO();p=canvas.Canvas(f)
            for i,line in enumerate([f"Condition: {history}",f"Allergy: {allergy}",f"Medicine: {medicine}","Vital: pulse,75,bpm,2026-12-25T10:00:00Z"]):p.drawString(30,700-25*i,line)
            p.save()
            upload=c.post("/api/v1/patients/me/documents",headers=h,files={"file":("sample.pdf",f.getvalue(),"application/pdf")},data={"scope":"private"})
            assert upload.status_code==201,upload.text
            did=upload.json()["id"];prev=c.get("/api/v1/context/report-preview/"+did,headers=h)
            assert prev.status_code==200,prev.text
            saved=prev.json()["preview"];assert all(saved[k] for k in ("conditions","allergies","medicines","vitals"))
            assert c.post("/api/v1/context/report-confirm",headers=h,json={**saved,"confirmed":False}).status_code==422
            ok=c.post("/api/v1/context/report-confirm",headers=h,json={**saved,"confirmed":True})
            assert ok.status_code==201,ok.text
            assert c.post("/api/v1/context/report-confirm",headers=h,json={**saved,"confirmed":True}).status_code==409
            catalogue=c.get("/api/v1/symptoms",headers=h).json();assert len(catalogue)==39 and all(s["id"].startswith("ctx_") for s in catalogue)
            ids=[x["id"] for x in catalogue[:3]]
            a=c.post("/api/v1/assessments",headers=h,json={"symptom_ids":ids,"demo_ack":True});assert a.status_code==201,a.text
            assess=a.json();out=assess["output_snapshot"];assert len(out["possible_conditions"])==3
            for group in ("symptom","condition","allergy","medicine","vital"):assert out["context_coverage"][group]["used"]>0
            assert "model_context" in assess["input_snapshot"]
            assert "Doctor review" in out["triage_level"] and not out.get("simulated_visit_type")
            e=c.post("/api/v1/assessments",headers=h,json={"symptom_ids":ids,"demo_ack":True,"emergency":True})
            assert e.status_code==201 and not e.json()["output_snapshot"]["possible_conditions"]
            assert "care_model" not in b
    finally:
        config.context_model_enabled=False;config.storage_dir=old;app.dependency_overrides.clear()
