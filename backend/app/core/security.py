import secrets, hashlib, time
from datetime import timedelta, timezone
from collections import defaultdict, deque
from threading import Lock
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from app.core.config import get_settings
from app.db.session import session_factory
from app.models.platform import User, Session, PatientProfile, DoctorProfile, DoctorPatientLink, Consent, AuditLog, Notification, now

hasher=PasswordHasher()
bearer=HTTPBearer(auto_error=False)
def get_db():
    with session_factory()() as db:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise

def fail(code,detail): raise HTTPException(code,detail)
def password_hash(value): return hasher.hash(value)
def verify_password(stored,value):
    try:return hasher.verify(stored,value)
    except (VerificationError,InvalidHashError):return False
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def public_user(u,db):
    out={"id":u.id,"name":u.name,"email":u.email,"role":u.role,"status":u.status,"created_at":u.created_at}
    if u.role=="doctor":
        p=db.get(DoctorProfile,u.id)
        out.update(verification_status=p.verification_status if p else "pending")
    return out
def audit(db,u,action,entity_type,entity_id=None,patient_id=None,details=None):
    db.add(AuditLog(actor_id=u.id if u else None,action=action,entity_type=entity_type,entity_id=str(entity_id) if entity_id else None,patient_id=patient_id,details=details or {}))
def notify(db,user_id,title,body,type="system"):
    db.add(Notification(user_id=user_id,title=title,body=body,type=type))
def access_token(u,s):
    expiry=(now()+timedelta(minutes=20)).replace(tzinfo=timezone.utc)
    return jwt.encode({"sub":u.id,"sid":s.id,"exp":expiry,"iss":"medisense-local","type":"access"},get_settings().jwt_secret,algorithm="HS256")
def create_session(db,u):
    refresh=secrets.token_urlsafe(48)
    s=Session(user_id=u.id,refresh_hash=digest(refresh),expires_at=now()+timedelta(days=7))
    db.add(s);db.flush()
    return {"access_token":access_token(u,s),"refresh_token":s.id+"."+refresh,"token_type":"bearer","user":public_user(u,db)}
def current_session(credentials:HTTPAuthorizationCredentials|None=Depends(bearer),db:DBSession=Depends(get_db)):
    if not credentials:fail(401,"Sign in to continue.")
    try:
        claims=jwt.decode(credentials.credentials,get_settings().jwt_secret,algorithms=["HS256"],issuer="medisense-local",options={"require":["exp","sub","sid","type"]})
        if claims["type"]!="access":raise ValueError
    except (jwt.InvalidTokenError,ValueError):fail(401,"Session expired. Sign in again.")
    s=db.get(Session,claims["sid"]);u=db.get(User,claims["sub"])
    if not s or not u or s.user_id!=u.id or s.revoked or s.expires_at<=now() or u.status!="active":fail(401,"Your sign-in ended or this account is turned off. Sign in again.")
    return u,s
def current_user(session=Depends(current_session)):return session[0]
def role(u,*roles):
    if u.role not in roles:fail(403,"Role is not permitted.")
def approved_doctor(db,uid):
    d=db.get(DoctorProfile,uid);u=db.get(User,uid)
    return bool(d and u and u.status=="active" and d.verification_status=="approved")
def patient_scope(db,u,pid,write=False,doctor_only=False):
    p=db.get(PatientProfile,pid);target=db.get(User,pid)
    if not p or not target or target.status!="active":fail(404,"Patient not found.")
    if u.role=="patient" and u.id==pid and not doctor_only:return p
    if u.role=="doctor" and approved_doctor(db,u.id):
        link=db.scalar(select(DoctorPatientLink).where(DoctorPatientLink.doctor_id==u.id,DoctorPatientLink.patient_id==pid,DoctorPatientLink.status=="active"))
        consent=db.get(Consent,link.consent_id) if link else None
        if consent and consent.status=="active" and consent.revoked_at is None and consent.patient_id==pid and consent.grantee_id==u.id and consent.scope=="clinical_records":
            audit(db,u,"record.write" if write else "record.read","patient",pid,pid)
            return p
    fail(403,"You do not have permission to view this record.")
attempts=defaultdict(deque); lock=Lock()
def throttle(key,limit=10,window=60):
    with lock:
        q=attempts[key]; t=time.monotonic()
        while q and t-q[0]>window:q.popleft()
        if len(q)>=limit:fail(429,"Too many tries. Wait a minute, then try again.")
        q.append(t)
        if len(attempts)>10000:
            expired=[k for k,v in attempts.items() if not v or t-v[-1]>window]
            for k in expired:attempts.pop(k,None)
