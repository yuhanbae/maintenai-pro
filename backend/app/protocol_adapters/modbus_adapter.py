"""
Modbus TCP adapter. Each TagMapping's `connection` config looks like:

    {
      "host": "192.168.1.50",
      "port": 502,
      "unit_id": 1,
      "register": 3040,
      "register_type": "holding",   // "holding" | "input"
      "data_type": "float32"        // "int16" | "uint16" | "float32"
    }

Polling is per-tag on `poll_interval_seconds` (default 30s); tags on the
same host:port:unit_id share one connection.
"""
import asyncio
import logging
import struct

from pymodbus.client import AsyncModbusTcpClient

from app.models.telemetry import TagMapping
from app.protocol_adapters.base import ProtocolAdapter

logger = logging.getLogger(__name__)


class ModbusTCPAdapter(ProtocolAdapter):
    async def run(self, tag_mappings: list[TagMapping]) -> None:
        by_device: dict[tuple, list[TagMapping]] = {}
        for m in tag_mappings:
            conn = m.connection
            key = (conn.get("host"), conn.get("port", 502), conn.get("unit_id", 1))
            by_device.setdefault(key, []).append(m)

        await asyncio.gather(*(self._run_device(key, mappings) for key, mappings in by_device.items()))

    async def _run_device(self, key: tuple, mappings: list[TagMapping]) -> None:
        host, port, unit_id = key
        client = AsyncModbusTcpClient(host, port=port)

        while True:
            try:
                if not client.connected:
                    await client.connect()
                    logger.info("Modbus TCP connected to %s:%s (unit %s)", host, port, unit_id)

                for mapping in mappings:
                    await self._poll_tag(client, unit_id, mapping)

            except Exception:
                logger.exception("Modbus poll cycle failed for %s:%s, retrying in 15s", host, port)
                await asyncio.sleep(15)
                continue

            await asyncio.sleep(min(m.poll_interval_seconds for m in mappings))

    async def _poll_tag(self, client: AsyncModbusTcpClient, unit_id: int, mapping: TagMapping) -> None:
        conn = mapping.connection
        register = conn["register"]
        register_type = conn.get("register_type", "holding")
        data_type = conn.get("data_type", "uint16")
        count = 2 if data_type == "float32" else 1

        if register_type == "input":
            result = await client.read_input_registers(register, count=count, slave=unit_id)
        else:
            result = await client.read_holding_registers(register, count=count, slave=unit_id)

        if result.isError():
            logger.warning("Modbus read error for tag %s at register %s", mapping.tag_name, register)
            return

        value = self._decode(result.registers, data_type)
        await self._emit(mapping, value)

    @staticmethod
    def _decode(registers: list[int], data_type: str) -> float:
        if data_type == "int16":
            raw = registers[0]
            return float(raw - 65536 if raw > 32767 else raw)
        if data_type == "float32":
            # Big-endian word order (CDAB is common on some PLCs — expose as a
            # config option here if a specific vendor needs it swapped).
            combined = (registers[0] << 16) + registers[1]
            return struct.unpack(">f", struct.pack(">I", combined))[0]
        return float(registers[0])  # uint16
