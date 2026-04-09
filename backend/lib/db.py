# lib/db.py

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from cryptography.fernet import Fernet, InvalidToken

load_dotenv()

# -------------------------------
# 🔐 Encryption Setup
# -------------------------------
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
fernet = Fernet(ENCRYPTION_KEY) if ENCRYPTION_KEY else None

# -------------------------------
# ✅ SQL Safety Checker
# -------------------------------
PROHIBITED_KEYWORDS = [
    "insert", "update", "delete", "drop", "create", "truncate", "alter", "replace"
]

def is_safe_sql(query: str) -> bool:
    """Ensure only SELECT-like queries are allowed."""
    return not any(kw in query.lower() for kw in PROHIBITED_KEYWORDS)

# -------------------------------
# 🔄 SQL Decryption Helper
# -------------------------------
def decrypt_sql(encrypted_sql: str) -> str:
    """
    If the SQL is encrypted, decrypt it using Fernet.
    Otherwise, treat it as plain SQL.
    """
    if encrypted_sql.lower().strip().startswith("select"):
        return encrypted_sql
    if fernet:
        return fernet.decrypt(encrypted_sql.encode()).decode()
    return encrypted_sql

# -------------------------------
# 🔌 DB Connection Provider
# -------------------------------
def get_connection(engine: str = "postgres"):
    """
    Returns a psycopg2 or redshift_connector connection.
    """
    if engine == "redshift":
        import redshift_connector
        return redshift_connector.connect(
            host=os.getenv("REDSHIFT_HOST"),
            port=int(os.getenv("REDSHIFT_PORT", 5439)),
            database=os.getenv("REDSHIFT_DB"),
            user=os.getenv("REDSHIFT_USER"),
            password=os.getenv("REDSHIFT_PASSWORD")
        )
    elif engine == "postgres":
        return psycopg2.connect(
            host=os.getenv("POSTGRES_HOST"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            dbname=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )
    else:
        raise ValueError("❌ Unsupported engine type")

# -------------------------------
# 🧠 Main Query Executor
# -------------------------------
def run_sql_query(encrypted_sql: str, engine: str = "postgres"):
    """
    Run a safe SELECT-only SQL query and return results.
    """
    try:
        print("🔒 Received SQL:", encrypted_sql)
        sql = decrypt_sql(encrypted_sql)
        print("🔓 Decrypted SQL:", sql)

        if not is_safe_sql(sql):
            return {"error": "❌ Blocked unsafe SQL command."}

        conn = get_connection(engine)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SET search_path TO api_backend;")
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        conn.close()

        print("✅ SQL executed successfully")
        print("🔎 Executing SQL:", sql)
        print("📦 Rows fetched:", rows)
        print("📦 First row (if any):", rows[0] if rows else "None")
        return {"result": rows}

    except InvalidToken:
        return {"error": "❌ Invalid encryption token"}
    except Exception as e:
        return {"error": f"❌ Execution failed: {str(e)}"}

# -------------------------------
# 👤 Fetch User Info
# -------------------------------
def get_user_info(email: str):
    """
    Retrieve user department and role for access control.
    """
    query = """
        SELECT name, department, role
        FROM tabletalk.user_department_access
        WHERE email = %s
    """
    try:
        with get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, (email,))
                row = cur.fetchone()
                if row:
                    return {
                        "name": row["name"],
                        "department": row["department"],
                        "role": row["role"]
                    }
    except Exception as e:
        print("❌ Failed to fetch user info:", str(e))
    return None


def get_table_schema_mapping():
    """
    Returns a dictionary mapping table_name to schema_name
    from tabletalk.knowledge_vectors.
    """
    conn = psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT", 5432)
    )
    cur = conn.cursor()
    cur.execute("SELECT table_name, table_schema FROM tabletalk.knowledge_vectors;")
    mapping = {row[0]: row[1] for row in cur.fetchall()}
    cur.close()
    conn.close()
    return mapping