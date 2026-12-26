from pathlib import Path
from uuid import uuid4
from hashlib import sha256
from io import BytesIO
from textwrap import wrap
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from app.core.config import get_settings
from app.models.platform import MedicalDocument
from app.core.security import fail

def root():
    p=get_settings().storage_dir;p.mkdir(parents=True,exist_ok=True);return p
def safe_name(name):
    return Path(name.replace("\\","/")).name[:180] or "document"
def store(db,pid,uid,name,mime,data,scope="private",kind="document"):
    key=uuid4().hex; path=root()/key;path.write_bytes(data)
    r=MedicalDocument(patient_id=pid,uploaded_by=uid,file_name=safe_name(name),storage_key=key,mime_type=mime,size_bytes=len(data),checksum=sha256(data).hexdigest(),access_scope=scope,kind=kind);db.add(r);db.flush();return r
def path_for(r):
    p=root()/r.storage_key
    if not p.is_file():fail(404,"Document content unavailable.")
    if sha256(p.read_bytes()).hexdigest()!=r.checksum:fail(409,"Document integrity check failed.")
    return p
def pdf_report(name,code,sections):
    memory=BytesIO();c=canvas.Canvas(memory,pagesize=A4);width,height=A4
    y=height-60
    def header():
        nonlocal y
        c.setFillColorRGB(.06,.18,.27);c.rect(0,height-95,width,95,fill=1,stroke=0)
        c.setFillColorRGB(1,1,1);c.setFont("Helvetica-Bold",20);c.drawString(40,height-42,"MediSense AI | Patient Summary")
        c.setFont("Helvetica",10);c.drawString(40,height-63,"FICTIONAL ACADEMIC DEMO • NOT FOR CLINICAL USE")
        y=height-120;c.setFillColorRGB(0,0,0)
    def line(text,bold=False):
        nonlocal y
        for part in wrap(str(text),width=85) or [""]:
            if y<55:c.showPage();header()
            c.setFont("Helvetica-Bold" if bold else "Helvetica",10);c.drawString(40,y,part);y-=15
    header();line(name+" | "+code,True)
    from datetime import datetime,timezone
    line("Generated UTC: "+datetime.now(timezone.utc).isoformat(timespec="minutes"))
    for title,entries in sections:
        y-=8;line(title,True)
        for x in entries or ["No entries recorded."]:line(x)
    line("Experimental research only. No diagnosis, forecast or treatment recommendation.")
    c.save();return memory.getvalue()
