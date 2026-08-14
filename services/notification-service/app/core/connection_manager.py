import uuid

from fastapi import WebSocket


class ConnectionManager:
    """Tracks which user_id is connected on which live WebSocket.

    In-memory only — this only knows about connections held by THIS
    process. Fine for a single instance of notification-service; would
    need a shared layer (e.g. Redis pub/sub) if ever running multiple
    instances behind a load balancer.
    """

    def __init__(self) -> None:
        self._connections: dict[uuid.UUID, WebSocket] = {}

    async def connect(self, user_id: uuid.UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[user_id] = websocket

    def disconnect(self, user_id: uuid.UUID) -> None:
        self._connections.pop(user_id, None)

    async def send_to_user(self, user_id: uuid.UUID, message: dict) -> bool:
        """Push a message if the user is currently connected. Returns whether it was delivered live."""
        websocket = self._connections.get(user_id)
        if websocket is None:
            return False

        await websocket.send_json(message)
        return True


manager = ConnectionManager()
