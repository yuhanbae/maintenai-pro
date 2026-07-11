from app.models.alarm import AlarmSeverity
from app.services.predictive_maintenance import _SEVERITY_PENALTY


def test_severity_penalties_are_monotonic():
    order = [AlarmSeverity.INFO, AlarmSeverity.WARNING, AlarmSeverity.CRITICAL, AlarmSeverity.EMERGENCY]
    penalties = [_SEVERITY_PENALTY[s] for s in order]
    assert penalties == sorted(penalties), "Higher severities must penalize health score more"


def test_severity_penalty_values_are_positive():
    assert all(p > 0 for p in _SEVERITY_PENALTY.values())
