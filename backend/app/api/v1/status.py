from fastapi import APIRouter, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.db.session import get_engine
from app.schemas.status import Readiness

router = APIRouter(tags=["Foundation"])

@router.get("/status", response_model=Readiness, responses={503: {"model": Readiness}})
def readiness(response: Response) -> Readiness:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
            if revision != "0002_platform":
                response.status_code = 503
                return Readiness(status="not_ready", database="connected", migration="not_verified")
            conn.execute(text("SELECT 1 FROM model_versions LIMIT 1"))
        return Readiness(status="ready", database="connected", migration="applied")
    except SQLAlchemyError:
        response.status_code = 503
        return Readiness(status="not_ready", database="unavailable", migration="not_verified")
