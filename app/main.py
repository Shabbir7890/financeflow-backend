from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.config import settings
from app.routers import auth, expenses, budgets, categories, csv_handler, bank, subscriptions, analytics, ai_chat, profile, dashboard

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="FinanceFlow API",
    description="Personal Finance Budgeting & Expense Tracking API",
    version="1.0.0"
)

# Rate limiter state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://localhost:3000", "https://financeflowai.netlify.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(expenses.router, prefix="/api/expenses", tags=["Expenses"])
app.include_router(budgets.router, prefix="/api/budgets", tags=["Budgets"])
app.include_router(categories.router, prefix="/api/categories", tags=["Categories"])
app.include_router(csv_handler.router, prefix="/api/csv", tags=["CSV"])
app.include_router(bank.router, prefix="/api/banks", tags=["Banks"])
app.include_router(subscriptions.router, prefix="/api/subscriptions", tags=["Subscriptions"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(ai_chat.router, prefix="/api/ai", tags=["AI Chat"])
app.include_router(profile.router, prefix="/api/profile", tags=["Profile"])

@app.get("/")
async def root():
    return {"message": "FinanceFlow API v1.0.0", "status": "running"}

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/api/debug/db")
async def debug_db():
    """Test database connection and show config (for debugging only)."""
    import traceback
    try:
        from app.database import execute_query_one
        result = execute_query_one("SELECT COUNT(*) as user_count FROM users")
        return {
            "status": "connected",
            "user_count": result["user_count"] if result else 0,
            "db_host": settings.SUPABASE_DB_HOST[:20] + "..." if settings.SUPABASE_DB_HOST else "NOT SET",
            "db_user": settings.SUPABASE_DB_USER[:15] + "..." if settings.SUPABASE_DB_USER else "NOT SET",
            "db_name": settings.SUPABASE_DB_NAME or "NOT SET",
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "db_host": settings.SUPABASE_DB_HOST or "NOT SET",
            "db_user": settings.SUPABASE_DB_USER or "NOT SET",
            "db_name": settings.SUPABASE_DB_NAME or "NOT SET",
            "db_password_set": bool(settings.SUPABASE_DB_PASSWORD),
        }

