from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from app.core.security import *
from app.models.platform import *
from app.schemas.platform import Login,Register,Refresh

router=APIRouter(prefix="/auth",tags=["Authentication"])
@router.post("/register",status_code=201)
def register(item:Register,request:Request,db=Depends(get_db)):
    throttle("register:"+str(request.client.host if request.client else "unknown"),10,60)
    if not item.agree_demo or not get_settings().demo_mode:fail(400,"Use sample information only.")
    email=item.email.lower()
    if "@" not in email:fail(422,"Enter an email address.")
    if db.scalar(select(User).where(User.email==email)):fail(409,"Email already registered.")
    if item.role=="doctor" and not item.license_number:fail(422,"Enter a sample license number.")
    u=User(name=item.name,email=email,password_hash=password_hash(item.password),role=item.role)
    db.add(u);db.flush()
    if u.role=="patient":db.add(PatientProfile(user_id=u.id,patient_code="DEMO-"+u.id[:8].upper()))
    else:db.add(DoctorProfile(user_id=u.id,specialization=item.specialization,license_number=item.license_number,workplace=item.workplace))
    db.flush();audit(db,u,"register","user",u.id)
    return create_session(db,u)

@router.post("/login")
def login(item:Login,request:Request,db=Depends(get_db)):
    throttle("login:"+str(request.client.host if request.client else "unknown")+":"+item.email.lower(),10,60)
    u=db.scalar(select(User).where(User.email==item.email.lower()))
    if not u or not verify_password(u.password_hash,item.password) or u.status!="active":
        audit(db,None,"login.failed","user");db.commit();fail(401,"Email or password is incorrect, or this account is turned off.")
    u.last_login_at=now();audit(db,u,"login","user",u.id)
    return create_session(db,u)

@router.get("/me")
def me(u=Depends(current_user),db=Depends(get_db)):return public_user(u,db)

@router.post("/refresh")
def refresh(item:Refresh,db=Depends(get_db)):
    parts=item.refresh_token.split(".",1)
    if len(parts)!=2:fail(401,"Invalid refresh token.")
    s=db.scalar(select(Session).where(Session.id==parts[0]).with_for_update())
    if not s or s.revoked or s.expires_at<=now() or not secrets.compare_digest(s.refresh_hash,digest(parts[1])):fail(401,"Invalid refresh token.")
    u=db.get(User,s.user_id)
    if not u or u.status!="active":fail(401,"Inactive account.")
    token=secrets.token_urlsafe(48);s.refresh_hash=digest(token);db.flush()
    return {"access_token":access_token(u,s),"refresh_token":s.id+"."+token,"token_type":"bearer","user":public_user(u,db)}

@router.post("/logout")
def logout(session=Depends(current_session),db=Depends(get_db)):
    u,s=session;s.revoked=True;audit(db,u,"logout","session",s.id)
    return {"ok":True}
