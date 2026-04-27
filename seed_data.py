"""
FinanceFlow Seed Data Script
Creates 6 test users with 20+ transactions each, budgets, subscriptions, and bank accounts.
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
import hashlib
import secrets
import random
from datetime import datetime, timedelta, date

# Database connection
conn = psycopg2.connect(
    host='aws-1-ap-northeast-1.pooler.supabase.com',
    port=5432,
    dbname='postgres',
    user='postgres.fdczlxrtmmpjxbpzpxmh',
    password='iZnogGpvC2OEgr8f'
)
cur = conn.cursor(cursor_factory=RealDictCursor)

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return hashed.hex(), salt

def uid():
    return str(uuid.uuid4())

# Default categories
DEFAULT_CATEGORIES = [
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

# UK merchants by category
MERCHANTS = {
    "Food & Dining": [
        ("Tesco", 25, 85), ("Sainsbury's", 20, 70), ("Deliveroo", 12, 35),
        ("Greggs", 3, 8), ("Nandos", 15, 30), ("Costa Coffee", 3, 7),
        ("Pret A Manger", 5, 12), ("McDonald's", 4, 12), ("Uber Eats", 15, 40),
        ("Aldi", 20, 60), ("Waitrose", 30, 90), ("Just Eat", 12, 30),
    ],
    "Shopping": [
        ("Amazon", 10, 120), ("ASOS", 20, 80), ("Primark", 15, 50),
        ("John Lewis", 30, 150), ("Argos", 15, 80), ("Boots", 5, 30),
        ("Next", 20, 70), ("Currys", 30, 200), ("H&M", 15, 45),
    ],
    "Transportation": [
        ("TfL", 3, 10), ("Uber", 8, 25), ("Shell Fuel", 40, 70),
        ("BP Fuel", 40, 65), ("National Rail", 15, 50), ("Bolt", 6, 20),
    ],
    "Entertainment": [
        ("Netflix", 12.99, 12.99), ("Spotify", 9.99, 9.99), ("Disney+", 7.99, 7.99),
        ("Cinema Odeon", 10, 18), ("Steam", 5, 40), ("Apple Music", 10.99, 10.99),
    ],
    "Bills & Utilities": [
        ("EDF Energy", 75, 120), ("British Gas", 60, 100), ("Thames Water", 35, 55),
        ("Vodafone", 25, 40), ("EE Mobile", 25, 45), ("Sky TV", 40, 60),
        ("BT Broadband", 30, 50), ("Council Tax", 120, 180), ("Virgin Media", 35, 55),
    ],
    "Healthcare": [
        ("Boots Pharmacy", 5, 25), ("Specsavers", 20, 100), ("Dentist", 50, 80),
    ],
    "Travel": [
        ("Booking.com", 80, 300), ("Ryanair", 30, 150), ("easyJet", 40, 180),
        ("Airbnb", 60, 200),
    ],
    "Education": [
        ("Udemy", 10, 15), ("Coursera", 30, 50), ("WHSmith Books", 8, 20),
    ],
    "Income": [
        ("Salary", 2500, 4500), ("Freelance Client", 300, 1200), ("Refund", 10, 50),
    ],
}

# Users to create
USERS = [
    {"name": "James Wilson", "email": "james@example.com", "password": "password123"},
    {"name": "Sophie Turner", "email": "sophie@example.com", "password": "password123"},
    {"name": "Mohammed Ali", "email": "mohammed@example.com", "password": "password123"},
    {"name": "Emily Chen", "email": "emily@example.com", "password": "password123"},
    {"name": "Oliver Brown", "email": "oliver@example.com", "password": "password123"},
    {"name": "Priya Sharma", "email": "priya@example.com", "password": "password123"},
]

print("🚀 Starting FinanceFlow seed data creation...")

# Clear existing data
print("🗑️  Clearing existing data...")
cur.execute("DELETE FROM ai_chat_history")
cur.execute("DELETE FROM csv_uploads")
cur.execute("DELETE FROM subscriptions")
cur.execute("DELETE FROM bank_accounts")
cur.execute("DELETE FROM expenses")
cur.execute("DELETE FROM budgets")
cur.execute("DELETE FROM categories")
cur.execute("DELETE FROM users")
conn.commit()

for user_data in USERS:
    print(f"\n👤 Creating user: {user_data['name']} ({user_data['email']})")
    user_id = uid()
    pw_hash, pw_salt = hash_password(user_data["password"])
    
    cur.execute(
        """INSERT INTO users (id, email, full_name, password_hash, password_salt, currency, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, 'GBP', NOW(), NOW())""",
        (user_id, user_data["email"], user_data["name"], pw_hash, pw_salt)
    )
    
    # Create categories
    cat_ids = {}
    for name, icon, color in DEFAULT_CATEGORIES:
        cat_id = uid()
        cur.execute(
            "INSERT INTO categories (id, user_id, name, icon, color, is_default) VALUES (%s, %s, %s, %s, %s, true)",
            (cat_id, user_id, name, icon, color)
        )
        cat_ids[name] = cat_id
    
    # Create 25-40 expenses over the last 6 months
    num_expenses = random.randint(25, 40)
    print(f"   📝 Creating {num_expenses} expenses...")
    today = date.today()
    
    for _ in range(num_expenses):
        category_name = random.choice(list(MERCHANTS.keys()))
        merchant_data = random.choice(MERCHANTS[category_name])
        merchant_name = merchant_data[0]
        amount = round(random.uniform(merchant_data[1], merchant_data[2]), 2)
        days_ago = random.randint(0, 180)
        exp_date = today - timedelta(days=days_ago)
        
        cur.execute(
            """INSERT INTO expenses (id, user_id, amount, description, merchant, category_id, expense_date, source, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())""",
            (uid(), user_id, amount, f"Payment to {merchant_name}", merchant_name,
             cat_ids[category_name], exp_date,
             random.choice(["manual", "manual", "manual", "csv", "bank"]))
        )
    
    # Add recurring subscription-like expenses (same merchant, monthly)
    subscription_merchants = [
        ("Netflix", 12.99, "Entertainment"),
        ("Spotify", 9.99, "Entertainment"),
        ("EDF Energy", random.uniform(75, 120), "Bills & Utilities"),
        ("Vodafone", random.uniform(25, 40), "Bills & Utilities"),
    ]
    
    for merch, amt, cat in subscription_merchants:
        for m in range(6):
            exp_date = today - timedelta(days=m * 30 + random.randint(0, 2))
            cur.execute(
                """INSERT INTO expenses (id, user_id, amount, description, merchant, category_id, expense_date, source, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'bank', NOW(), NOW())""",
                (uid(), user_id, round(amt, 2), f"Monthly payment - {merch}", merch,
                 cat_ids[cat], exp_date)
            )
    
    # Create monthly budgets for current and last 5 months
    print(f"   💰 Creating budgets...")
    for m_offset in range(6):
        budget_month_date = today - timedelta(days=m_offset * 30)
        b_month = budget_month_date.month
        b_year = budget_month_date.year
        
        # Overall budget
        cur.execute(
            "INSERT INTO budgets (id, user_id, category_id, amount, period, month, year, created_at) VALUES (%s, %s, NULL, %s, 'monthly', %s, %s, NOW())",
            (uid(), user_id, random.uniform(1500, 3000), b_month, b_year)
        )
        
        # Category budgets (for current month)
        if m_offset == 0:
            budget_amounts = {
                "Food & Dining": random.uniform(300, 500),
                "Shopping": random.uniform(150, 300),
                "Transportation": random.uniform(80, 200),
                "Entertainment": random.uniform(50, 100),
                "Bills & Utilities": random.uniform(400, 700),
            }
            for cat_name, amount in budget_amounts.items():
                cur.execute(
                    "INSERT INTO budgets (id, user_id, category_id, amount, period, month, year, created_at) VALUES (%s, %s, %s, %s, 'monthly', %s, %s, NOW())",
                    (uid(), user_id, cat_ids[cat_name], round(amount, 2), b_month, b_year)
                )
    
    # Connect some banks
    print(f"   🏦 Connecting banks...")
    banks_to_connect = random.sample(["HSBC", "Barclays", "Lloyds", "NatWest", "Monzo", "Revolut"], random.randint(1, 3))
    for bank_name in banks_to_connect:
        cur.execute(
            """INSERT INTO bank_accounts (id, user_id, bank_name, account_type, status, last_synced, created_at)
            VALUES (%s, %s, %s, 'current', 'connected', NOW(), NOW())""",
            (uid(), user_id, bank_name)
        )
    
    # Create subscriptions
    print(f"   🔄 Creating subscriptions...")
    subs = [
        ("Netflix", 12.99, "monthly"),
        ("Spotify Premium", 9.99, "monthly"),
        ("Amazon Prime", 8.99, "monthly"),
        ("Disney+", 7.99, "monthly"),
        ("EDF Energy", round(random.uniform(75, 120), 2), "monthly"),
        ("Vodafone", round(random.uniform(25, 40), 2), "monthly"),
        ("Sky TV", round(random.uniform(40, 60), 2), "monthly"),
        ("Council Tax", round(random.uniform(120, 180), 2), "monthly"),
    ]
    
    user_subs = random.sample(subs, random.randint(4, 7))
    for sub_name, sub_amount, freq in user_subs:
        next_billing = today + timedelta(days=random.randint(1, 30))
        cur.execute(
            """INSERT INTO subscriptions (id, user_id, name, amount, frequency, next_billing_date, status, detected_from, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, 'active', %s, NOW())""",
            (uid(), user_id, sub_name, sub_amount, freq, next_billing,
             random.choice(["manual", "auto"]))
        )
    
    print(f"   ✅ User {user_data['name']} created successfully!")

conn.commit()

# Print summary
cur.execute("SELECT COUNT(*) as c FROM users")
user_count = cur.fetchone()["c"]
cur.execute("SELECT COUNT(*) as c FROM expenses")
expense_count = cur.fetchone()["c"]
cur.execute("SELECT COUNT(*) as c FROM budgets")
budget_count = cur.fetchone()["c"]
cur.execute("SELECT COUNT(*) as c FROM subscriptions")
sub_count = cur.fetchone()["c"]
cur.execute("SELECT COUNT(*) as c FROM bank_accounts")
bank_count = cur.fetchone()["c"]

print(f"\n{'='*50}")
print(f"🎉 SEED DATA COMPLETE!")
print(f"{'='*50}")
print(f"   👤 Users:          {user_count}")
print(f"   📝 Expenses:       {expense_count}")
print(f"   💰 Budgets:        {budget_count}")
print(f"   🔄 Subscriptions:  {sub_count}")
print(f"   🏦 Bank Accounts:  {bank_count}")
print(f"\n   Default login: james@example.com / password123")
print(f"{'='*50}")

cur.close()
conn.close()
