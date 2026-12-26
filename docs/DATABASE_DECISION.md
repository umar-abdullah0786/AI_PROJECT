# Database decision (applies to all phases)

Umar selected XAMPP MySQL/MariaDB instead of the blueprint's original PostgreSQL. All phases use this database, SQLAlchemy 2.0, PyMySQL, and Alembic. No Docker or PostgreSQL is required.

- MySQL/MariaDB 10.4+ (XAMPP) is the local development target.
- DB host 127.0.0.1, default port 3306, schema medisense; use a local dedicated database account.
- Use InnoDB and utf8mb4_unicode_ci; avoid PostgreSQL-specific extensions, arrays, or native types.
- Use SQLAlchemy Uuid(native_uuid=False) stored as CHAR(32) for consistent UUIDs across versions.
- Store timestamps as UTC naive DATETIME in the DB; set every DB session timezone to +00:00 and expose ISO-8601 UTC timestamps in future APIs.
- Use MySQL-compatible constraints, indexes, foreign keys, and Alembic migrations. MySQL DDL may auto-commit, so test migrations against a disposable database.
- The existing FastAPI, React and ML architecture and Phase 1–9 implementation uses this database. Never store real patient data in XAMPP or activate the experimental model in production.
