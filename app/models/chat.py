from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ChatMessage(BaseModel):
    message: str
    page: Optional[str] = None

class ChatResponse(BaseModel):
    id: Optional[str] = None
    role: str
    message: str
    created_at: Optional[datetime] = None
