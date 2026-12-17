import asyncio
import json
import time

from collections import deque

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.websocket.auth import authenticate_websocket
from app.websocket.manager import manager
from app.websocket.schemas import EventEnvelope, PingData
from app.services.presence_event_service import publish_presence_event



from app.services.presence_service import (
    register_user_connection,
    register_admin_connection,
    refresh_user_connection,
    refresh_admin_connection,
    unregister_user_connection,
    unregister_admin_connection,
    are_admins_online,
    get_online_user_ids,
)


router = APIRouter()

MAX_FRAME_SIZE = 4096

RATE_LIMIT_EVENTS = 30
RATE_LIMIT_WINDOW = 10


class ConnectionRateLimiter:

    def __init__(self):
        self.events = deque()

    def allow(self) -> bool:
        now = time.monotonic()

        while self.events and now - self.events[0] > RATE_LIMIT_WINDOW:
            self.events.popleft()

        if len(self.events) >= RATE_LIMIT_EVENTS:
            return False

        self.events.append(now)
        return True


def valid_origin(websocket: WebSocket) -> bool:
    origin = websocket.headers.get("origin")

    return (
        origin is not None
        and origin in settings.allowed_origins
    )


async def close_at_token_expiry(
    websocket: WebSocket,
    expires_at: int,
):
    delay = max(0, expires_at - int(time.time()))

    await asyncio.sleep(delay)

    await websocket.close(code=4401, reason="Access token expired")


# 

async def handle_connection(
    websocket: WebSocket,
    principal,
    is_admin: bool,
):
    await websocket.accept()

    connection_id = None
    expiry_task = None
    manager_connected = False

    try:
        if is_admin:
            connection_id, became_online = await register_admin_connection()
            await manager.connect_admin(websocket)

            if became_online:
                manager_connected = True
                await publish_presence_event(
                    "presence:online",
                    {
                        "entity": "admin",
                    },
                )
            
        else:
            connection_id, became_online = await register_user_connection(
                principal.user_id
            )
            await manager.connect_user(principal.user_id, websocket)

            if became_online:
                manager_connected = True
                await publish_presence_event(
                    "presence:online",
                    {
                        "entity": "user",
                        "user_id": principal.user_id,
                    },
                )
               
        

        await websocket.send_json({
            "event": "connection:ready",
            "data": {
                "user_id": principal.user_id,
                "role": "admin" if is_admin else "user",
            },
        })
        if is_admin:
            online_user_ids = await get_online_user_ids()

            await websocket.send_json({
                "event": "presence:snapshot",
                "data": {
                    "online_user_ids": online_user_ids,
                },
            })

        else:
            admins_online = await are_admins_online()

            await websocket.send_json({
                "event": "presence:snapshot",
                "data": {
                    "admins_online": admins_online,
                },
            })

        expiry_task = asyncio.create_task(
            close_at_token_expiry(
                websocket,
                principal.expires_at,
            )
        )

        limiter = ConnectionRateLimiter()

        while True:
            message = await websocket.receive()

            if message["type"] == "websocket.disconnect":
                break

            raw_text = message.get("text")

            if raw_text is None:
                await websocket.close(
                    code=1003,
                    reason="Text frames only",
                )
                break

            if len(raw_text.encode("utf-8")) > MAX_FRAME_SIZE:
                await websocket.close(
                    code=1009,
                    reason="Frame too large",
                )
                break

            if not limiter.allow():
                await websocket.close(
                    code=1008,
                    reason="Rate limit exceeded",
                )
                break

            try:
                raw_event = json.loads(raw_text)
                envelope = EventEnvelope.model_validate(raw_event)
            except (json.JSONDecodeError, ValueError):
                await websocket.close(
                    code=1008,
                    reason="Invalid event payload",
                )
                break

            if envelope.event != "ping":
                continue

            try:
                PingData.model_validate(envelope.data)
            except ValueError:
                await websocket.close(
                    code=1008,
                    reason="Invalid ping payload",
                )
                break

            if is_admin:
                connection_alive = await refresh_admin_connection(
                    connection_id
                )
            else:
                connection_alive = await refresh_user_connection(
                    principal.user_id,
                    connection_id,
                )

            if not connection_alive:
                await websocket.close(
                    code=1011,
                    reason="Presence connection expired",
                )
                break

            await websocket.send_json({
                "event": "pong",
                "data": {},
            })

    except WebSocketDisconnect:
        pass

    finally:
        if expiry_task is not None:
            expiry_task.cancel()

        try:
            # if connection_id is not None:
            #     if is_admin:
            #         await unregister_admin_connection(connection_id)
            #     else:
            #         await unregister_user_connection(
            #             principal.user_id,
            #             connection_id,
            #         )
            if connection_id is not None:
                if is_admin:
                    became_offline = await unregister_admin_connection(
                        connection_id
                    )

                    if became_offline:
                        await publish_presence_event(
                            "presence:offline",
                            {
                                "entity": "admin",
                            },
                        )

                else:
                    became_offline = await unregister_user_connection(
                        principal.user_id,
                        connection_id,
                    )

                    if became_offline:
                        await publish_presence_event(
                            "presence:offline",
                            {
                                "entity": "user",
                                "user_id": principal.user_id,
                            },
                        )
        finally:
            print(
                f"[PRESENCE] Disconnecting user {principal.user_id}, "
                f"connection={connection_id}"
            )

            became_offline = await unregister_user_connection(
                principal.user_id,
                connection_id,
            )

            print(
                f"[PRESENCE] User {principal.user_id} "
                f"became_offline={became_offline}"
            )
            if manager_connected:
                if is_admin:
                    manager.disconnect_admin(websocket)
                else:
                    manager.disconnect_user(
                        principal.user_id,
                        websocket,
                    )



@router.websocket("/ws/chat")
async def user_chat_websocket(websocket: WebSocket):

    # Origin must be checked before accepting.
    if not valid_origin(websocket):
        await websocket.close(
            code=1008,
            reason="Origin not allowed",
        )
        return

    token = websocket.cookies.get("access_token")

    principal = authenticate_websocket(
        token=token,
        require_admin=False,
    )

    if principal is None:
        await websocket.accept()
        await websocket.close(
            code=4401,
            reason="Authentication required",
        )
        return

    await handle_connection(
        websocket=websocket,
        principal=principal,
        is_admin=False,
    )


@router.websocket("/ws/admin/chat")
async def admin_chat_websocket(websocket: WebSocket):

    # Origin must be checked before accepting.
    if not valid_origin(websocket):
        await websocket.close(
            code=1008,
            reason="Origin not allowed",
        )
        return

    token = websocket.cookies.get("admin_access_token")

    principal = authenticate_websocket(
        token=token,
        require_admin=True,
    )

    if principal is None:
        await websocket.accept()
        await websocket.close(
            code=4401,
            reason="Administrator authentication required",
        )
        return

    await handle_connection(
        websocket=websocket,
        principal=principal,
        is_admin=True,
    )