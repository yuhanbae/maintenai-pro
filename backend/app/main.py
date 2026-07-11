from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import alarms, auth, chat, documents, equipment, notifications, reports, telemetry
from app.core.config import settings

app = FastAPI(
    title="MaintenAI Pro API",
    description="AI-powered Industrial Maintenance Copilot backend",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(equipment.router)
app.include_router(alarms.router)
app.include_router(documents.router)
app.include_router(telemetry.router)
app.include_router(reports.router)
app.include_router(notifications.router)


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
