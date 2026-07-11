"""add telemetry tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-10

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    protocol_enum = sa.Enum(
        "mqtt", "modbus_tcp", "opc_ua", "s7", "bacnet", "manual", "rest", name="protocol"
    )
    protocol_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "sensor_readings",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=False),
        sa.Column("tag_name", sa.String(100), nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("protocol", protocol_enum, nullable=False, server_default="manual"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sensor_readings_org_id", "sensor_readings", ["org_id"])
    op.create_index("ix_sensor_readings_equipment_id", "sensor_readings", ["equipment_id"])
    op.create_index("ix_sensor_readings_tag_name", "sensor_readings", ["tag_name"])
    op.create_index("ix_sensor_readings_recorded_at", "sensor_readings", ["recorded_at"])
    op.create_index(
        "ix_sensor_readings_equipment_tag_time",
        "sensor_readings",
        ["equipment_id", "tag_name", "recorded_at"],
    )

    op.create_table(
        "tag_mappings",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("equipment_id", pg.UUID(as_uuid=True), sa.ForeignKey("equipment.id"), nullable=False),
        sa.Column("protocol", protocol_enum, nullable=False),
        sa.Column("tag_name", sa.String(100), nullable=False),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("connection", pg.JSONB, nullable=False, server_default="{}"),
        sa.Column("scale", sa.Float, nullable=False, server_default="1.0"),
        sa.Column("offset", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("poll_interval_seconds", sa.Integer, nullable=False, server_default="30"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_tag_mappings_org_id", "tag_mappings", ["org_id"])
    op.create_index("ix_tag_mappings_equipment_id", "tag_mappings", ["equipment_id"])


def downgrade() -> None:
    op.drop_table("tag_mappings")
    op.drop_table("sensor_readings")
    sa.Enum(name="protocol").drop(op.get_bind(), checkfirst=True)
