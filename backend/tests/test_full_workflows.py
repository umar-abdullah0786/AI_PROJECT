import pytest
from datetime import datetime,timezone,timedelta
from sqlalchemy import create_engine,event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import get_db
from app.db.base import Base
from app.db.seed import seed
from app.core.config import get_settings
from app.models import *

@pytest.fixture
def demo(tmp_path):
    e=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    @event.listens_for(e,"connect")
    def enable_fk(conn,_):conn.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(e);S=sessionmaker(bind=e,expire_on_commit=False)
    with S() as db,db.begin():seed(db)
    def override():
        with S() as db:
            try:yield db;db.commit()
            except Exception:db.rollback();raise
    app.dependency_overrides[get_db]=override
    settings=get_settings();old=settings.storage_dir;settings.storage_dir=tmp_path
    with TestClient(app) as client:yield client
    settings.storage_dir=old;app.dependency_overrides.clear();e.dispose()

def login(c,who):
    r=c.post("/api/v1/auth/login",json={"email":who+"@medisense.test","password":"DemoPass123!"})
    assert r.status_code==200,r.text
    data=r.json();return {"Authorization":"Bearer "+data["access_token"]},data

def test_end_to_end(demo):
    c=demo;patient,p=login(c,"patient");doctor,d=login(c,"doctor");admin,a=login(c,"admin");other,o=login(c,"patient2")
    pid=p["user"]["id"];did=d["user"]["id"];otherid=o["user"]["id"]
    assert c.get("/api/v1/patients/"+otherid,headers=patient).status_code==403
    assert c.get("/api/v1/patients/"+otherid,headers=doctor).status_code==403
    assert c.get("/api/v1/patients/"+pid,headers=admin).status_code==403
    assert c.get("/api/v1/patients/"+pid,headers=doctor).status_code==200
    assert c.get("/api/v1/doctors/me/patients",headers=doctor).json()[0]["id"]==pid
    assert c.patch("/api/v1/patients/me",headers=patient,json={"name":"Sara Fictional"}).status_code==200
    assert c.post("/api/v1/patients/me/conditions",headers=patient,json={"name":"Demo condition"}).status_code==201
    assert c.post("/api/v1/patients/me/allergies",headers=patient,json={"substance":"Demo substance"}).status_code==201
    assert c.post("/api/v1/patients/me/medications",headers=patient,json={"name":"Demo medicine"}).status_code==201
    now=datetime.now(timezone.utc).isoformat()
    vital={"vital_type":"pulse","value":75,"unit":"bpm","measured_at":now}
    r=c.post("/api/v1/patients/me/vitals",headers=patient,json=vital);assert r.status_code==201,r.text
    assert c.post("/api/v1/patients/me/vitals",headers=patient,json={**vital,"unit":"kg"}).status_code==422
    assert c.get("/api/v1/patients/me/vitals/trends",headers=patient).json()["trends"]
    csv=f"vital_type,value,unit,measured_at\npulse,76,bpm,{now}\n"
    assert c.post("/api/v1/patients/me/vitals/import",headers=patient,files={"file":("device.csv",csv,"text/csv")}).status_code==201
    sv=c.get("/api/v1/symptoms?q=headache",headers=patient);assert sv.status_code==200 and sv.json()
    r=c.post("/api/v1/assessments",headers=patient,json={"symptom_ids":["headache","high_fever","vomiting"],"demo_ack":True});assert r.status_code==201,r.text
    aid=r.json()["id"];assert len(r.json()["output_snapshot"]["possible_conditions"])==3
    assert c.get("/api/v1/assessments/"+aid,headers=other).status_code==403
    assert c.post("/api/v1/assessments/"+aid+"/review",headers=doctor,json={"note":"Fictional review"}).status_code==200
    em=c.post("/api/v1/assessments",headers=patient,json={"symptom_ids":["headache"],"demo_ack":True,"emergency":True})
    assert em.status_code==201 and not em.json()["output_snapshot"]["possible_conditions"]
    assert c.post("/api/v1/patients/"+pid+"/clinical-notes",headers=doctor,json={"note_type":"follow_up","body":"Demo follow-up"}).status_code==201
    date=(datetime.now(timezone.utc)+timedelta(days=4)).isoformat()
    ap=c.post("/api/v1/appointments",headers=patient,json={"doctor_id":did,"scheduled_at":date});assert ap.status_code==201,ap.text
    assert c.patch("/api/v1/appointments/"+ap.json()["id"],headers=doctor,json={"status":"confirmed"}).status_code==200
    assert c.get("/api/v1/notifications",headers=patient).json()
    assert c.get("/api/v1/help",headers=patient).json()
    doc=c.post("/api/v1/patients/me/reports",headers=patient,json={"scope":"private"})
    assert doc.status_code==201,doc.text
    docid=doc.json()["id"];assert c.get(f"/api/v1/documents/{docid}/download",headers=patient).content.startswith(b"%PDF")
    assert c.get(f"/api/v1/documents/{docid}/download",headers=doctor).status_code==403
    assert c.patch(f"/api/v1/documents/{docid}/share",headers=patient,json={"scope":"shared"}).status_code==200
    assert c.get(f"/api/v1/documents/{docid}/download",headers=doctor).status_code==200
    assert c.get(f"/api/v1/documents/{docid}/extract",headers=doctor).status_code==200
    assert c.get("/api/v1/patients/me/timeline",headers=patient).json()
    assert c.get("/api/v1/admin/overview",headers=admin).json()["assessments"]>=2
    assert c.get("/api/v1/admin/audit-logs",headers=admin).json()
    link=c.get("/api/v1/patients/me/access",headers=patient).json()[0]
    assert c.post("/api/v1/patients/me/access/"+link["id"]+"/revoke",headers=patient).status_code==200
    assert c.get("/api/v1/patients/"+pid,headers=doctor).status_code==403
    assert c.get("/api/v1/documents/"+docid+"/download",headers=doctor).status_code==403

def test_auth_rotation_and_verification(demo):
    c=demo;admin,a=login(c,"admin");doc,d=login(c,"doctor2");patient,p=login(c,"patient2")
    assert c.post("/api/v1/patients/me/access",headers=patient,json={"doctor_id":d["user"]["id"]}).status_code==422
    assert c.post("/api/v1/admin/doctors/"+d["user"]["id"]+"/verify",headers=admin,json={"status":"approved","reason":"Verified fictional demo"}).status_code==200
    assert c.post("/api/v1/patients/me/access",headers=patient,json={"doctor_id":d["user"]["id"]}).status_code==201
    refresh=c.post("/api/v1/auth/refresh",json={"refresh_token":p["refresh_token"]});assert refresh.status_code==200
    assert c.post("/api/v1/auth/refresh",json={"refresh_token":p["refresh_token"]}).status_code==401
    assert c.post("/api/v1/auth/logout",headers=patient).status_code==200
    assert c.get("/api/v1/auth/me",headers=patient).status_code==401
    assert c.patch("/api/v1/admin/users/"+d["user"]["id"],headers=admin,json={"status":"inactive"}).status_code==200
    assert c.get("/api/v1/auth/me",headers=doc).status_code==401
