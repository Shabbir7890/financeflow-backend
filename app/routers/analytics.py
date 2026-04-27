from fastapi import APIRouter, Depends, Query
from app.middleware.auth import get_current_user
from app.database import execute_query, execute_query_one
from datetime import datetime
from typing import Optional

router = APIRouter()

@router.get("")
async def get_analytics(
    user=Depends(get_current_user),
    period: str = "6months",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Get detailed analytics data."""
    user_id = user["id"]
    
    # Monthly spending trend (last 12 months)
    monthly_trend = execute_query(
        """SELECT 
            TO_CHAR(expense_date, 'YYYY-MM') as month_label,
            EXTRACT(MONTH FROM expense_date)::int as month,
            EXTRACT(YEAR FROM expense_date)::int as year,
            COALESCE(SUM(amount), 0) as total,
            COUNT(*) as count
        FROM expenses
        WHERE user_id = %s AND expense_date >= CURRENT_DATE - INTERVAL '12 months'
        GROUP BY TO_CHAR(expense_date, 'YYYY-MM'), EXTRACT(MONTH FROM expense_date), EXTRACT(YEAR FROM expense_date)
        ORDER BY month_label ASC""",
        (user_id,)
    )
    
    # Category breakdown
    category_breakdown = execute_query(
        """SELECT c.name, c.color, c.icon, 
            COALESCE(SUM(e.amount), 0) as total,
            COUNT(e.id) as count
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s AND e.expense_date >= CURRENT_DATE - INTERVAL '6 months'
        GROUP BY c.name, c.color, c.icon
        ORDER BY total DESC""",
        (user_id,)
    )
    
    # Daily spending (current month)
    now = datetime.now()
    daily_spending = execute_query(
        """SELECT expense_date, COALESCE(SUM(amount), 0) as total
        FROM expenses
        WHERE user_id = %s AND EXTRACT(MONTH FROM expense_date) = %s AND EXTRACT(YEAR FROM expense_date) = %s
        GROUP BY expense_date
        ORDER BY expense_date ASC""",
        (user_id, now.month, now.year)
    )
    
    # Top merchants
    top_merchants = execute_query(
        """SELECT merchant, COALESCE(SUM(amount), 0) as total, COUNT(*) as count
        FROM expenses
        WHERE user_id = %s AND merchant IS NOT NULL AND merchant != ''
        AND expense_date >= CURRENT_DATE - INTERVAL '6 months'
        GROUP BY merchant
        ORDER BY total DESC
        LIMIT 10""",
        (user_id,)
    )
    
    # Average daily spending
    avg_daily = execute_query_one(
        """SELECT COALESCE(AVG(daily_total), 0) as avg_daily
        FROM (
            SELECT expense_date, SUM(amount) as daily_total
            FROM expenses
            WHERE user_id = %s AND expense_date >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY expense_date
        ) sub""",
        (user_id,)
    )
    
    # Income vs Expenses (for sources marked as income)
    total_income = execute_query_one(
        """SELECT COALESCE(SUM(e.amount), 0) as total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s AND c.name = 'Income'
        AND e.expense_date >= CURRENT_DATE - INTERVAL '6 months'""",
        (user_id,)
    )
    
    total_expenses = execute_query_one(
        """SELECT COALESCE(SUM(e.amount), 0) as total
        FROM expenses e
        LEFT JOIN categories c ON e.category_id = c.id
        WHERE e.user_id = %s AND (c.name IS NULL OR c.name != 'Income')
        AND e.expense_date >= CURRENT_DATE - INTERVAL '6 months'""",
        (user_id,)
    )
    
    return {
        "monthly_trend": [
            {"month_label": r["month_label"], "month": r["month"], "year": r["year"], 
             "total": float(r["total"]), "count": r["count"]}
            for r in monthly_trend
        ],
        "category_breakdown": [
            {"name": r["name"], "color": r["color"], "icon": r["icon"],
             "total": float(r["total"]), "count": r["count"]}
            for r in category_breakdown
        ],
        "daily_spending": [
            {"date": str(r["expense_date"]), "total": float(r["total"])}
            for r in daily_spending
        ],
        "top_merchants": [
            {"merchant": r["merchant"], "total": float(r["total"]), "count": r["count"]}
            for r in top_merchants
        ],
        "avg_daily_spending": float(avg_daily["avg_daily"]) if avg_daily else 0,
        "total_income": float(total_income["total"]) if total_income else 0,
        "total_expenses": float(total_expenses["total"]) if total_expenses else 0,
    }
