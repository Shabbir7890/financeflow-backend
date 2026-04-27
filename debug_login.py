"""
Debug Login Issues Script
Run this to diagnose what's causing "invalid credentials" errors
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib
import secrets

# Connect to database
conn = psycopg2.connect(
    host='aws-1-ap-northeast-1.pooler.supabase.com',
    port=5432,
    dbname='postgres',
    user='postgres.fdczlxrtmmpjxbpzpxmh',
    password='iZnogGpvC2OEgr8f',
    cursor_factory=RealDictCursor
)
cur = conn.cursor()

print("=" * 60)
print("🔍 FINANCEFLOW LOGIN DEBUG")
print("=" * 60)

# Check if any users exist
print("\n1️⃣ Checking users in database...")
cur.execute("SELECT COUNT(*) as count FROM users")
user_count = cur.fetchone()['count']
print(f"   Total users: {user_count}")

if user_count == 0:
    print("   ❌ NO USERS FOUND! Please run seed_data.py first")
    conn.close()
    exit(1)

# Show all users
print("\n2️⃣ Users in database:")
cur.execute("SELECT id, email, full_name, password_hash, password_salt FROM users")
users = cur.fetchall()

for user in users:
    print(f"\n   📧 Email: {user['email']}")
    print(f"   👤 Name: {user['full_name']}")
    print(f"   🔐 Password Hash: {user['password_hash'][:20]}..." if user['password_hash'] else "   🔐 Password Hash: NULL")
    print(f"   🧂 Salt: {user['password_salt'][:20]}..." if user['password_salt'] else "   🧂 Salt: NULL")
    
    if not user['password_hash'] or not user['password_salt']:
        print("   ⚠️  WARNING: Hash or Salt is NULL!")

# Test password verification
print("\n3️⃣ Testing password verification logic...")

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return hashed.hex(), salt

def verify_password(password, hashed, salt):
    check_hash, _ = hash_password(password, salt)
    return check_hash == hashed

# Test with first user
test_user = users[0]
test_password = "password123"

print(f"\n   Testing: {test_user['email']} with password '{test_password}'")

if not test_user['password_hash'] or not test_user['password_salt']:
    print("   ❌ Cannot verify - hash or salt is NULL in database!")
else:
    is_valid = verify_password(test_password, test_user['password_hash'], test_user['password_salt'])
    if is_valid:
        print(f"   ✅ Password verification PASSED!")
    else:
        print(f"   ❌ Password verification FAILED!")
        print(f"\n   Stored hash: {test_user['password_hash'][:40]}...")
        test_hash, _ = hash_password(test_password, test_user['password_salt'])
        print(f"   Computed hash: {test_hash[:40]}...")
        print(f"\n   🐛 Hashes don't match - there's a problem with the hashing logic!")

# Test the actual authentication endpoint
print("\n4️⃣ Testing actual authentication logic...")
try:
    import sys
    sys.path.insert(0, '/path/to/financeflow/backend')
    from app.database import execute_query_one
    from app.routers.auth import verify_password as auth_verify
    
    db_user = execute_query_one(
        "SELECT id, email, full_name, password_hash, password_salt FROM users WHERE email = %s",
        (test_user['email'],)
    )
    
    if db_user:
        print(f"   ✅ User found in database via app connection")
        result = auth_verify(test_password, db_user['password_hash'], db_user['password_salt'])
        if result:
            print(f"   ✅ Auth verification PASSED!")
        else:
            print(f"   ❌ Auth verification FAILED!")
    else:
        print(f"   ❌ User not found via app connection")
except Exception as e:
    print(f"   ⚠️  Could not test via app connection: {str(e)[:100]}")

conn.close()

print("\n" + "=" * 60)
print("Debug complete!")
print("=" * 60)
