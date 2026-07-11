"""
Entrypoint for the standalone `protocol_gateway` service (see
docker-compose.yml, opt-in via `docker compose --profile protocols up`).

Loads every active TagMapping from the database, groups them by protocol,
and starts one adapter per protocol. Each adapter's readings flow into
`_write_reading`, which persists straight to Postgres via the same
SensorReading model the REST ingestion endpoint uses — this process talks
to the database directly rather than looping back through the HTTP API,
since it's part of the same codebase and avoids an unnecessary network hop
for what can be high-frequency writes.

Run standalone for local testing:
    python -m app.protocol_adapters.run
"""
import asyncio
import logging

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.telemetry import Protocol, SensorReading, TagMapping
from app.protocol_adapters.base import NormalizedReading, ProtocolAdapter
from app.protocol_adapters.mqtt_adapter import MQTTAdapter
from app.protocol_adapters.opcua_adapter import OPCUAAdapter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("protocol_gateway")

_ADAPTER_CLASSES: dict[Protocol, type[ProtocolAdapter]] = {
    Protocol.MQTT: MQTTAdapter,
    Protocol.OPC_UA: OPCUAAdapter,
}
# Modbus and S7 are imported lazily inside main() — pymodbus/snap7 pull in
# extra native/optional dependencies that shouldn't block MQTT/OPC UA-only
# deployments from starting cleanly if those packages aren't installed.


async def _write_reading(reading: NormalizedReading) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(TagMapping.org_id, TagMapping.protocol).where(
                TagMapping.equipment_id == reading.equipment_id, TagMapping.tag_name == reading.tag_name
            )
        )
        row = result.first()
        if not row:
            logger.warning("Reading for unknown mapping: equipment=%s tag=%s", reading.equipment_id, reading.tag_name)
            return
        org_id, protocol = row

        db.add(
            SensorReading(
                org_id=org_id,
                equipment_id=reading.equipment_id,
                tag_name=reading.tag_name,
                value=reading.value,
                unit=reading.unit,
                protocol=protocol,
                recorded_at=reading.recorded_at,
            )
        )
        await db.commit()


async def _load_active_mappings() -> dict[Protocol, list[TagMapping]]:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(TagMapping).where(TagMapping.is_active.is_(True)))
        mappings = result.scalars().all()

    by_protocol: dict[Protocol, list[TagMapping]] = {}
    for m in mappings:
        by_protocol.setdefault(m.protocol, []).append(m)
    return by_protocol


async def main() -> None:
    by_protocol = await _load_active_mappings()
    if not by_protocol:
        logger.info("No active tag mappings found — protocol gateway has nothing to poll. Idling.")
        while True:
            await asyncio.sleep(3600)

    classes = dict(_ADAPTER_CLASSES)
    if Protocol.MODBUS_TCP in by_protocol:
        from app.protocol_adapters.modbus_adapter import ModbusTCPAdapter

        classes[Protocol.MODBUS_TCP] = ModbusTCPAdapter
    if Protocol.S7 in by_protocol:
        from app.protocol_adapters.s7_adapter import S7Adapter

        classes[Protocol.S7] = S7Adapter

    tasks = []
    for protocol, mappings in by_protocol.items():
        adapter_cls = classes.get(protocol)
        if not adapter_cls:
            logger.warning("No adapter implemented for protocol %s — %d tag(s) skipped", protocol, len(mappings))
            continue
        logger.info("Starting %s adapter for %d tag(s)", protocol.value, len(mappings))
        adapter = adapter_cls(_write_reading)
        tasks.append(adapter.run(mappings))

    if tasks:
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
