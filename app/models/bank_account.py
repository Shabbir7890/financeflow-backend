from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class BankAccountResponse(BaseModel):
    id: str
    user_id: str
    bank_name: str
    account_type: Optional[str] = None
    status: str = "disconnected"
    last_synced: Optional[datetime] = None

class BankConnectRequest(BaseModel):
    bank_name: str

class BankDisconnectRequest(BaseModel):
    bank_id: str
