"""
/api/parents routes: link guardians to students and manage notification preferences.
"""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator

from sqlalchemy.orm import Session

from database.database import get_db
from database import queries
from notifications.telegram import TelegramNotifier

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/parents", tags=["parents"])


class ParentCreate(BaseModel):
    student_id: int
    name: str
    relation: str = "guardian"
    phone_number: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    preferred_channel: str = "telegram"

    @field_validator("preferred_channel")
    @classmethod
    def _valid_channel(cls, v):
        if v not in ("telegram", "whatsapp", "both"):
            raise ValueError("preferred_channel must be 'telegram', 'whatsapp', or 'both'")
        return v


class ParentOut(BaseModel):
    id: int
    student_id: int
    name: str
    relation: str
    phone_number: Optional[str]
    telegram_chat_id: Optional[str]
    preferred_channel: str

    class Config:
        from_attributes = True


@router.post("", response_model=ParentOut, status_code=201)
def add_parent(payload: ParentCreate, db: Session = Depends(get_db)):
    if not queries.get_student(db, payload.student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    parent = queries.add_parent(
        db, student_id=payload.student_id, name=payload.name, relation=payload.relation,
        phone_number=payload.phone_number, telegram_chat_id=payload.telegram_chat_id,
        preferred_channel=payload.preferred_channel,
    )
    return parent


@router.get("/student/{student_id}", response_model=List[ParentOut])
def get_parents(student_id: int, db: Session = Depends(get_db)):
    if not queries.get_student(db, student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    return queries.get_parents_for_student(db, student_id)


@router.delete("/{parent_id}", status_code=204)
def delete_parent(parent_id: int, db: Session = Depends(get_db)):
    if not queries.delete_parent(db, parent_id):
        raise HTTPException(status_code=404, detail="Parent not found")


@router.get("/telegram/pending-chats")
def pending_telegram_chats():
    """
    Onboarding helper: a parent sends any message to the Telegram bot, then an
    admin calls this endpoint to discover their chat_id and link it via POST /api/parents.
    """
    notifier = TelegramNotifier()
    updates = notifier.get_updates()
    if not updates.get("ok", updates.get("success")):
        raise HTTPException(status_code=502, detail=updates.get("error", "Could not fetch Telegram updates"))

    chats = []
    for update in updates.get("result", []):
        msg = update.get("message", {})
        chat = msg.get("chat", {})
        if chat:
            chats.append({
                "chat_id": chat.get("id"),
                "name": chat.get("first_name", "") + " " + chat.get("last_name", ""),
                "username": chat.get("username"),
            })
    return chats
