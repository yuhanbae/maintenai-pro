from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.alarm import Alarm, AlarmSeverity, AlarmStatus
from app.models.user import User
from app.schemas.alarm import AlarmCreate

router = APIRouter(prefix="/api/v1/alarms", tags=["alarms"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_alarm(
    payload: AlarmCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Manual/API alarm creation — also the path threshold-breach detection in
    a future protocol-adapter enhancement would call. Critical/emergency
    alarms trigger the notification fan-out immediately; lower severities
    are surfaced on the dashboard without paging anyone.
    """
    alarm = Alarm(org_id=current_user.org_id, **payload.model_dump())
    db.add(alarm)
    await db.commit()
    await db.refresh(alarm)

    if alarm.severity in (AlarmSeverity.CRITICAL, AlarmSeverity.EMERGENCY):
        from app.workers.tasks.notification_tasks import send_alarm_notifications_task

        send_alarm_notifications_task.delay(str(alarm.id))

    return alarm


@router.get("")
async def list_alarms(
    active_only: bool = True,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Alarm).where(Alarm.org_id == current_user.org_id)
    if active_only:
        query = query.where(Alarm.status == AlarmStatus.ACTIVE)
    result = await db.execute(query.order_by(Alarm.created_at.desc()))
    return result.scalars().all()


@router.post("/{alarm_id}/acknowledge")
async def acknowledge_alarm(
    alarm_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Alarm).where(Alarm.id == alarm_id))
    alarm = result.scalar_one_or_none()
    if not alarm or alarm.org_id != current_user.org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alarm not found")

    alarm.status = AlarmStatus.ACKNOWLEDGED
    alarm.acknowledged_by = current_user.id
    await db.commit()
    return {"status": "acknowledged"}
