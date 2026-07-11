"""
Celery application. Task modules (document indexing, report generation,
predictive scoring, notifications) register here as they're added in
Phases 2-4; this file just wires the broker/backend so the queue is live
in Phase 1.
"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "maintenai_pro",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "recompute-health-scores-nightly": {
            "task": "app.workers.tasks.recompute_all_health_scores",
            "schedule": 6 * 60 * 60,  # every 6 hours; adjust via env/config as fleets grow
        },
    },
)


@celery_app.task(name="app.workers.ping")
def ping() -> str:
    return "pong"


# Import task modules so they register with this Celery app instance.
# Add new Phase 3/4 task modules (report generation, predictive scoring,
# notifications) here as they're built.
from app.workers.tasks import document_tasks, notification_tasks, predictive_tasks, report_tasks  # noqa: E402,F401
