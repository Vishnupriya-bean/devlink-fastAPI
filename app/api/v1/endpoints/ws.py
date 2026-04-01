from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session
from collections import defaultdict
import json
from app.core.dependencies import CurrentUser, get_session
from app.models.models import Link
import logging

logger = logging.getLogger("devlink.ws")

router = APIRouter()

# WebSockets
_profile_viewers = defaultdict(list)

@router.websocket("/profile/{user_id}/viewers")
async def profile_viewer_ws(websocket: WebSocket, user_id: int, session: Annotated[Session, Depends(get_session)]):
    await websocket.accept()
    _profile_viewers[user_id].append(websocket)
    try:
        # Broadcast current count
        await broadcast_viewer_count(user_id)
        while True:
            await websocket.receive_text()  # Keep connection alive
    except WebSocketDisconnect:
        _profile_viewers[user_id].remove(websocket)
        await broadcast_viewer_count(user_id)

async def broadcast_viewer_count(user_id: int):
    count = len(_profile_viewers[user_id])
    message = json.dumps({"viewers": count})
    for ws in _profile_viewers[user_id]:
        try:
            await ws.send_text(message)
        except:
            pass