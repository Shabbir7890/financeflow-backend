from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from app.middleware.auth import get_current_user
from app.database import execute_query, execute_query_one
from app.services.csv_service import parse_csv, categorize_transaction
import uuid
import io

router = APIRouter()

@router.post("/upload")
async def upload_csv(file: UploadFile = File(...), user=Depends(get_current_user)):
    """Upload a CSV file for processing."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError:
        text = content.decode('latin-1')
    
    # Parse CSV
    parsed = parse_csv(text)
    
    if not parsed["rows"]:
        raise HTTPException(status_code=400, detail="No valid data found in CSV")
    
    # Save upload record
    upload_id = str(uuid.uuid4())
    execute_query(
        """INSERT INTO csv_uploads (id, user_id, filename, total_rows, processed_rows, status, column_mapping, created_at)
        VALUES (%s, %s, %s, %s, 0, 'pending', %s::jsonb, NOW())""",
        (upload_id, user["id"], file.filename, len(parsed["rows"]), '{}'),
        fetch=False
    )
    
    return {
        "upload_id": upload_id,
        "filename": file.filename,
        "columns": parsed["columns"],
        "total_rows": len(parsed["rows"]),
        "preview": parsed["rows"][:20],
        "status": "pending"
    }

@router.post("/preview")
async def preview_csv(data: dict, user=Depends(get_current_user)):
    """Preview CSV with column mapping and auto-categorization."""
    upload_id = data.get("upload_id")
    column_mapping = data.get("column_mapping", {})
    rows = data.get("rows", [])
    
    # Get user's categories
    categories = execute_query(
        "SELECT id, name FROM categories WHERE user_id = %s",
        (user["id"],)
    )
    cat_map = {str(c["id"]): c["name"] for c in categories}
    cat_list = [(str(c["id"]), c["name"]) for c in categories]
    
    # Auto-categorize
    processed = []
    for row in rows:
        merchant = row.get(column_mapping.get("merchant", ""), "") or row.get("description", "")
        amount = row.get(column_mapping.get("amount", ""), 0)
        date_val = row.get(column_mapping.get("date", ""), "")
        
        cat_id, cat_name = categorize_transaction(merchant, cat_list)
        
        processed.append({
            "merchant": merchant,
            "amount": amount,
            "date": date_val,
            "description": row.get(column_mapping.get("description", ""), ""),
            "category_id": cat_id,
            "category_name": cat_name,
            "original": row
        })
    
    return {"processed": processed, "total": len(processed)}

@router.post("/confirm")
async def confirm_csv_import(data: dict, user=Depends(get_current_user)):
    """Confirm and import CSV transactions."""
    upload_id = data.get("upload_id")
    transactions = data.get("transactions", [])
    
    imported = 0
    for tx in transactions:
        try:
            expense_id = str(uuid.uuid4())
            execute_query(
                """INSERT INTO expenses (id, user_id, amount, description, merchant, category_id, expense_date, source, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'csv', NOW(), NOW())""",
                (expense_id, user["id"], abs(float(tx.get("amount", 0))), 
                 tx.get("description", ""), tx.get("merchant", ""),
                 tx.get("category_id"), tx.get("date")),
                fetch=False
            )
            imported += 1
        except Exception:
            continue
    
    # Update upload record
    if upload_id:
        execute_query(
            "UPDATE csv_uploads SET processed_rows = %s, status = 'completed' WHERE id = %s",
            (imported, upload_id),
            fetch=False
        )
    
    return {"imported": imported, "total": len(transactions), "status": "completed"}
