from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.user_connections: dict[int, set[WebSocket]] = defaultdict(set)
        self.admin_connections: set[WebSocket] = set()

    async def connect_user(
        self,
        user_id: int,
        websocket: WebSocket,
    ):
        self.user_connections[user_id].add(websocket)

    async def connect_admin(self, websocket: WebSocket):
        self.admin_connections.add(websocket)

    def disconnect_user(
        self,
        user_id: int,
        websocket: WebSocket,
    ):
        connections = self.user_connections.get(user_id)

        if not connections:
            return

        connections.discard(websocket)

        if not connections:
            self.user_connections.pop(user_id, None)

    def disconnect_admin(self, websocket: WebSocket):
        self.admin_connections.discard(websocket)

    async def send_admins(self, message: dict):
        connections = list(self.admin_connections)

        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception:
                self.disconnect_admin(websocket)
    async def send_user(
        self,
        user_id: int,
        message: dict,
    ):
        connections = list(self.user_connections.get(user_id, set()))

        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception:
                self.disconnect_user(user_id, websocket)
    async def broadcast_presence_to_admins(
        self,
        message: dict,
    ):
        await self.send_admins(message)

    async def broadcast_presence_to_users(
        self,
        message: dict,
    ):
        user_ids = list(self.user_connections.keys())

        for user_id in user_ids:
            await self.send_user(user_id, message)


manager = ConnectionManager()