"""
OPC UA adapter. Each TagMapping's `connection` config looks like:

    {
      "endpoint_url": "opc.tcp://plc-01.plant.local:4840",
      "node_id": "ns=2;s=Channel1.Device1.Tag1",
      "username": "...",   // optional
      "password": "..."    // optional
    }

Uses `asyncua`'s subscription API for push updates rather than polling —
OPC UA servers (including most Siemens/Schneider PLC-embedded servers)
support this natively, which is both lower-latency and lighter load on the
PLC than repeated reads.
"""
import asyncio
import logging

from asyncua import Client

from app.models.telemetry import TagMapping
from app.protocol_adapters.base import ProtocolAdapter

logger = logging.getLogger(__name__)


class _SubscriptionHandler:
    def __init__(self, mapping: TagMapping, emit_fn) -> None:
        self.mapping = mapping
        self.emit_fn = emit_fn

    async def datachange_notification(self, node, val, data) -> None:
        try:
            await self.emit_fn(self.mapping, float(val))
        except (TypeError, ValueError):
            logger.warning("Non-numeric OPC UA value for tag %s: %r", self.mapping.tag_name, val)


class OPCUAAdapter(ProtocolAdapter):
    async def run(self, tag_mappings: list[TagMapping]) -> None:
        by_endpoint: dict[str, list[TagMapping]] = {}
        for m in tag_mappings:
            by_endpoint.setdefault(m.connection["endpoint_url"], []).append(m)

        await asyncio.gather(*(self._run_endpoint(url, mappings) for url, mappings in by_endpoint.items()))

    async def _run_endpoint(self, endpoint_url: str, mappings: list[TagMapping]) -> None:
        while True:
            try:
                async with Client(url=endpoint_url) as client:
                    conn = mappings[0].connection
                    if conn.get("username"):
                        client.set_user(conn["username"])
                        client.set_password(conn.get("password", ""))

                    logger.info("OPC UA connected to %s, %d tag(s)", endpoint_url, len(mappings))

                    for mapping in mappings:
                        node = client.get_node(mapping.connection["node_id"])
                        handler = _SubscriptionHandler(mapping, self._emit)
                        sub = await client.create_subscription(500, handler)
                        await sub.subscribe_data_change(node)

                    # Keep the connection alive; subscription callbacks fire independently.
                    while True:
                        await asyncio.sleep(60)

            except Exception:
                logger.exception("OPC UA connection to %s lost, retrying in 15s", endpoint_url)
                await asyncio.sleep(15)
