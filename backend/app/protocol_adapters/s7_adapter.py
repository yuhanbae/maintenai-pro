"""
Siemens S7 adapter (S7-300/400/1200/1500 via the S7comm protocol), using
python-snap7.

IMPORTANT — this adapter has a real system dependency the others don't:
python-snap7 wraps the native `libsnap7` C library, which is NOT pulled in
by `pip install python-snap7` alone. Before this adapter will actually
connect to a PLC, `libsnap7.so` must be present in the container — see the
Dockerfile note in `docs/INSTALL.md`'s "Protocol adapters" section for the
apt/build steps. Until that's done, this adapter will raise ImportError on
startup, which `run.py` catches and logs rather than crashing the whole
gateway (so MQTT/Modbus/OPC UA tags keep flowing even if S7 isn't set up yet).

Each TagMapping's `connection` config looks like:

    {
      "ip": "192.168.1.10",
      "rack": 0,
      "slot": 1,
      "db_number": 10,
      "start_byte": 0,
      "data_type": "real"   // "real" (float32) | "int" (int16) | "bool"
    }
"""
import asyncio
import logging
import struct

from app.models.telemetry import TagMapping
from app.protocol_adapters.base import ProtocolAdapter

logger = logging.getLogger(__name__)


class S7Adapter(ProtocolAdapter):
    async def run(self, tag_mappings: list[TagMapping]) -> None:
        try:
            import snap7
        except ImportError:
            logger.error(
                "python-snap7's native libsnap7 is not installed in this container — "
                "S7 tags will not be polled. See docs/INSTALL.md 'Protocol adapters'."
            )
            return

        by_device: dict[tuple, list[TagMapping]] = {}
        for m in tag_mappings:
            conn = m.connection
            key = (conn["ip"], conn.get("rack", 0), conn.get("slot", 1))
            by_device.setdefault(key, []).append(m)

        await asyncio.gather(*(self._run_device(snap7, key, mappings) for key, mappings in by_device.items()))

    async def _run_device(self, snap7, key: tuple, mappings: list[TagMapping]) -> None:
        ip, rack, slot = key
        loop = asyncio.get_running_loop()
        client = snap7.client.Client()

        while True:
            try:
                if not client.get_connected():
                    await loop.run_in_executor(None, client.connect, ip, rack, slot)
                    logger.info("S7 connected to %s (rack %s, slot %s)", ip, rack, slot)

                for mapping in mappings:
                    value = await loop.run_in_executor(None, self._read_tag, client, mapping)
                    if value is not None:
                        await self._emit(mapping, value)

            except Exception:
                logger.exception("S7 poll cycle failed for %s, retrying in 15s", ip)
                await asyncio.sleep(15)
                continue

            await asyncio.sleep(min(m.poll_interval_seconds for m in mappings))

    @staticmethod
    def _read_tag(client, mapping: TagMapping) -> float | None:
        conn = mapping.connection
        db_number = conn["db_number"]
        start = conn.get("start_byte", 0)
        data_type = conn.get("data_type", "real")
        size = {"real": 4, "int": 2, "bool": 1}[data_type]

        raw = client.db_read(db_number, start, size)
        if data_type == "real":
            return struct.unpack(">f", raw)[0]
        if data_type == "int":
            return float(struct.unpack(">h", raw)[0])
        return float(raw[0] & 0x01)
