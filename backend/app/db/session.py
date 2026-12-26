from functools import lru_cache
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings

@lru_cache
def get_engine():
    engine = create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": 3},
    )

    # MySQL/MariaDB DATETIME has no timezone offset; make every session UTC.
    @event.listens_for(engine, "connect")
    def set_utc(dbapi_connection, _connection_record):
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET time_zone = '+00:00'")

    return engine

def session_factory():
    return sessionmaker(bind=get_engine(), expire_on_commit=False)
