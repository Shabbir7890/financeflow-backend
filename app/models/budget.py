from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class BudgetCreate(BaseModel):
    category_id: Optional[str] = None
    amount: float
    period: str = "monthly"
    month: int
    year: int

class BudgetUpdate(BaseModel):
    amount: Optional[float] = None
    period: Optional[str] = None

class BudgetResponse(BaseModel):
    id: str
    user_id: str
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    amount: float
    spent: float = 0.0
    period: str
    month: int
    year: int
    created_at: Optional[datetime] = None
