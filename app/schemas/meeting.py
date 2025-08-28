from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MeetingCreate(BaseModel):
    title: str
    team: Optional[str] = None

class MeetingOut(BaseModel):
    id: int
    title: str
    team: Optional[str]
    date: datetime

    class Config:
        from_attributes = True
