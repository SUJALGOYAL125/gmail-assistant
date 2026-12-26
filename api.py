import os
from contextlib import asynccontextmanager
from threading import Lock

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

import drafts
import process
from database import Draft, Email, Job, create_tables, engine
from gmail_auth import get_gmail_service
from send import send_draft

load_dotenv()
API_KEY = os.environ["ASSISTANT_KEY"]
SYNC_MINUTES = 10

key_header = APIKeyHeader(name="X-Assistant-Key", auto_error=False)
busy = Lock()


def check_key(key: str = Depends(key_header)):
    if key != API_KEY:
        raise HTTPException(401, "Missing or wrong key.")


def run_once(task):
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "Another task is already running.")
    try:
        task()
    finally:
        busy.release()


def auto_sync():
    try:
        run_once(process.main)
    except HTTPException:
        print("Auto sync skipped: another task is running.")


@asynccontextmanager
async def lifespan(app):
    scheduler = BackgroundScheduler()
    scheduler.add_job(auto_sync, "interval", minutes=SYNC_MINUTES)
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="AI Email Assistant",
    dependencies=[Depends(check_key)],
    lifespan=lifespan,
)
create_tables()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class DraftEdit(BaseModel):
    body: str = Field(min_length=1)


def fetch_all(model):
    with Session(engine) as session:
        rows = session.scalars(select(model)).all()
        return [
            {column.name: getattr(row, column.name) for column in model.__table__.columns}
            for row in rows
        ]


def get_draft(session, message_id, allowed):
    draft = session.get(Draft, message_id)
    if draft is None:
        raise HTTPException(404, "Draft not found.")
    if draft.status not in allowed:
        raise HTTPException(409, f"Not allowed: draft is {draft.status}.")
    return draft


@app.post("/sync")
def sync():
    run_once(process.main)
    return {"status": "done"}


@app.post("/drafts/generate")
def generate_drafts():
    run_once(drafts.main)
    return {"status": "done"}


@app.get("/emails")
def get_emails():
    return fetch_all(Email)


@app.get("/jobs")
def get_jobs():
    return fetch_all(Job)


@app.get("/drafts")
def get_drafts():
    return fetch_all(Draft)


@app.put("/drafts/{message_id}")
def edit_draft(message_id: str, edit: DraftEdit):
    with Session(engine) as session:
        draft = get_draft(session, message_id, ["pending", "approved"])
        draft.body = edit.body
        draft.status = "pending"
        session.commit()
    return {"status": "pending"}


@app.post("/drafts/{message_id}/approve")
def approve_draft(message_id: str):
    with Session(engine) as session:
        draft = get_draft(session, message_id, ["pending"])
        draft.status = "approved"
        session.commit()
    return {"status": "approved"}


@app.post("/drafts/{message_id}/reject")
def reject_draft(message_id: str):
    with Session(engine) as session:
        draft = get_draft(session, message_id, ["pending", "approved"])
        draft.status = "rejected"
        session.commit()
    return {"status": "rejected"}


@app.post("/drafts/{message_id}/send")
def send(message_id: str):
    def task():
        with Session(engine) as session:
            draft = get_draft(session, message_id, ["approved"])
            send_draft(get_gmail_service(), session, draft)

    run_once(task)
    return {"status": "sent"}