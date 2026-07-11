"""
Nightly (and on-demand) health score recompute for every piece of equipment
in every org. The per-request recompute in `equipment.get_health_score`
covers "check this one asset now"; this task covers "keep the dashboard's
health badges fresh even for equipment nobody has looked at today."
"""
import asyncio
import uuid

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.equipment import Equipment
from app.services.predictive_maintenance import compute_health_score
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.recompute_all_health_scores")
def recompute_all_health_scores_task() -> dict:
    return asyncio.run(_recompute_all())


@celery_app.task(name="app.workers.tasks.recompute_health_score")
def recompute_health_score_task(equipment_id: str) -> dict:
    return asyncio.run(_recompute_one(equipment_id))


async def _recompute_all() -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Equipment).where(Equipment.status != "decommissioned"))
        equipment_list = result.scalars().all()

        updated = 0
        for equipment in equipment_list:
            score = await compute_health_score(db, equipment)
            equipment.health_score = score["health_score"]
            equipment.remaining_useful_life_days = score["remaining_useful_life_days"]
            updated += 1
        await db.commit()

        return {"status": "ok", "equipment_scored": updated}


async def _recompute_one(equipment_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Equipment).where(Equipment.id == uuid.UUID(equipment_id)))
        equipment = result.scalar_one_or_none()
        if not equipment:
            return {"status": "not_found"}

        score = await compute_health_score(db, equipment)
        equipment.health_score = score["health_score"]
        equipment.remaining_useful_life_days = score["remaining_useful_life_days"]
        await db.commit()
        return {"status": "ok", **score}
