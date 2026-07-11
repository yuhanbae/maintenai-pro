"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-09

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("plan", sa.String(50), nullable=False, server_default="trial"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=True),
        sa.Column(
            "role",
            sa.Enum("owner", "admin", "engineer", "technician", "viewer", name="userrole"),
            nullable=False,
            server_default="viewer",
        ),
        sa.Column(
            "auth_provider",
            sa.Enum("local", "google", "microsoft", name="authprovider"),
            nullable=False,
            server_default="local",
        ),
        sa.Column("oauth_subject", sa.String(255), nullable=True),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_org_id", "users", ["org_id"])
    op.create_index("ix_users_email", "users", ["email"])
    op.create_unique_constraint("uq_users_org_email", "users", ["org_id", "email"])

    op.create_table(
        "sites",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("location", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_sites_org_id", "sites", ["org_id"])

    op.create_table(
        "equipment",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("site_id", pg.UUID(as_uuid=True), sa.ForeignKey("sites.id"), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("tag", sa.String(100), nullable=False),
        sa.Column(
            "category",
            sa.Enum(
                "motor", "pump", "compressor", "plc", "hmi", "vfd", "sensor",
                "mcc_panel", "transformer", "generator", "water_treatment", "other",
                name="equipmentcategory",
            ),
            nullable=False,
        ),
        sa.Column("manufacturer", sa.String(255), nullable=True),
        sa.Column("model_number", sa.String(255), nullable=True),
        sa.Column("serial_number", sa.String(255), nullable=True),
        sa.Column("install_date", sa.String(50), nullable=True),
        sa.Column(
            "status",
            sa.Enum("operational", "degraded", "down", "maintenance", "decommissioned", name="equipmentstatus"),
            nullable=False,
            server_default="operational",
        ),
        sa.Column("health_score", sa.Float, nullable=True),
        sa.Column("remaining_useful_life_days", sa.Float, nullable=True),
        sa.Column("specs", pg.JSONB, nullable=False, server_default="{}"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_equipment_org_id", "equipment", ["org_id"])
    op.create_index("ix_equipment_tag", "equipment", ["tag"])

    op.create_table(
        "alarms",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=False),
        sa.Column("code", sa.String(100), nullable=True),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column(
            "severity",
            sa.Enum("info", "warning", "critical", "emergency", name="alarmseverity"),
            nullable=False,
            server_default="warning",
        ),
        sa.Column(
            "status",
            sa.Enum("active", "acknowledged", "resolved", name="alarmstatus"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("ai_diagnosis", sa.Text, nullable=True),
        sa.Column("acknowledged_by", pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_alarms_org_id", "alarms", ["org_id"])
    op.create_index("ix_alarms_equipment_id", "alarms", ["equipment_id"])

    op.create_table(
        "conversations",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=True),
        sa.Column("title", sa.String(255), nullable=False, server_default="New conversation"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_conversations_org_id", "conversations", ["org_id"])
    op.create_index("ix_conversations_user_id", "conversations", ["user_id"])

    op.create_table(
        "messages",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("conversation_id", pg.UUID(as_uuid=True), sa.ForeignKey("conversations.id"), nullable=False),
        sa.Column("role", sa.Enum("user", "assistant", "system", name="messagerole"), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("meta", pg.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_messages_conversation_id", "messages", ["conversation_id"])

    op.create_table(
        "documents",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("uploaded_by", pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=True),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("storage_path", sa.String(1000), nullable=False),
        sa.Column(
            "doc_type",
            sa.Enum(
                "pdf", "docx", "xlsx", "csv", "image", "tia_portal", "ecostruxure", "kinco", "other",
                name="documenttype",
            ),
            nullable=False,
        ),
        sa.Column("size_bytes", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "index_status",
            sa.Enum("pending", "processing", "indexed", "failed", name="indexstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("chunk_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_org_id", "documents", ["org_id"])


def downgrade() -> None:
    op.drop_table("documents")
    op.drop_table("messages")
    op.drop_table("conversations")
    op.drop_table("alarms")
    op.drop_table("equipment")
    op.drop_table("sites")
    op.drop_table("users")
    op.drop_table("organizations")
    for enum_name in [
        "indexstatus", "documenttype", "messagerole", "alarmstatus", "alarmseverity",
        "equipmentstatus", "equipmentcategory", "authprovider", "userrole",
    ]:
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)
