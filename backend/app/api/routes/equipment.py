from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.core.database import get_db
from app.models.equipment import Equipment
from app.models.user import User, UserRole
from app.schemas.equipment import EquipmentCreate, EquipmentOut
from app.schemas.telemetry import HealthScoreOut
from app.services.predictive_maintenance import compute_health_score

router = APIRouter(prefix="/api/v1/equipment", tags=["equipment"])


@router.get("", response_model=list[EquipmentOut])
async def list_equipment(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Equipment).where(Equipment.org_id == current_user.org_id))
    return result.scalars().all()


@router.post("", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
async def create_equipment(
    payload: EquipmentCreate,
    current_user: User = Depends(require_role(UserRole.ENGINEER)),
    db: AsyncSession = Depends(get_db),
):
    equipment = Equipment(org_id=current_user.org_id, **payload.model_dump())
    db.add(equipment)
    await db.commit()
    await db.refresh(equipment)
    return equipment


@router.get("/{equipment_id}", response_model=EquipmentOut)
async def get_equipment(
    equipment_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Equipment).where(Equipment.id == equipment_id))
    equipment = result.scalar_one_or_none()
    if not equipment or equipment.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Equipment not found")
    return equipment


@router.get("/{equipment_id}/health", response_model=HealthScoreOut)
async def get_health_score(
    equipment_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Recomputes and returns the equipment's health score on demand — cheap
    enough (bounded alarm/reading lookback queries) to run per-request
    rather than only relying on the nightly Celery recompute.
    """
    equipment = await _get_owned_equipment(equipment_id, current_user, db)
    result = await compute_health_score(db, equipment)

    equipment.health_score = result["health_score"]
    equipment.remaining_useful_life_days = result["remaining_useful_life_days"]
    await db.commit()

    return HealthScoreOut(equipment_id=equipment.id, **result)


async def _get_owned_equipment(equipment_id: str, current_user: User, db: AsyncSession) -> Equipment:
    result = await db.execute(select(Equipment).where(Equipment.id == equipment_id))
    equipment = result.scalar_one_or_none()
    if not equipment or equipment.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Equipment not found")
    return equipment
