from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict
class Schema(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
class Login(Schema):
    email: str=Field(min_length=3,max_length=191)
    password: str=Field(min_length=8,max_length=128)
class Register(Login):
    name: str=Field(min_length=2,max_length=120)
    role: Literal["patient","doctor"]="patient"
    specialization: str=Field(default="",max_length=120)
    license_number: str=Field(default="",max_length=80)
    workplace: str=Field(default="",max_length=120)
    agree_demo: bool
class Refresh(Schema):
    refresh_token:str=Field(min_length=30,max_length=256)
class Profile(Schema):
    name:str=Field(min_length=2,max_length=120)
    date_of_birth:date|None=None
    sex_at_birth:str=Field(default="",max_length=32)
    blood_group:str=Field(default="",max_length=12)
    phone:str=Field(default="",max_length=32)
    emergency_contact:str=Field(default="",max_length=160)
    locale:Literal["en","ur"]="en"
class DoctorAccess(Schema):
    doctor_id:str
class ConditionIn(Schema):
    name:str=Field(min_length=1,max_length=160)
    onset_date:date|None=None
    notes:str=Field(default="",max_length=5000)
class AllergyIn(Schema):
    substance:str=Field(min_length=1,max_length=160)
    reaction:str=Field(default="",max_length=240)
    severity:Literal["unspecified","mild","moderate","severe"]="unspecified"
class MedicationIn(Schema):
    name:str=Field(min_length=1,max_length=160)
    dose:str=Field(default="",max_length=80)
    route:str=Field(default="",max_length=80)
    frequency:str=Field(default="",max_length=120)
    instructions:str=Field(default="",max_length=3000)
VITAL_UNITS={"systolic_bp":"mmHg","diastolic_bp":"mmHg","pulse":"bpm","temperature":"°C","spo2":"%","respiratory_rate":"breaths/min","glucose":"mg/dL","height":"cm","weight":"kg"}
class VitalIn(Schema):
    vital_type:Literal["systolic_bp","diastolic_bp","pulse","temperature","spo2","respiratory_rate","glucose","height","weight"]
    value:float=Field(ge=0,le=10000,allow_inf_nan=False)
    unit:str
    measured_at:datetime
    source:Literal["patient_entered","clinician_entered","device_import"]="patient_entered"
    notes:str=Field(default="",max_length=1000)
    corrected_from_id:str|None=None
    @field_validator("unit")
    @classmethod
    def unit_matches(cls,v,info):
        if VITAL_UNITS.get(info.data.get("vital_type")) != v: raise ValueError("Select the required unit for the measurement.")
        return v
class AssessmentIn(Schema):
    symptom_ids:list[str]=Field(min_length=1,max_length=132)
    severity:Literal["mild","moderate","severe"]="moderate"
    onset:datetime|None=None
    duration_text:str=Field(default="",max_length=120)
    frequency:str=Field(default="",max_length=80)
    additional_notes:str=Field(default="",max_length=3000)
    vital_record_ids:list[str]=Field(default_factory=list,max_length=20)
    emergency:bool=False
    demo_ack:bool
class ReviewIn(Schema):
    note:str=Field(min_length=1,max_length=5000)
class NoteIn(Schema):
    note_type:Literal["visit","diagnosis","follow_up","general"]="general"
    body:str=Field(min_length=1,max_length=5000)
    amended_from_id:str|None=None
class AppointmentIn(Schema):
    doctor_id:str
    patient_id:str|None=None
    scheduled_at:datetime
    duration:int=Field(default=30,ge=10,le=120)
    reason:str=Field(default="",max_length=240)
    location_or_mode:str=Field(default="Demo clinic",max_length=120)
class AppointmentPatch(Schema):
    status:Literal["requested","confirmed","cancelled","completed"]
    scheduled_at:datetime|None=None
class VerifyIn(Schema):
    status:Literal["approved","rejected","suspended"]
    reason:str=Field(min_length=3,max_length=500)
class UserPatch(Schema):
    status:Literal["active","inactive"]
class ReportIn(Schema):
    scope:Literal["private","shared"]="private"
class ShareIn(Schema):
    scope:Literal["private","shared"]
