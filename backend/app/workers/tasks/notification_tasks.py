"""
Fans an alarm out to every user in the org whose NotificationPreference
opts them in at or above the alarm's severity. Runs as a Celery task so a
slow SMTP/WhatsApp/Telegram call never blocks the request that created the
alarm.
"""
import asyncio
import uuid

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.alarm import Alarm, AlarmSeverity
from app.models.equipment import Equipment
from app.models.notification import NotificationPreference
from app.models.user import User
from app.services.notification_service import get_channel
from app.workers.celery_app import celery_app

_SEVERITY_RANK = {
    AlarmSeverity.INFO: 0,
    AlarmSeverity.WARNING: 1,
    AlarmSeverity.CRITICAL: 2,
    AlarmSeverity.EMERGENCY: 3,
}


@celery_app.task(name="app.workers.tasks.send_alarm_notifications")
def send_alarm_notifications_task(alarm_id: str) -> dict:
    return asyncio.run(_send(alarm_id))


async def _send(alarm_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Alarm).where(Alarm.id == uuid.UUID(alarm_id)))
        alarm = result.scalar_one_or_none()
        if not alarm:
            return {"status": "not_found"}

        equipment_result = await db.execute(select(Equipment).where(Equipment.id == alarm.equipment_id))
        equipment = equipment_result.scalar_one_or_none()
        equipment_name = equipment.name if equipment else "Unknown equipment"

        prefs_result = await db.execute(
            select(User, NotificationPreference)
            .join(NotificationPreference, NotificationPreference.user_id == User.id)
            .where(User.org_id == alarm.org_id, User.is_active.is_(True))
        )
        rows = prefs_result.all()

        subject = f"[{alarm.severity.value.upper()}] {equipment_name}"
        body = (
            f"{alarm.message}\n\n"
            f"Equipment: {equipment_name}\n"
            f"Code: {alarm.code or '\u2014'}\n"
            f"Severity: {alarm.severity.value}\n\n"
            "Open MaintenAI Pro to acknowledge and view the AI Copilot's suggested next steps."
        )

        sent_count = 0
        for user, prefs in rows:
            if _SEVERITY_RANK[alarm.severity] < _SEVERITY_RANK.get(AlarmSeverity(prefs.min_severity), 2):
                continue

            if prefs.email_enabled:
                if await get_channel("email").send(user.email, subject, body):
                    sent_count += 1
            if prefs.whatsapp_enabled and prefs.whatsapp_number:
                if await get_channel("whatsapp").send(prefs.whatsapp_number, subject, body):
                    sent_count += 1
            if prefs.telegram_enabled and prefs.telegram_chat_id:
                if await get_channel("telegram").send(prefs.telegram_chat_id, subject, body):
                    sent_count += 1
            if prefs.push_enabled and prefs.push_device_token:
                await get_channel("push").send(prefs.push_device_token, subject, body)

        return {"status": "ok", "notified_users": len(rows), "sends_succeeded": sent_count}
