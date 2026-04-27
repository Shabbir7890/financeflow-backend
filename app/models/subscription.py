from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class SubscriptionCreate(BaseModel):
    name: str
    amount: float
    frequency: str = "monthly"
    next_billing_date: Optional[date] = None
    category_id: Optional[str] = None

class SubscriptionUpdate(BaseModel):
    name: Optional[str] = None
    amount: Optional[float] = None
    frequency: Optional[str] = None
    next_billing_date: Optional[date] = None
    status: Optional[str] = None

class SubscriptionResponse(BaseModel):
    id: str
    user_id: str
    name: str
    amount: float
    frequency: str
    next_billing_date: Optional[date] = None
    category_id: Optional[str] = None
    status: str = "active"
    detected_from: str = "manual"
    annual_cost: float = 0.0
    created_at: Optional[datetime] = None
