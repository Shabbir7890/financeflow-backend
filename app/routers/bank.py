from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.database import execute_query, execute_query_one
from app.models.bank_account import BankConnectRequest, BankDisconnectRequest
from app.services.bank_service import get_mock_transactions
import uuid
from datetime import datetime

router = APIRouter()

AVAILABLE_BANKS = [
    {"name": "HSBC", "color": "#DB0011", "logo": "H"},
    {"name": "Barclays", "color": "#00AEEF", "logo": "B"},
    {"name": "Lloyds", "color": "#006A4D", "logo": "L"},
    {"name": "NatWest", "color": "#6B2C91", "logo": "N"},
    {"name": "Santander", "color": "#EC0000", "logo": "S"},
    {"name": "Nationwide", "color": "#003DA5", "logo": "N"},
    {"name": "Monzo", "color": "#FF5A5F", "logo": "M"},
    {"name": "Revolut", "color": "#0066FF", "logo": "R"},
]

@router.get("")
async def list_banks(user=Depends(get_current_user)):
    """List available banks with connection status."""
    connected = execute_query(
        "SELECT bank_name, id, status, last_synced FROM bank_accounts WHERE user_id = %s",
        (user["id"],)
    )
    connected_map = {}
    for c in connected:
        connected_map[c["bank_name"]] = {
            "id": str(c["id"]),
            "status": c["status"],
            "last_synced": str(c["last_synced"]) if c["last_synced"] else None
        }
    
    banks = []
    for bank in AVAILABLE_BANKS:
        conn = connected_map.get(bank["name"])
        banks.append({
            **bank,
            "connected": conn is not None and conn["status"] == "connected",
            "account_id": conn["id"] if conn else None,
            "status": conn["status"] if conn else "disconnected",
            "last_synced": conn["last_synced"] if conn else None
        })
    
    return {"banks": banks}

@router.post("/connect")
async def connect_bank(req: BankConnectRequest, user=Depends(get_current_user)):
    """Connect a UK bank account (mock)."""
    valid_banks = [b["name"] for b in AVAILABLE_BANKS]
    if req.bank_name not in valid_banks:
        raise HTTPException(status_code=400, detail="Invalid bank name")
    
    # Check if already connected
    existing = execute_query_one(
        "SELECT id FROM bank_accounts WHERE user_id = %s AND bank_name = %s",
        (user["id"], req.bank_name)
    )
    
    if existing:
        execute_query(
            "UPDATE bank_accounts SET status = 'connected', last_synced = NOW() WHERE id = %s",
            (existing["id"],),
            fetch=False
        )
        account_id = str(existing["id"])
    else:
        account_id = str(uuid.uuid4())
        execute_query(
            """INSERT INTO bank_accounts (id, user_id, bank_name, account_type, status, last_synced, created_at)
            VALUES (%s, %s, %s, 'current', 'connected', NOW(), NOW())""",
            (account_id, user["id"], req.bank_name),
            fetch=False
        )
    
    # Import mock transactions
    mock_txns = get_mock_transactions(req.bank_name)
    categories = execute_query(
        "SELECT id, name FROM categories WHERE user_id = %s",
        (user["id"],)
    )
    cat_list = [(str(c["id"]), c["name"]) for c in categories]
    
    from app.services.csv_service import categorize_transaction
    imported = 0
    for tx in mock_txns:
        cat_id, _ = categorize_transaction(tx["merchant"], cat_list)
        expense_id = str(uuid.uuid4())
        try:
            execute_query(
                """INSERT INTO expenses (id, user_id, amount, description, merchant, category_id, expense_date, source, bank_account_id, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'bank', %s, NOW(), NOW())""",
                (expense_id, user["id"], tx["amount"], tx.get("description", ""), tx["merchant"],
                 cat_id, tx["date"], account_id),
                fetch=False
            )
            imported += 1
        except Exception:
            continue
    
    return {"message": f"{req.bank_name} connected successfully", "account_id": account_id, "transactions_imported": imported}

@router.post("/disconnect")
async def disconnect_bank(req: BankDisconnectRequest, user=Depends(get_current_user)):
    """Disconnect a bank account."""
    execute_query(
        "UPDATE bank_accounts SET status = 'disconnected' WHERE id = %s AND user_id = %s",
        (req.bank_id, user["id"]),
        fetch=False
    )
    return {"message": "Bank disconnected successfully"}

@router.post("/sync")
async def sync_bank(data: dict, user=Depends(get_current_user)):
    """Sync transactions from connected bank."""
    bank_id = data.get("bank_id")
    bank = execute_query_one(
        "SELECT id, bank_name FROM bank_accounts WHERE id = %s AND user_id = %s AND status = 'connected'",
        (bank_id, user["id"])
    )
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not connected")
    
    execute_query(
        "UPDATE bank_accounts SET last_synced = NOW() WHERE id = %s",
        (bank_id,),
        fetch=False
    )
    
    return {"message": f"Synced {bank['bank_name']} successfully"}
