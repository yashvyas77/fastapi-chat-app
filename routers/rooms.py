from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import Room, User
from auth import get_current_user
import jinja2

router = APIRouter(prefix="/rooms", tags=["rooms"])
templates = Jinja2Templates(env=jinja2.Environment(
    loader=jinja2.FileSystemLoader("templates"),
    auto_reload=True,
    cache_size=0  # ← disables cache entirely
))


@router.get("/", response_class=HTMLResponse)
def get_rooms(request: Request, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rooms = db.query(Room).all()
    return templates.TemplateResponse(request=request, name="rooms.html", context={"rooms": rooms, "user": current_user})


@router.post("/create")
def create_room(
    name: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    room = Room(name=name, description=description)
    db.add(room)
    db.commit()
    return RedirectResponse(url="/rooms/", status_code=302)