from collections import defaultdict
from datetime import datetime, timedelta
from typing import List

def detect_subscriptions(expenses: List[dict]) -> List[dict]:
    """Detect recurring charges from expense history."""
    merchant_groups = defaultdict(list)
    
    for exp in expenses:
        merchant = exp.get("merchant", "").strip()
        if merchant:
            merchant_groups[merchant].append({
                "amount": float(exp["amount"]),
                "date": str(exp["expense_date"]) if isinstance(exp["expense_date"], datetime) else exp["expense_date"]
            })
    
    subscriptions = []
    for merchant, transactions in merchant_groups.items():
        if len(transactions) < 2:
            continue
        
        amounts = [t["amount"] for t in transactions]
        avg_amount = sum(amounts) / len(amounts)
        
        # Check amount consistency (within 20%)
        consistent = all(abs(a - avg_amount) / avg_amount < 0.2 for a in amounts)
        if not consistent:
            continue
        
        # Check frequency
        dates = sorted([t["date"] for t in transactions])
        if len(dates) >= 2:
            intervals = []
            for i in range(1, len(dates)):
                d1 = datetime.strptime(dates[i-1], "%Y-%m-%d") if isinstance(dates[i-1], str) else dates[i-1]
                d2 = datetime.strptime(dates[i], "%Y-%m-%d") if isinstance(dates[i], str) else dates[i]
                intervals.append((d2 - d1).days)
            
            avg_interval = sum(intervals) / len(intervals)
            
            if 25 <= avg_interval <= 35:
                frequency = "monthly"
            elif 5 <= avg_interval <= 9:
                frequency = "weekly"
            elif 350 <= avg_interval <= 380:
                frequency = "annual"
            else:
                continue
            
            last_date = max(dates)
            if isinstance(last_date, str):
                last_date = datetime.strptime(last_date, "%Y-%m-%d")
            
            if frequency == "monthly":
                next_date = last_date + timedelta(days=30)
            elif frequency == "weekly":
                next_date = last_date + timedelta(days=7)
            else:
                next_date = last_date + timedelta(days=365)
            
            subscriptions.append({
                "name": merchant,
                "amount": round(avg_amount, 2),
                "frequency": frequency,
                "next_billing_date": str(next_date.date()) if isinstance(next_date, datetime) else str(next_date),
                "occurrences": len(transactions)
            })
    
    return sorted(subscriptions, key=lambda x: x["amount"], reverse=True)
