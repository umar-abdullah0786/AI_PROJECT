from fastapi import APIRouter
from app.api.v1 import status,auth,patients,assessments,operations,documents
router=APIRouter()
for sub in (status.router,auth.router,patients.router,assessments.router,operations.router,documents.router):router.include_router(sub)

from app.ml.context_report import router as context_report_router
router.include_router(context_report_router)
