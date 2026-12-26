CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_foundation

CREATE TABLE model_versions (
    id CHAR(32) NOT NULL, 
    model_name VARCHAR(100) NOT NULL, 
    version VARCHAR(64) NOT NULL, 
    artifact_location TEXT NOT NULL, 
    validation_status VARCHAR(64) NOT NULL, 
    metrics_summary TEXT NOT NULL, 
    active BOOL NOT NULL, 
    created_at DATETIME NOT NULL DEFAULT now(), 
    PRIMARY KEY (id), 
    CONSTRAINT uq_model_name_version UNIQUE (model_name, version)
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_unicode_ci;

INSERT INTO alembic_version (version_num) VALUES ('0001_foundation');

