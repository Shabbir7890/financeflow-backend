from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.models.subscription import SubscriptionCreate, SubscriptionUpdate
from app.database import execute_query, execute_query_one
from app.services.subscription_detector import detect_subscriptions
import uuid

router = APIRouter()

@router.get("")
async def list_subscriptions(user=Depends(get_current_user)):
    """List all subscriptions."""
    rows = execute_query(
        """SELECT s.id, s.user_id, s.name, s.amount, s.frequency, s.next_billing_date,
            s.category_id, s.status, s.detected_from, s.created_at
        FROM subscriptions s
        WHERE s.user_id = %s AND s.status = 'active'
        ORDER BY s.amount DESC""",
        (user["id"],)
    )
    
    subs = []
    monthly_total = 0
    for row in rows:
        s = dict(row)
        s["id"] = str(s["id"])
        s["user_id"] = str(s["user_id"])
        s["amount"] = float(s["amount"])
        if s.get("category_id"):
            s["category_id"] = str(s["category_id"])
        s["next_billing_date"] = str(s["next_billing_date"]) if s.get("next_billing_date") else None
        
        # Calculate annual cost
        if s["frequency"] == "monthly":
            s["annual_cost"] = round(s["amount"] * 12, 2)
            monthly_total += s["amount"]
        elif s["frequency"] == "annual":
            s["annual_cost"] = s["amount"]
            monthly_total += round(s["amount"] / 12, 2)
        elif s["frequency"] == "weekly":
            s["annual_cost"] = round(s["amount"] * 52, 2)
            monthly_total += round(s["amount"] * 4.33, 2)
        else:
            s["annual_cost"] = s["amount"]
            monthly_total += s["amount"]
        
        subs.append(s)
    
    annual_total = sum(s["annual_cost"] for s in subs)
    
    return {
        "subscriptions": subs,
        "monthly_total": round(monthly_total, 2),
        "annual_total": round(annual_total, 2),
        "active_count": len(subs)
    }

@router.post("")
async def create_subscription(sub: SubscriptionCreate, user=Depends(get_current_user)):
    """Create a subscription manually."""
    sub_id = str(uuid.uuid4())
    execute_query(
        """INSERT INTO subscriptions (id, user_id, name, amount, frequency, next_billing_date, category_id, status, detected_from, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'active', 'manual', NOW())""",
        (sub_id, user["id"], sub.name, sub.amount, sub.frequency, sub.next_billing_date, sub.category_id),
        fetch=False
    )
    return {"id": sub_id, "message": "Subscription created"}

@router.post("/scan")
async def scan_subscriptions(user=Depends(get_current_user)):
    """Scan expenses for recurring charges and create subscriptions."""
    expenses = execute_query(
        """SELECT merchant, amount, expense_date FROM expenses 
        WHERE user_id = %s AND expense_date >= CURRENT_DATE - INTERVAL '6 months'
        ORDER BY merchant, expense_date""",
        (user["id"],)
    )
    
    detected = detect_subscriptions([dict(e) for e in expenses])
    
    created = 0
    for sub in detected:
        # Check if subscription already exists
        existing = execute_query_one(
            "SELECT id FROM subscriptions WHERE user_id = %s AND name = %s AND status = 'active'",
            (user["id"], sub["name"])
        )
        if not existing:
            sub_id = str(uuid.uuid4())
            execute_query(
                """INSERT INTO subscriptions (id, user_id, name, amount, frequency, next_billing_date, status, detected_from, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, 'active', 'auto', NOW())""",
                (sub_id, user["id"], sub["name"], sub["amount"], sub["frequency"], sub.get("next_billing_date")),
                fetch=False
            )
            created += 1
    
    return {"detected": len(detected), "created": created, "message": f"Found {len(detected)} recurring charges, created {created} new subscriptions"}

@router.put("/{sub_id}")
async def update_subscription(sub_id: str, sub: SubscriptionUpdate, user=Depends(get_current_user)):
    """Update a subscription."""
    updates = []
    params = []
    if sub.name is not None:
        updates.append("name = %s")
        params.append(sub.name)
    if sub.amount is not None:
        updates.append("amount = %s")
        params.append(sub.amount)
    if sub.frequency is not None:
        updates.append("frequency = %s")
        params.append(sub.frequency)
    if sub.status is not None:
        updates.append("status = %s")
        params.append(sub.status)
    if sub.next_billing_date is not None:
        updates.append("next_billing_date = %s")
        params.append(sub.next_billing_date)
    
    if updates:
        params.extend([sub_id, user["id"]])
        execute_query(
            f"UPDATE subscriptions SET {', '.join(updates)} WHERE id = %s AND user_id = %s",
            tuple(params),
            fetch=False
        )
    return {"message": "Subscription updated"}

@router.delete("/{sub_id}")
async def delete_subscription(sub_id: str, user=Depends(get_current_user)):
    """Delete a subscription."""
    execute_query(
        "DELETE FROM subscriptions WHERE id = %s AND user_id = %s",
        (sub_id, user["id"]),
        fetch=False
    )
    return {"message": "Subscription deleted"}
