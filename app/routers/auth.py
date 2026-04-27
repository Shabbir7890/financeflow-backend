from fastapi import APIRouter, HTTPException
from app.models.user import UserCreate, UserLogin, UserResponse
from app.database import execute_query, execute_query_one
from jose import jwt
from datetime import datetime, timedelta
from app.config import settings
import hashlib
import uuid
import secrets

router = APIRouter()

def hash_password(password: str, salt: str = None) -> tuple:
    """Hash password with salt."""
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return hashed.hex(), salt

def verify_password(password: str, hashed: str, salt: str) -> bool:
    """Verify password against hash."""
    check_hash, _ = hash_password(password, salt)
    return check_hash == hashed

def create_token(user_id: str, email: str) -> str:
    """Create JWT token."""
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.utcnow() + timedelta(days=7),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

@router.post("/register")
async def register(user: UserCreate):
    """Register a new user."""
    # Check if email exists
    existing = execute_query_one("SELECT id FROM users WHERE email = %s", (user.email,))
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_pw, salt = hash_password(user.password)
    
    execute_query(
        """INSERT INTO users (id, email, full_name, password_hash, password_salt, currency, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, 'GBP', NOW(), NOW())""",
        (user_id, user.email, user.full_name, hashed_pw, salt),
        fetch=False
    )
    
    # Seed default categories for the user
    default_categories = [
        ("Food & Dining", "🍕", "#FF6384"),
        ("Shopping", "🛍️", "#36A2EB"),
        ("Transportation", "🚗", "#FFCE56"),
        ("Entertainment", "🎬", "#4BC0C0"),
        ("Bills & Utilities", "💡", "#9966FF"),
        ("Healthcare", "🏥", "#FF9F40"),
        ("Education", "📚", "#C9CBCF"),
        ("Travel", "✈️", "#7C3AED"),
        ("Income", "💰", "#10B981"),
        ("Other", "📦", "#94A3B8"),
    ]
    for name, icon, color in default_categories:
        cat_id = str(uuid.uuid4())
        execute_query(
            "INSERT INTO categories (id, user_id, name, icon, color, is_default) VALUES (%s, %s, %s, %s, %s, true)",
            (cat_id, user_id, name, icon, color),
            fetch=False
        )
    
    token = create_token(user_id, user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user_id, "email": user.email, "full_name": user.full_name, "currency": "GBP"}
    }

@router.post("/login")
async def login(user: UserLogin):
    """Login user."""
    db_user = execute_query_one(
        "SELECT id, email, full_name, password_hash, password_salt, avatar_url, currency FROM users WHERE email = %s",
        (user.email,)
    )
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(user.password, db_user["password_hash"], db_user["password_salt"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_token(str(db_user["id"]), db_user["email"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(db_user["id"]),
            "email": db_user["email"],
            "full_name": db_user["full_name"],
            "avatar_url": db_user.get("avatar_url"),
            "currency": db_user.get("currency", "GBP")
        }
    }

@router.post("/logout")
async def logout():
    """Logout user (client-side token removal)."""
    return {"message": "Logged out successfully"}

@router.get("/me")
async def get_me(credentials=None):
    """Get current user from token."""
    from fastapi import Depends
    from app.middleware.auth import get_current_user
    # This is handled by the dependency injection version below
    pass

# Proper endpoint with dependency injection
from fastapi import Depends
from app.middleware.auth import get_current_user

@router.get("/user")
async def get_current_user_info(user=Depends(get_current_user)):
    """Get current authenticated user info."""
    return user
