"""
Telemetry ingestion. This is the single write path every protocol adapter
(MQTT/Modbus/OPC UA/S7) and manual entry uses — see
`app/protocol_adapters/` for the adapters that call this from outside a
request context, and `docs/API.md` for the REST shape external systems can
POST to directly.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.equipment import Equipment
from app.models.telemetry import SensorReading
from app.models.user import User
from app.schemas.telemetry import ReadingBatchIn, ReadingIn, ReadingOut

router = APIRouter(prefix="/api/v1/telemetry", tags=["telemetry"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def ingest_reading(
    payload: ReadingIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _assert_equipment_in_org(payload.equipment_id, current_user, db)
    db.add(_reading_from_payload(payload, current_user.org_id))
    await db.commit()
    return {"status": "recorded"}


@router.post("/batch", status_code=status.HTTP_201_CREATED)
async def ingest_batch(
    payload: ReadingBatchIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    equipment_ids = {r.equipment_id for r in payload.readings}
    for eq_id in equipment_ids:
        await _assert_equipment_in_org(eq_id, current_user, db)

    db.add_all(_reading_from_payload(r, current_user.org_id) for r in payload.readings)
    await db.commit()
    return {"status": "recorded", "count": len(payload.readings)}


@router.get("/{equipment_id}/history", response_model=list[ReadingOut])
async def get_history(
    equipment_id: str,
    tag_name: str | None = None,
    limit: int = 200,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _assert_equipment_in_org(equipment_id, current_user, db)
    query = select(SensorReading).where(SensorReading.equipment_id == equipment_id)
    if tag_name:
        query = query.where(SensorReading.tag_name == tag_name)
    query = query.order_by(SensorReading.recorded_at.desc()).limit(min(limit, 2000))
    result = await db.execute(query)
    return list(reversed(result.scalars().all()))


def _reading_from_payload(payload: ReadingIn, org_id) -> SensorReading:
    return SensorReading(
        org_id=org_id,
        equipment_id=payload.equipment_id,
        tag_name=payload.tag_name,
        value=payload.value,
        unit=payload.unit,
        protocol=payload.protocol,
        recorded_at=payload.recorded_at or datetime.now(timezone.utc),
    )


async def _assert_equipment_in_org(equipment_id, current_user: User, db: AsyncSession) -> None:
    result = await db.execute(
        select(Equipment.id).where(Equipment.id == equipment_id, Equipment.org_id == current_user.org_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Equipment not found")
