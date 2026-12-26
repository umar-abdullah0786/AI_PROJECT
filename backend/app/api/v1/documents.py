from fastapi import APIRouter,Depends,UploadFile,File,Form
from fastapi.responses import FileResponse
from pypdf import PdfReader
from io import BytesIO
from app.core.security import *
from app.models.platform import *
from app.schemas.platform import ReportIn,ShareIn
from app.repositories.records import rows,records,record
from app.api.v1.patients import scoped
from app.services.files import store,path_for,pdf_report
router=APIRouter(tags=["Documents and reports"])
def doc_view(d):return record(d,exclude=("storage_key",))
def authorized_doc(db,u,did):
    d=db.get(MedicalDocument,did)
    if not d:fail(404,"Document not found.")
    patient_scope(db,u,d.patient_id)
    if u.role=="doctor" and d.access_scope!="shared":fail(403,"Document not shared with doctor.")
    return d
@router.get("/patients/{pid}/documents")
def list_documents(pid:str,u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid)
    filters=[MedicalDocument.patient_id==pid]
    if u.role=="doctor":filters.append(MedicalDocument.access_scope=="shared")
    return [doc_view(d) for d in rows(db,MedicalDocument,*filters,order=MedicalDocument.created_at.desc())]
@router.post("/patients/{pid}/documents",status_code=201)
async def upload(pid:str,file:UploadFile=File(...),scope:str=Form("private"),u=Depends(current_user),db=Depends(get_db)):
    pid,_=scoped(db,u,pid,write=True)
    role(u,"patient")
    if scope not in ("private","shared"):fail(422,"Choose who can view this file.")
    data=await file.read(5*1024*1024+1)
    if len(data)>5*1024*1024:fail(413,"Choose a file smaller than 5 MB.")
    signature={"application/pdf":b"%PDF-","image/png":b"\x89PNG\r\n\x1a\n","image/jpeg":b"\xff\xd8\xff"}
    mime=file.content_type or "";extension={"application/pdf":(".pdf",),"image/png":(".png",),"image/jpeg":(".jpeg",".jpg")}
    if mime not in signature or not data.startswith(signature[mime]) or not (file.filename or "").lower().endswith(extension[mime]):fail(422,"Choose a PDF, PNG or JPEG file.")
    d=store(db,pid,u.id,file.filename or "file",mime,data,scope)
    audit(db,u,"document.upload","document",d.id,pid);return doc_view(d)
@router.patch("/documents/{did}/share")
def share(did:str,item:ShareIn,u=Depends(current_user),db=Depends(get_db)):
    role(u,"patient");d=authorized_doc(db,u,did);d.access_scope=item.scope;audit(db,u,"document.share","document",d.id,d.patient_id);return doc_view(d)
@router.get("/documents/{did}/download")
def download(did:str,u=Depends(current_user),db=Depends(get_db)):
    d=authorized_doc(db,u,did);p=path_for(d);audit(db,u,"document.download","document",d.id,d.patient_id)
    return FileResponse(p,media_type=d.mime_type,filename=d.file_name,headers={"X-Content-Type-Options":"nosniff"})
@router.get("/documents/{did}/extract")
def extract(did:str,u=Depends(current_user),db=Depends(get_db)):
    d=authorized_doc(db,u,did)
    if d.mime_type!="application/pdf":fail(422,"This action reads text from PDFs. Use Read text from image for a picture.")
    try:
        r=PdfReader(str(path_for(d)))
        if r.is_encrypted:fail(422,"This PDF is password protected. Remove the password and try again.")
        text="\n".join((p.extract_text() or "") for p in list(r.pages)[:15])[:12000]
    except Exception:fail(422,"Text could not be read from this PDF. Try another PDF.")
    audit(db,u,"document.extract","document",d.id,d.patient_id)
    return {"text":text,"limitation":"Text read from the PDF only. This app does not interpret it as medical information. Up to 15 pages are read."}
@router.post("/patients/{pid}/reports",status_code=201)
def create_report(pid:str,item:ReportIn,u=Depends(current_user),db=Depends(get_db)):
    pid,p=scoped(db,u,pid,write=True);role(u,"patient");a=db.get(User,pid)
    sections=[("Health readings",[f"{v.measured_at} | {v.vital_type} {v.value} {v.unit}" for v in rows(db,Vital,Vital.patient_id==pid,order=Vital.measured_at.desc(),limit=100)]),
              ("Patient-reported conditions",[x.name+" ("+x.source_type+")" for x in rows(db,PatientCondition,PatientCondition.patient_id==pid)]),
              ("Allergies",[x.substance+" | "+x.reaction for x in rows(db,Allergy,Allergy.patient_id==pid)]),
              ("Medicine history",[x.name+" | "+x.dose+" | "+x.source_type for x in rows(db,Medication,Medication.patient_id==pid)]),
              ("Symptom checks",[str(x.created_at)+" | "+x.status+" | educational use only" for x in rows(db,Assessment,Assessment.patient_id==pid)]),
              ("Doctor's notes",[x.note_type+": "+x.body for x in rows(db,ClinicalNote,ClinicalNote.patient_id==pid,limit=20)])]
    data=pdf_report(a.name,p.patient_code,sections)
    d=store(db,pid,u.id,"MediSense-summary.pdf","application/pdf",data,item.scope,"report")
    audit(db,u,"report.create","report",d.id,pid);return doc_view(d)
@router.get("/reports/{did}")
def get_report(did:str,u=Depends(current_user),db=Depends(get_db)):
    d=authorized_doc(db,u,did)
    if d.kind!="report":fail(404,"Report not found.")
    return doc_view(d)
@router.get("/reports/{did}/download")
def report_download(did:str,u=Depends(current_user),db=Depends(get_db)):
    d=authorized_doc(db,u,did)
    if d.kind!="report":fail(404,"Report not found.")
    return download(did,u,db)

@router.get("/documents/{did}/ocr")
def ocr(did:str,u=Depends(current_user),db=Depends(get_db)):
    """Optional local OCR; no external service or clinical interpretation."""
    import shutil,subprocess,tempfile
    from PIL import Image
    from pathlib import Path
    import pypdfium2
    d=authorized_doc(db,u,did);p=path_for(d)
    executable=shutil.which("tesseract")
    if not executable:fail(503,"Text reading is not ready on this device. Ask the app administrator to set it up.")
    try:
        with tempfile.TemporaryDirectory() as folder:
            paths=[]
            if d.mime_type=="application/pdf":
                pdf=pypdfium2.PdfDocument(str(p))
                for i in range(min(3,len(pdf))):
                    img=pdf[i].render(scale=1.5).to_pil()
                    out=Path(folder)/f"page{i}.png";img.thumbnail((2200,2200));img.save(out);paths.append(out)
            else:
                with Image.open(p) as img:
                    if img.width*img.height>20000000:fail(422,"This image is too large. Resize it and try again.")
                    img.thumbnail((2200,2200));out=Path(folder)/"image.png";img.convert("RGB").save(out);paths.append(out)
            result=[]
            for image in paths:
                task=subprocess.run([executable,str(image),"stdout","-l","eng"],capture_output=True,text=True,timeout=15,check=True)
                result.append(task.stdout[:4000])
    except HTTPException:raise
    except Exception:fail(422,"Text could not be read from this file. Try a clearer image.")
    audit(db,u,"document.ocr","document",d.id,d.patient_id)
    return {"text":"\n".join(result),"limitation":"Text read from up to three pages. Check the text yourself; this app does not give medical interpretation."}
