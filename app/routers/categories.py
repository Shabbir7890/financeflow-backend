from fastapi import APIRouter, Depends
from app.middleware.auth import get_current_user
from app.database import execute_query, execute_query_one
import uuid

router = APIRouter()

@router.get("")
async def list_categories(user=Depends(get_current_user)):
    """List all categories for a user."""
    rows = execute_query(
        "SELECT id, user_id, name, icon, color, is_default FROM categories WHERE user_id = %s ORDER BY name ASC",
        (user["id"],)
    )
    categories = []
    for row in rows:
        c = dict(row)
        c["id"] = str(c["id"])
        c["user_id"] = str(c["user_id"])
        categories.append(c)
    return {"categories": categories}

@router.post("")
async def create_category(name: str, icon: str = "📦", color: str = "#94A3B8", user=Depends(get_current_user)):
    """Create a new category."""
    cat_id = str(uuid.uuid4())
    execute_query(
        "INSERT INTO categories (id, user_id, name, icon, color, is_default) VALUES (%s, %s, %s, %s, %s, false)",
        (cat_id, user["id"], name, icon, color),
        fetch=False
    )
    return {"id": cat_id, "message": "Category created"}
