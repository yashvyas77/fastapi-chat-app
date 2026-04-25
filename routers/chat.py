from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import Room, Message, User
from auth import get_current_user
from jose import JWTError, jwt
from dotenv import load_dotenv
import jinja2
import os
import json
from datetime import datetime

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

router = APIRouter(prefix="/chat", tags=["chat"])
templates = Jinja2Templates(env=jinja2.Environment(
    loader=jinja2.FileSystemLoader("templates"),
    auto_reload=True,
    cache_size=0  # ← disables cache entirely
))

# ─── Connection Manager ──────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active_connections = {}  # room_id -> list of websockets

    async def connect(self, websocket: WebSocket, room_id: int):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)

    def disconnect(self, websocket: WebSocket, room_id: int):
        if room_id in self.active_connections:
            self.active_connections[room_id].remove(websocket)

    async def broadcast(self, message: dict, room_id: int):
        if room_id in self.active_connections:
            for connection in self.active_connections[room_id]:
                await connection.send_text(json.dumps(message))


manager = ConnectionManager()


# ─── Chat Page ───────────────────────────────────────────────
@router.get("/{room_id}", response_class=HTMLResponse)
def chat_page(
    room_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    # Load last 50 messages
    messages = (
        db.query(Message)
        .filter(Message.room_id == room_id)
        .order_by(Message.created_at.asc())
        .limit(50)
        .all()
    )

    # Pass token to template for WebSocket auth
    token = request.cookies.get("access_token")

    return templates.TemplateResponse(request=request, name="chat.html", context={
        "room": room,
        "messages": messages,
        "user": current_user,
        "token": token
    })


# ─── WebSocket Endpoint ──────────────────────────────────────
@router.websocket("/ws/{room_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: int,
    token: str,
    db: Session = Depends(get_db)
):
    # Authenticate user from token
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            await websocket.close(code=1008)
            return

        user = db.query(User).filter(User.username == username).first()
        if not user:
            await websocket.close(code=1008)
            return

    except JWTError:
        await websocket.close(code=1008)
        return

    # Connect to room
    await manager.connect(websocket, room_id)

    # Broadcast join message
    await manager.broadcast({
        "username": "System",
        "content": f"{username} joined the room 👋",
        "time": datetime.now().strftime("%H:%M")
    }, room_id)

    try:
        while True:
            data = await websocket.receive_text()
            body = json.loads(data)
            content = body.get("content", "").strip()

            if not content:
                continue

            # Save message to DB
            message = Message(
                content=content,
                user_id=user.id,
                room_id=room_id
            )
            db.add(message)
            db.commit()

            # Broadcast to all in room
            await manager.broadcast({
                "username": username,
                "content": content,
                "time": datetime.now().strftime("%H:%M")
            }, room_id)

    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id)
        await manager.broadcast({
            "username": "System",
            "content": f"{username} left the room 👋",
            "time": datetime.now().strftime("%H:%M")
        }, room_id)
