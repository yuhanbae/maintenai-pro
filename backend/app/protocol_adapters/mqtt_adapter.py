"""
MQTT adapter. Each TagMapping's `connection` config looks like:

    {
      "broker_host": "mqtt.plant.local",
      "broker_port": 1883,
      "topic": "dajal-bts/site-12/vibration",
      "value_path": "value",          // optional: dotted key if payload is JSON, e.g. "data.value"
      "username": "...",              // optional
      "password": "..."               // optional
    }

One MQTT client connection is shared per unique (broker_host, broker_port,
username) tuple across all tag mappings that use it, so ten tags on one
broker don't open ten connections.
"""
import asyncio
import json
import logging

import aiomqtt

from app.models.telemetry import TagMapping
from app.protocol_adapters.base import ProtocolAdapter

logger = logging.getLogger(__name__)


class MQTTAdapter(ProtocolAdapter):
    async def run(self, tag_mappings: list[TagMapping]) -> None:
        by_broker: dict[tuple, list[TagMapping]] = {}
        for m in tag_mappings:
            conn = m.connection
            key = (conn.get("broker_host"), conn.get("broker_port", 1883), conn.get("username"))
            by_broker.setdefault(key, []).append(m)

        await asyncio.gather(*(self._run_broker(key, mappings) for key, mappings in by_broker.items()))

    async def _run_broker(self, key: tuple, mappings: list[TagMapping]) -> None:
        host, port, username = key
        password = mappings[0].connection.get("password")
        topic_map = {m.connection["topic"]: m for m in mappings}

        while True:  # reconnect loop — plant networks drop connections; adapters must not die permanently
            try:
                async with aiomqtt.Client(hostname=host, port=port, username=username, password=password) as client:
                    for topic in topic_map:
                        await client.subscribe(topic)
                    logger.info("MQTT connected to %s:%s, %d topic(s)", host, port, len(topic_map))

                    async for message in client.messages:
                        mapping = topic_map.get(str(message.topic))
                        if not mapping:
                            continue
                        value = self._parse_value(message.payload, mapping.connection.get("value_path"))
                        if value is not None:
                            await self._emit(mapping, value)
            except Exception:
                logger.exception("MQTT connection to %s:%s lost, retrying in 10s", host, port)
                await asyncio.sleep(10)

    @staticmethod
    def _parse_value(payload: bytes, value_path: str | None) -> float | None:
        try:
            text = payload.decode("utf-8")
            if value_path is None:
                return float(text)
            data = json.loads(text)
            for key in value_path.split("."):
                data = data[key]
            return float(data)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            logger.warning("Could not parse MQTT payload as a numeric reading: %r", payload[:200])
            return None
