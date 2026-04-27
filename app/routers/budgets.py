from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.models.budget import BudgetCreate, BudgetUpdate
from app.database import execute_query, execute_query_one
import uuid

router = APIRouter()

@router.get("")
async def list_budgets(user=Depends(get_current_user), month: int = None, year: int = None):
    """List budgets for a month/year."""
    from datetime import datetime
    if not month:
        month = datetime.now().month
    if not year:
        year = datetime.now().year
    
    rows = execute_query(
        """SELECT b.id, b.user_id, b.category_id, c.name as category_name, c.color as category_color,
            c.icon as category_icon, b.amount, b.period, b.month, b.year, b.created_at,
            COALESCE(
                (SELECT SUM(e.amount) FROM expenses e 
                 WHERE e.user_id = b.user_id 
                 AND (b.category_id IS NULL OR e.category_id = b.category_id)
                 AND EXTRACT(MONTH FROM e.expense_date) = b.month
                 AND EXTRACT(YEAR FROM e.expense_date) = b.year), 0
            ) as spent
        FROM budgets b
        LEFT JOIN categories c ON b.category_id = c.id
        WHERE b.user_id = %s AND b.month = %s AND b.year = %s
        ORDER BY b.created_at ASC""",
        (user["id"], month, year)
    )
    
    budgets = []
    for row in rows:
        b = dict(row)
        b["id"] = str(b["id"])
        b["user_id"] = str(b["user_id"])
        if b.get("category_id"):
            b["category_id"] = str(b["category_id"])
        b["amount"] = float(b["amount"])
        b["spent"] = float(b["spent"])
        budgets.append(b)
    
    return {"budgets": budgets}

@router.post("")
async def create_budget(budget: BudgetCreate, user=Depends(get_current_user)):
    """Create or update a budget for a category/month."""
    # Check if budget exists for this category/month
    existing = execute_query_one(
        """SELECT id FROM budgets WHERE user_id = %s AND month = %s AND year = %s 
        AND (category_id = %s OR (category_id IS NULL AND %s IS NULL))""",
        (user["id"], budget.month, budget.year, budget.category_id, budget.category_id)
    )
    
    if existing:
        execute_query(
            "UPDATE budgets SET amount = %s, period = %s WHERE id = %s",
            (budget.amount, budget.period, existing["id"]),
            fetch=False
        )
        return {"id": str(existing["id"]), "message": "Budget updated"}
    
    budget_id = str(uuid.uuid4())
    execute_query(
        """INSERT INTO budgets (id, user_id, category_id, amount, period, month, year, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())""",
        (budget_id, user["id"], budget.category_id, budget.amount, budget.period, budget.month, budget.year),
        fetch=False
    )
    return {"id": budget_id, "message": "Budget created"}

@router.put("/{budget_id}")
async def update_budget(budget_id: str, budget: BudgetUpdate, user=Depends(get_current_user)):
    """Update a budget."""
    existing = execute_query_one(
        "SELECT id FROM budgets WHERE id = %s AND user_id = %s",
        (budget_id, user["id"])
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Budget not found")
    
    updates = []
    params = []
    if budget.amount is not None:
        updates.append("amount = %s")
        params.append(budget.amount)
    if budget.period is not None:
        updates.append("period = %s")
        params.append(budget.period)
    
    if updates:
        params.extend([budget_id, user["id"]])
        execute_query(
            f"UPDATE budgets SET {', '.join(updates)} WHERE id = %s AND user_id = %s",
            tuple(params),
            fetch=False
        )
    return {"message": "Budget updated"}

@router.delete("/{budget_id}")
async def delete_budget(budget_id: str, user=Depends(get_current_user)):
    """Delete a budget."""
    execute_query(
        "DELETE FROM budgets WHERE id = %s AND user_id = %s",
        (budget_id, user["id"]),
        fetch=False
    )
    return {"message": "Budget deleted"}

@router.get("/overview")
async def budget_overview(user=Depends(get_current_user), month: int = None, year: int = None):
    """Get budget overview with spending progress."""
    from datetime import datetime
    if not month:
        month = datetime.now().month
    if not year:
        year = datetime.now().year
    
    # Get total budget
    total_budget = execute_query_one(
        "SELECT COALESCE(SUM(amount), 0) as total FROM budgets WHERE user_id = %s AND month = %s AND year = %s",
        (user["id"], month, year)
    )
    
    # Get total spending
    total_spent = execute_query_one(
        """SELECT COALESCE(SUM(amount), 0) as total FROM expenses 
        WHERE user_id = %s AND EXTRACT(MONTH FROM expense_date) = %s AND EXTRACT(YEAR FROM expense_date) = %s""",
        (user["id"], month, year)
    )
    
    budget_amt = float(total_budget["total"]) if total_budget else 0
    spent_amt = float(total_spent["total"]) if total_spent else 0
    
    return {
        "month": month,
        "year": year,
        "total_budget": budget_amt,
        "total_spent": spent_amt,
        "remaining": budget_amt - spent_amt,
        "percentage_used": (spent_amt / budget_amt * 100) if budget_amt > 0 else 0
    }
