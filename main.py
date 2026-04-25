from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from routers import auth, rooms, chat
from database import engine
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(chat.router)


@app.get("/")
def root():
    return RedirectResponse(url="/auth/login")