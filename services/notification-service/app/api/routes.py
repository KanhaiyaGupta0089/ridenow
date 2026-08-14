import uuid

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.connection_manager import manager
from app.core.database import get_db
from app.core.security import verify_token
from app.repository.notification_repository import get_notifications_for_user
from app.schemas.notification import NotificationResponse

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str):
    user_id = verify_token(token)
    if user_id is None:
        await websocket.close(code=4401)  # custom close code: unauthorized
        return

    await manager.connect(user_id, websocket)
    try:
        while True:
            # We don't expect the client to send anything meaningful —
            # this just keeps the connection open and detects disconnects.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(user_id)


@router.get("/notifications/{user_id}", response_model=list[NotificationResponse])
async def list_notifications(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await get_notifications_for_user(db, user_id)
