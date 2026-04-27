from fastapi import APIRouter, Depends
from app.middleware.auth import get_current_user
from app.models.user import UserUpdate
from app.database import execute_query, execute_query_one

router = APIRouter()

@router.get("")
async def get_profile(user=Depends(get_current_user)):
    """Get user profile."""
    return user

@router.put("")
async def update_profile(update: UserUpdate, user=Depends(get_current_user)):
    """Update user profile."""
    updates = []
    params = []
    if update.full_name is not None:
        updates.append("full_name = %s")
        params.append(update.full_name)
    if update.avatar_url is not None:
        updates.append("avatar_url = %s")
        params.append(update.avatar_url)
    if update.currency is not None:
        updates.append("currency = %s")
        params.append(update.currency)
    if updates:
        updates.append("updated_at = NOW()")
        params.append(user["id"])
        execute_query(
            f"UPDATE users SET {', '.join(updates)} WHERE id = %s",
            tuple(params), fetch=False
        )
    return {"message": "Profile updated successfully"}

@router.post("/contact")
async def submit_contact(data: dict):
    """Submit a contact form (public)."""
    return {"message": "Thank you for your message. We'll get back to you soon!"}
