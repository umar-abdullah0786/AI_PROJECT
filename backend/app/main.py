from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import router
from app.core.config import get_settings
from app.schemas.status import Health

VERSION = "1.0.0"
settings = get_settings()
if settings.app_env != "development":
    raise RuntimeError("This academic demo is restricted to local development.")
app = FastAPI(
    title="MediSense AI", version=VERSION,
    description="Fictional academic demo. Experimental ML only; not a diagnostic or clinical system.",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url="/redoc" if settings.app_env == "development" else None,
    openapi_url="/openapi.json" if settings.app_env == "development" else None,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
    allow_credentials=False, allow_methods=["GET","POST","PATCH","OPTIONS"], allow_headers=["Accept","Authorization","Content-Type"])

@app.get("/health", response_model=Health, tags=["Foundation"])
def health():
    """Liveness does not depend on database availability."""
    return Health(status="ok", service="medisense-api", version=VERSION)

app.include_router(router, prefix="/api/v1")
