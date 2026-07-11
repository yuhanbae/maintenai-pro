"""
Base interface every protocol adapter implements. Each adapter's job is
narrow and mechanical: connect to a device/broker using a `TagMapping`'s
`connection` config, read/subscribe to the configured tag, apply
scale/offset, and hand the normalized value to `on_reading`. Adapters never
touch the database directly — `run.py` owns persistence — so an adapter can
be unit-tested by asserting what it passes to `on_reading` without a live DB.

This intentionally stays out of the FastAPI request path (see README
architecture note): protocol I/O runs in the standalone `protocol_gateway`
service so a flaky PLC connection can never slow down or crash the API.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Awaitable, Callable

from app.models.telemetry import TagMapping


@dataclass
class NormalizedReading:
    equipment_id: str
    tag_name: str
    value: float
    unit: str | None
    recorded_at: datetime


OnReadingCallback = Callable[[NormalizedReading], Awaitable[None]]


class ProtocolAdapter(ABC):
    """One instance per protocol; handles every TagMapping for that protocol."""

    def __init__(self, on_reading: OnReadingCallback) -> None:
        self.on_reading = on_reading

    @abstractmethod
    async def run(self, tag_mappings: list[TagMapping]) -> None:
        """Long-running: connect, poll/subscribe, and call `_emit` per reading. Should not return until cancelled."""
        ...

    async def _emit(self, mapping: TagMapping, raw_value: float) -> None:
        value = raw_value * mapping.scale + mapping.offset
        await self.on_reading(
            NormalizedReading(
                equipment_id=str(mapping.equipment_id),
                tag_name=mapping.tag_name,
                value=value,
                unit=mapping.unit,
                recorded_at=datetime.now(timezone.utc),
            )
        )
