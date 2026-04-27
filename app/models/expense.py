from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class ExpenseCreate(BaseModel):
    amount: float
    description: Optional[str] = None
    merchant: Optional[str] = None
    category_id: Optional[str] = None
    expense_date: date
    source: str = "manual"

class ExpenseUpdate(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = None
    merchant: Optional[str] = None
    category_id: Optional[str] = None
    expense_date: Optional[date] = None

class ExpenseResponse(BaseModel):
    id: str
    user_id: str
    amount: float
    description: Optional[str] = None
    merchant: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    category_color: Optional[str] = None
    expense_date: date
    source: str
    created_at: Optional[datetime] = None
