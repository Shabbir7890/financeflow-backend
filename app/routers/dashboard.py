from fastapi import APIRouter, Depends
from app.middleware.auth import get_current_user
from app.database import execute_query, execute_query_one
from datetime import datetime

router = APIRouter()

@router.get("")
async def get_dashboard(user=Depends(get_current_user), month: int = None, year: int = None):
    """Get dashboard summary data."""
    if not month:
        month = datetime.now().month
    if not year:
        year = datetime.now().year
    
    # Total spending this month
    total_spent = execute_query_one(
        """SELECT COALESCE(SUM(amount), 0) as total FROM expenses 
        WHERE user_id = %s AND EXTRACT(MONTH FROM expense_date) = %s AND EXTRACT(YEAR FROM expense_date) = %s""",
        (user["id"], month, year)
    )
    
    # Total budget
    total_budget = execute_query_one(
        "SELECT COALESCE(SUM(amount), 0) as total FROM budgets WHERE user_id = %s AND month = %s AND year = %s",
        (user["id"], month, year)
    )
    
    # Transaction count
    tx_count = execute_query_one(
        """SELECT COUNT(*) as total FROM expenses 
        WHERE user_id = %s AND EXTRACT(MONTH FROM expense_date) = %s AND EXTRACT(YEAR FROM expense_date) = %s""",
        (user["id"], month, year)
    )
    
    # Spending by category
    category_spending = execute_query(
        """SELECT c.name, c.color, c.icon, COALESCE(SUM(e.amount), 0) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s AND EXTRACT(MONTH FROM e.expense_date) = %s AND EXTRACT(YEAR FROM e.expense_date) = %s
        GROUP BY c.name, c.color, c.icon
        ORDER BY total DESC""",
        (user["id"], month, year)
    )
    
    # 6-month trend
    trend_data = execute_query(
        """SELECT 
            EXTRACT(MONTH FROM expense_date)::int as month,
            EXTRACT(YEAR FROM expense_date)::int as year,
            COALESCE(SUM(amount), 0) as total
        FROM expenses
        WHERE user_id = %s AND expense_date >= (CURRENT_DATE - INTERVAL '6 months')
        GROUP BY EXTRACT(MONTH FROM expense_date), EXTRACT(YEAR FROM expense_date)
        ORDER BY year ASC, month ASC""",
        (user["id"],)
    )
    
    # 6-month budget trend
    budget_trend = execute_query(
        """SELECT month, year, COALESCE(SUM(amount), 0) as total
        FROM budgets
        WHERE user_id = %s AND (year > %s OR (year = %s AND month >= %s))
        GROUP BY month, year
        ORDER BY year ASC, month ASC""",
        (user["id"], year - 1, year - 1, month)
    )
    
    # Recent transactions
    recent = execute_query(
        """SELECT e.id, e.amount, e.description, e.merchant, e.expense_date, 
            c.name as category_name, c.color as category_color, c.icon as category_icon
        FROM expenses e
        LEFT JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s
        ORDER BY e.expense_date DESC, e.created_at DESC
        LIMIT 5""",
        (user["id"],)
    )
    
    spent = float(total_spent["total"]) if total_spent else 0
    budget = float(total_budget["total"]) if total_budget else 0
    
    return {
        "total_spent": spent,
        "total_budget": budget,
        "remaining": budget - spent,
        "budget_percentage": (spent / budget * 100) if budget > 0 else 0,
        "transaction_count": tx_count["total"] if tx_count else 0,
        "month": month,
        "year": year,
        "category_spending": [
            {"name": r["name"], "color": r["color"], "icon": r["icon"], "total": float(r["total"])}
            for r in category_spending
        ],
        "spending_trend": [
            {"month": r["month"], "year": r["year"], "total": float(r["total"])}
            for r in trend_data
        ],
        "budget_trend": [
            {"month": r["month"], "year": r["year"], "total": float(r["total"])}
            for r in budget_trend
        ],
        "recent_transactions": [
            {
                "id": str(r["id"]),
                "amount": float(r["amount"]),
                "description": r["description"],
                "merchant": r["merchant"],
                "expense_date": str(r["expense_date"]),
                "category_name": r["category_name"],
                "category_color": r["category_color"],
                "category_icon": r.get("category_icon")
            }
            for r in recent
        ]
    }
