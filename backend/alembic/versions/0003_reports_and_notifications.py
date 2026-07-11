"""add reports and notification preferences

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-10

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reports",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("requested_by", pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=True),
        sa.Column(
            "report_type",
            sa.Enum(
                "daily", "weekly", "monthly", "failure", "root_cause_analysis", "inspection", "commissioning",
                name="reporttype",
            ),
            nullable=False,
        ),
        sa.Column("report_format", sa.Enum("pdf", "xlsx", name="reportformat"), nullable=False, server_default="pdf"),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "generating", "ready", "failed", name="reportstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("params", pg.JSONB, nullable=False, server_default="{}"),
        sa.Column("storage_path", sa.String(1000), nullable=True),
        sa.Column("error_message", sa.String(1000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_reports_org_id", "reports", ["org_id"])

    op.create_table(
        "notification_preferences",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("email_enabled", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("whatsapp_enabled", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("whatsapp_number", sa.String(30), nullable=True),
        sa.Column("telegram_enabled", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("telegram_chat_id", sa.String(50), nullable=True),
        sa.Column("push_enabled", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("push_device_token", sa.String(500), nullable=True),
        sa.Column("min_severity", sa.String(20), nullable=False, server_default="critical"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_notification_preferences_user_id", "notification_preferences", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_table("notification_preferences")
    op.drop_table("reports")
    sa.Enum(name="reportstatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="reportformat").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="reporttype").drop(op.get_bind(), checkfirst=True)
