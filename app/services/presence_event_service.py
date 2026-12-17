import json

from app.core.redis import redis_client


PRESENCE_CHANNEL = "presence:events"

import json

from app.core.redis import redis_client
from app.websocket.manager import manager

async def publish_presence_event(
    event: str,
    data: dict,
) -> None:
    payload = {
        "event": event,
        "data": data,
    }

    await redis_client.publish(
        PRESENCE_CHANNEL,
        json.dumps(payload),
    )

async def listen_for_presence_events() -> None:
    pubsub = redis_client.pubsub()

    try:
        await pubsub.subscribe(PRESENCE_CHANNEL)

        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            print("REDIS PUBSUB RECEIVED:", message)
            try:
                payload = json.loads(message["data"])
            except (json.JSONDecodeError, TypeError):
                continue

            event_data = payload.get("data", {})
            entity = event_data.get("entity")

            if entity == "user":
                await manager.broadcast_presence_to_admins(payload)

            elif entity == "admin":
                await manager.broadcast_presence_to_users(payload)

    finally:
        await pubsub.unsubscribe(PRESENCE_CHANNEL)
        await pubsub.aclose()