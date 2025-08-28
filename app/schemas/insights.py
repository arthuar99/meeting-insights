from pydantic import BaseModel
from typing import List

class ActionItem(BaseModel):
    id: int | None = None
    description: str
    assigned_to: str | None = None
    deadline: str | None = None

class InsightsOut(BaseModel):
    summary: str | None
    sentiment: str | None
    action_items: List[ActionItem] = []

class AnalyzeRequest(BaseModel):
    text: str
