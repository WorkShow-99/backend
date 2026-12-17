
import asyncio
import logging

from app.services.presence_service import (
    user_connections_key,
    admin_connections_key,
    _cleanup_stale_connections_with_status,
)
from app.services.presence_event_service import publish_presence_event
from app.core.redis import redis_client


logger = logging.getLogger(__name__)

SWEEP_INTERVAL = 15


async def sweep_presence_once():
    # Check all user presence sets.
    async for key in redis_client.scan_iter(
        match="presence:user:*",
        count=100,
    ):
        try:
            user_id = int(key.split(":")[-1])
        except ValueError:
            continue

        removed, became_offline = (
            await _cleanup_stale_connections_with_status(key)
        )

        if became_offline:
            await publish_presence_event(
                "presence:offline",
                {
                    "entity": "user",
                    "user_id": user_id,
                },
            )

    # Check the shared admin presence set.
    _, admins_became_offline = (
        await _cleanup_stale_connections_with_status(
            admin_connections_key()
        )
    )

    if admins_became_offline:
        await publish_presence_event(
            "presence:offline",
            {"entity": "admin"},
        )


async def presence_sweeper():
    while True:
        try:
            await sweep_presence_once()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Presence sweeper failed")

        await asyncio.sleep(SWEEP_INTERVAL)
