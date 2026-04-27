from fastapi import APIRouter, Depends, HTTPException, Query
from app.middleware.auth import get_current_user
from app.models.expense import ExpenseCreate, ExpenseUpdate
from app.database import execute_query, execute_query_one
from typing import Optional
import uuid

router = APIRouter()

@router.get("")
async def list_expenses(
    user=Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category_id: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "expense_date",
    sort_order: str = "desc",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """List expenses with pagination, filtering, and sorting."""
    offset = (page - 1) * limit
    conditions = ["e.user_id = %s"]
    params = [user["id"]]
    
    if category_id:
        conditions.append("e.category_id = %s")
        params.append(category_id)
    if search:
        conditions.append("(e.description ILIKE %s OR e.merchant ILIKE %s)")
        params.extend([f"%{search}%", f"%{search}%"])
    if start_date:
        conditions.append("e.expense_date >= %s")
        params.append(start_date)
    if end_date:
        conditions.append("e.expense_date <= %s")
        params.append(end_date)
    
    where = " AND ".join(conditions)
    
    allowed_sort = {"expense_date", "amount", "created_at", "merchant"}
    if sort_by not in allowed_sort:
        sort_by = "expense_date"
    sort_dir = "DESC" if sort_order.lower() == "desc" else "ASC"
    
    # Get total count
    count_result = execute_query_one(
        f"SELECT COUNT(*) as total FROM expenses e WHERE {where}",
        tuple(params)
    )
    total = count_result["total"] if count_result else 0
    
    # Get paginated results
    params.extend([limit, offset])
    rows = execute_query(
        f"""SELECT e.id, e.user_id, e.amount, e.description, e.merchant, 
            e.category_id, c.name as category_name, c.color as category_color, c.icon as category_icon,
            e.expense_date, e.source, e.created_at
        FROM expenses e
        LEFT JOIN categories c ON e.category_id = c.id
        WHERE {where}
        ORDER BY e.{sort_by} {sort_dir}
        LIMIT %s OFFSET %s""",
        tuple(params)
    )
    
    expenses = []
    for row in rows:
        exp = dict(row)
        exp["id"] = str(exp["id"])
        exp["user_id"] = str(exp["user_id"])
        if exp.get("category_id"):
            exp["category_id"] = str(exp["category_id"])
        exp["amount"] = float(exp["amount"])
        exp["expense_date"] = str(exp["expense_date"])
        exp["created_at"] = str(exp["created_at"]) if exp.get("created_at") else None
        expenses.append(exp)
    
    return {
        "expenses": expenses,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit
    }

@router.post("")
async def create_expense(expense: ExpenseCreate, user=Depends(get_current_user)):
    """Create a new expense."""
    expense_id = str(uuid.uuid4())
    execute_query(
        """INSERT INTO expenses (id, user_id, amount, description, merchant, category_id, expense_date, source, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())""",
        (expense_id, user["id"], expense.amount, expense.description, expense.merchant,
         expense.category_id, expense.expense_date, expense.source),
        fetch=False
    )
    return {"id": expense_id, "message": "Expense created successfully"}

@router.get("/{expense_id}")
async def get_expense(expense_id: str, user=Depends(get_current_user)):
    """Get a single expense."""
    row = execute_query_one(
        """SELECT e.*, c.name as category_name, c.color as category_color, c.icon as category_icon
        FROM expenses e LEFT JOIN categories c ON e.category_id = c.id
        WHERE e.id = %s AND e.user_id = %s""",
        (expense_id, user["id"])
    )
    if not row:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    exp = dict(row)
    exp["id"] = str(exp["id"])
    exp["user_id"] = str(exp["user_id"])
    if exp.get("category_id"):
        exp["category_id"] = str(exp["category_id"])
    exp["amount"] = float(exp["amount"])
    exp["expense_date"] = str(exp["expense_date"])
    return exp

@router.put("/{expense_id}")
async def update_expense(expense_id: str, expense: ExpenseUpdate, user=Depends(get_current_user)):
    """Update an expense."""
    existing = execute_query_one(
        "SELECT id FROM expenses WHERE id = %s AND user_id = %s",
        (expense_id, user["id"])
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    updates = []
    params = []
    if expense.amount is not None:
        updates.append("amount = %s")
        params.append(expense.amount)
    if expense.description is not None:
        updates.append("description = %s")
        params.append(expense.description)
    if expense.merchant is not None:
        updates.append("merchant = %s")
        params.append(expense.merchant)
    if expense.category_id is not None:
        updates.append("category_id = %s")
        params.append(expense.category_id)
    if expense.expense_date is not None:
        updates.append("expense_date = %s")
        params.append(expense.expense_date)
    
    if updates:
        updates.append("updated_at = NOW()")
        params.extend([expense_id, user["id"]])
        execute_query(
            f"UPDATE expenses SET {', '.join(updates)} WHERE id = %s AND user_id = %s",
            tuple(params),
            fetch=False
        )
    
    return {"message": "Expense updated successfully"}

@router.delete("/{expense_id}")
async def delete_expense(expense_id: str, user=Depends(get_current_user)):
    """Delete an expense."""
    existing = execute_query_one(
        "SELECT id FROM expenses WHERE id = %s AND user_id = %s",
        (expense_id, user["id"])
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    execute_query(
        "DELETE FROM expenses WHERE id = %s AND user_id = %s",
        (expense_id, user["id"]),
        fetch=False
    )
    return {"message": "Expense deleted successfully"}
