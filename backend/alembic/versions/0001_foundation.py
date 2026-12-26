"""Foundation: inactive experimental model registry."""
from alembic import op
import sqlalchemy as sa

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("model_versions",
        sa.Column("id", sa.Uuid(native_uuid=False), primary_key=True),
        sa.Column("model_name", sa.String(100), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("artifact_location", sa.Text(), nullable=False),
        sa.Column("validation_status", sa.String(64), nullable=False),
        sa.Column("metrics_summary", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=False), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("model_name", "version", name="uq_model_name_version"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4", mysql_collate="utf8mb4_unicode_ci",
    )

def downgrade():
    op.drop_table("model_versions")
