from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CSVUploadResponse(BaseModel):
    id: str
    filename: str
    total_rows: int
    processed_rows: int
    status: str
    created_at: Optional[datetime] = None
