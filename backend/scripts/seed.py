"""
Seeds a demo organization with sample users, equipment, and alarms so the
dashboard is populated on first run.

Usage (inside the backend container):
    python -m scripts.seed
"""
import asyncio

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.alarm import Alarm, AlarmSeverity
from app.models.equipment import Equipment, EquipmentCategory, EquipmentStatus
from app.models.organization import Organization
from app.models.user import AuthProvider, User, UserRole

DEMO_EQUIPMENT = [
    ("Jack Pump 12", "JP-012", EquipmentCategory.PUMP, "Lufkin", 87.0),
    ("MCC Panel A", "MCC-A", EquipmentCategory.MCC_PANEL, "Schneider Electric", 95.0),
    ("Feed Water VFD", "VFD-201", EquipmentCategory.VFD, "Danfoss", 62.0),
    ("Main PLC Rack", "PLC-001", EquipmentCategory.PLC, "Siemens S7-1500", 99.0),
    ("Booster Compressor", "CMP-05", EquipmentCategory.COMPRESSOR, "Atlas Copco", 74.0),
]


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        org = Organization(name="Demo Operations Co.", slug="demo")
        db.add(org)
        await db.flush()

        admin = User(
            org_id=org.id,
            email="admin@demo.maintenai.pro",
            full_name="Demo Admin",
            hashed_password=hash_password("ChangeMe123!"),
            role=UserRole.OWNER,
            auth_provider=AuthProvider.LOCAL,
        )
        db.add(admin)
        await db.flush()

        equipment_rows = []
        for name, tag, category, manufacturer, health in DEMO_EQUIPMENT:
            eq = Equipment(
                org_id=org.id,
                name=name,
                tag=tag,
                category=category,
                manufacturer=manufacturer,
                status=EquipmentStatus.OPERATIONAL if health > 70 else EquipmentStatus.DEGRADED,
                health_score=health,
            )
            db.add(eq)
            equipment_rows.append(eq)
        await db.flush()

        db.add(
            Alarm(
                org_id=org.id,
                equipment_id=equipment_rows[2].id,  # Feed Water VFD
                code="F0071",
                message="Overcurrent trip on output stage",
                severity=AlarmSeverity.CRITICAL,
            )
        )
        db.add(
            Alarm(
                org_id=org.id,
                equipment_id=equipment_rows[0].id,  # Jack Pump 12
                code="LOW-FLOW",
                message="Flow below setpoint for 15 minutes",
                severity=AlarmSeverity.WARNING,
            )
        )

        await db.commit()
        print(f"Seeded org '{org.slug}' — login as admin@demo.maintenai.pro / ChangeMe123!")


if __name__ == "__main__":
    asyncio.run(seed())
