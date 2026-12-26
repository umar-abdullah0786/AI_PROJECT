from functools import lru_cache
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8", extra="ignore"
    )
    app_env: str = "development"
    database_url: str
    jwt_secret: str = "change-this-local-demo-secret-9ae157b5347d47c88b0e2f"
    demo_mode: bool = True
    context_model_enabled: bool = False
    storage_dir: Path = Path(__file__).resolve().parents[2] / "private_storage"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @field_validator("database_url")
    @classmethod
    def require_mysql(cls, url: str) -> str:
        if not url.startswith(("mysql+pymysql://", "mariadb+pymysql://")):
            raise ValueError("Use a MySQL/MariaDB URL with the PyMySQL driver.")
        return url

@lru_cache
def get_settings() -> Settings:
    return Settings()
