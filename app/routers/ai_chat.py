from fastapi import APIRouter, Depends, Request, HTTPException
from app.middleware.auth import get_current_user
from app.models.chat import ChatMessage
from app.database import execute_query, execute_query_one
from app.services.gemini_service import get_ai_response
from slowapi import Limiter
from slowapi.util import get_remote_address
import uuid
from datetime import datetime

limiter = Limiter(key_func=get_remote_address)
router = APIRouter()

@router.post("/chat")
@limiter.limit("20/hour")
async def chat(request: Request, msg: ChatMessage, user=Depends(get_current_user)):
    """Send a message to the AI financial assistant."""
    user_id = user["id"]
    now = datetime.now()
    
    spending = execute_query_one(
        """SELECT COALESCE(SUM(amount), 0) as total FROM expenses 
        WHERE user_id = %s AND EXTRACT(MONTH FROM expense_date) = %s AND EXTRACT(YEAR FROM expense_date) = %s""",
        (user_id, now.month, now.year)
    )
    budget = execute_query_one(
        "SELECT COALESCE(SUM(amount), 0) as total FROM budgets WHERE user_id = %s AND month = %s AND year = %s",
        (user_id, now.month, now.year)
    )
    cat_spending = execute_query(
        """SELECT c.name, COALESCE(SUM(e.amount), 0) as total
        FROM expenses e JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s AND EXTRACT(MONTH FROM e.expense_date) = %s AND EXTRACT(YEAR FROM e.expense_date) = %s
        GROUP BY c.name ORDER BY total DESC LIMIT 5""",
        (user_id, now.month, now.year)
    )
    recent = execute_query(
        """SELECT e.amount, e.merchant, e.expense_date, c.name as category
        FROM expenses e LEFT JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s ORDER BY e.expense_date DESC LIMIT 10""",
        (user_id,)
    )
    history = execute_query(
        "SELECT role, message FROM ai_chat_history WHERE user_id = %s ORDER BY created_at DESC LIMIT 10",
        (user_id,)
    )
    history = list(reversed(history))
    
    context = {
        "monthly_spending": float(spending["total"]) if spending else 0,
        "monthly_budget": float(budget["total"]) if budget else 0,
        "top_categories": [{"name": c["name"], "total": float(c["total"])} for c in cat_spending],
        "recent_transactions": [
            {"amount": float(r["amount"]), "merchant": r["merchant"], 
             "date": str(r["expense_date"]), "category": r.get("category", "Uncategorized")}
            for r in recent
        ],
        "currency": user.get("currency", "GBP")
    }
    
    ai_response = await get_ai_response(msg.message, context, history)
    
    user_msg_id = str(uuid.uuid4())
    ai_msg_id = str(uuid.uuid4())
    execute_query(
        "INSERT INTO ai_chat_history (id, user_id, role, message, created_at) VALUES (%s, %s, 'user', %s, NOW())",
        (user_msg_id, user_id, msg.message), fetch=False
    )
    execute_query(
        "INSERT INTO ai_chat_history (id, user_id, role, message, created_at) VALUES (%s, %s, 'assistant', %s, NOW())",
        (ai_msg_id, user_id, ai_response), fetch=False
    )
    return {"role": "assistant", "message": ai_response}

@router.get("/history")
async def get_chat_history(user=Depends(get_current_user)):
    """Get chat history."""
    rows = execute_query(
        "SELECT id, role, message, created_at FROM ai_chat_history WHERE user_id = %s ORDER BY created_at ASC LIMIT 50",
        (user["id"],)
    )
    return {"messages": [{"id": str(r["id"]), "role": r["role"], "message": r["message"], 
             "created_at": str(r["created_at"]) if r.get("created_at") else None} for r in rows]}
