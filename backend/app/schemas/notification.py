from pydantic import BaseModel


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: bool = True
    whatsapp_enabled: bool = False
    whatsapp_number: str | None = None
    telegram_enabled: bool = False
    telegram_chat_id: str | None = None
    push_enabled: bool = False
    push_device_token: str | None = None
    min_severity: str = "critical"  # info | warning | critical | emergency


class NotificationPreferenceOut(NotificationPreferenceUpdate):
    model_config = {"from_attributes": True}
