"""
Predictive maintenance scoring. This is deliberately a transparent, explainable
first-pass heuristic engine — not a trained reliability model — and every
score returns its contributing `factors` so an engineer can see exactly why
a number moved, rather than trusting a black box for safety-relevant
decisions. Swapping in a proper survival-analysis/Weibull RUL model or a
trained anomaly detector later is a drop-in replacement for `_score_*`
functions below; nothing upstream needs to change.

IMPORTANT: `remaining_useful_life_days` is a coarse heuristic derived from
the current health score, not a statistically fitted prognosis. Treat it as
a prioritization signal ("this needs attention sooner than that"), not a
maintenance-scheduling guarantee.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alarm import Alarm, AlarmSeverity
from app.models.equipment import Equipment
from app.models.telemetry import SensorReading

ALARM_LOOKBACK_DAYS = 30
TREND_LOOKBACK_DAYS = 14

_SEVERITY_PENALTY = {
    AlarmSeverity.INFO: 0.5,
    AlarmSeverity.WARNING: 2.0,
    AlarmSeverity.CRITICAL: 6.0,
    AlarmSeverity.EMERGENCY: 12.0,
}


async def compute_health_score(db: AsyncSession, equipment: Equipment) -> dict:
    alarm_penalty, alarm_count = await _score_alarm_history(db, equipment)
    volatility_penalty, tags_analyzed = await _score_sensor_volatility(db, equipment)

    raw_score = 100.0 - alarm_penalty - volatility_penalty
    health_score = max(0.0, min(100.0, raw_score))

    # Heuristic RUL: healthy equipment (90-100) is treated as "no near-term
    # concern" (capped at 365d for display purposes); below that, RUL scales
    # down roughly linearly to make the sort order useful for prioritization.
    if health_score >= 90:
        rul_days: float | None = 365.0
    elif health_score <= 5:
        rul_days = 0.0
    else:
        rul_days = round((health_score / 100) ** 1.5 * 365, 1)

    if health_score >= 80:
        recommendation = "No action needed — monitor on normal schedule."
    elif health_score >= 60:
        recommendation = "Schedule a routine inspection in the next maintenance window."
    elif health_score >= 35:
        recommendation = "Elevated risk — prioritize inspection within the next 1-2 weeks."
    else:
        recommendation = "High risk — recommend prompt inspection and review of recent alarms."

    return {
        "health_score": round(health_score, 1),
        "remaining_useful_life_days": rul_days,
        "status_recommendation": recommendation,
        "factors": {
            "alarm_penalty": round(alarm_penalty, 1),
            "alarm_count_30d": alarm_count,
            "sensor_volatility_penalty": round(volatility_penalty, 1),
            "sensor_tags_analyzed": tags_analyzed,
            "lookback_days": ALARM_LOOKBACK_DAYS,
        },
        "computed_at": datetime.now(timezone.utc),
    }


async def _score_alarm_history(db: AsyncSession, equipment: Equipment) -> tuple[float, int]:
    since = datetime.now(timezone.utc) - timedelta(days=ALARM_LOOKBACK_DAYS)
    result = await db.execute(
        select(Alarm).where(Alarm.equipment_id == equipment.id, Alarm.created_at >= since)
    )
    alarms = result.scalars().all()
    penalty = sum(_SEVERITY_PENALTY[a.severity] for a in alarms)
    return min(penalty, 60.0), len(alarms)  # cap so alarms alone can't force score below 40


async def _score_sensor_volatility(db: AsyncSession, equipment: Equipment) -> tuple[float, int]:
    """
    Flags tags whose most recent reading deviates sharply (z-score) from
    their own recent baseline — a generic, sensor-agnostic proxy for
    "something changed" without needing per-sensor thresholds configured
    up front. Tags with too few readings to establish a baseline are skipped.
    """
    since = datetime.now(timezone.utc) - timedelta(days=TREND_LOOKBACK_DAYS)
    result = await db.execute(
        select(SensorReading)
        .where(SensorReading.equipment_id == equipment.id, SensorReading.recorded_at >= since)
        .order_by(SensorReading.tag_name, SensorReading.recorded_at)
    )
    readings = result.scalars().all()

    by_tag: dict[str, list[float]] = {}
    for r in readings:
        by_tag.setdefault(r.tag_name, []).append(r.value)

    total_penalty = 0.0
    tags_analyzed = 0
    for tag, values in by_tag.items():
        if len(values) < 5:
            continue
        tags_analyzed += 1
        baseline = values[:-1]
        latest = values[-1]
        mean = sum(baseline) / len(baseline)
        variance = sum((v - mean) ** 2 for v in baseline) / len(baseline)
        stddev = variance**0.5
        if stddev == 0:
            continue
        z = abs(latest - mean) / stddev
        # Beyond ~2 std devs starts contributing penalty, scaling up to 15 pts/tag
        if z > 2:
            total_penalty += min((z - 2) * 5, 15)

    return min(total_penalty, 40.0), tags_analyzed
