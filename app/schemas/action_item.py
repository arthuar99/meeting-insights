from pydantic import BaseModel
from typing import Optional, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from app.schemas.meeting import MeetingOut

class ActionItemCreate(BaseModel):
    description: str
    assigned_to: Optional[str] = None
    deadline: Optional[str] = None
    meeting_id: int

class ActionItemUpdate(BaseModel):
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    deadline: Optional[str] = None

class MeetingSummary(BaseModel):
    id: int
    title: str
    team: Optional[str] = None
    date: datetime
    
    class Config:
        from_attributes = True

class ActionItemOut(BaseModel):
    id: int
    description: str
    assigned_to: Optional[str] = None
    deadline: Optional[str] = None
    meeting_id: int
    created_at: datetime
    
    # Include meeting details for better context
    meeting: Optional[MeetingSummary] = None
    
    class Config:
        from_attributes = True
