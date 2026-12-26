from typing import Literal
from pydantic import BaseModel

class Health(BaseModel):
    status: Literal["ok"]
    service: str
    version: str

class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["connected", "unavailable"]
    migration: Literal["applied", "not_verified"]
