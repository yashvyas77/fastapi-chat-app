# 💬 Real-time Chat App

A real-time chat application built with FastAPI, WebSockets, and PostgreSQL.

## Features
- JWT Authentication
- Multiple chat rooms
- Real-time messaging with WebSockets
- Chat history saved to PostgreSQL
- Jinja2 frontend UI

## Tech Stack
- FastAPI
- WebSockets
- PostgreSQL + SQLAlchemy + Alembic
- JWT Auth (python-jose)
- Jinja2 Templates
- Passlib + Bcrypt

## Setup

1. Clone the repo
   git clone https://github.com/yashvyas77/fastapi-chat-app.git
   cd fastapi-chat-app

2. Create virtual environment
   python -m venv venv
   venv\Scripts\activate

3. Install dependencies
   pip install -r requirements.txt

4. Create .env file
   Copy .env.example to .env and fill in your values

5. Run migrations
   alembic upgrade head

6. Start the app
   uvicorn main:app --reload