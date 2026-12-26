import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable
from app.core.config import Settings
from app.models import ModelVersion
from app.db.session import get_engine

def test_accepts_mysql_and_mariadb():
    for dialect in ["mysql", "mariadb"]:
        assert Settings(database_url=f"{dialect}+pymysql://u:p@127.0.0.1:3306/medisense").database_url.startswith(dialect)

def test_rejects_old_postgres_url():
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql+psycopg://user:pass@localhost/db")

def test_mysql_schema_compiles():
    ddl = str(CreateTable(ModelVersion.__table__).compile(dialect=mysql.dialect()))
    assert "CHAR(32)" in ddl
    assert "DATETIME" in ddl
    assert "UUID" not in ddl

def test_mysql_engine_connects_through_pymysql():
    engine = get_engine()
    assert engine.dialect.name == "mysql"
    assert engine.dialect.driver == "pymysql"
    # Engine creation doesn't contact the server; integration test checks actual DB.
