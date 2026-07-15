import json
from collections.abc import AsyncGenerator
from typing import Any

from app.redis_client import get_redis

DEVICE_EVENTS_CHANNEL = "gridpilot:device_events"
INCIDENT_EVENTS_CHANNEL = "gridpilot:incident_events"


async def publish_event(channel: str, payload: dict[str, Any]) -> None:
    redis = get_redis()
    await redis.publish(channel, json.dumps(payload, default=str))


async def subscribe(channel: str) -> AsyncGenerator[dict[str, Any], None]:
    redis = get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(channel)
    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            yield json.loads(message["data"])
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
