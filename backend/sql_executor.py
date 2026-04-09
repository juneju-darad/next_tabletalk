# sql_executor.py

import os
import psycopg2
from psycopg2.extras import RealDictRow
from dotenv import load_dotenv
from access_control import log_query, extract_tables_from_sql
from lib.db import run_sql_query as db_run_sql_query, is_safe_sql

load_dotenv()

# --------------------------------------
# 🔌 Get DB connection for Redshift or PostgreSQL
# --------------------------------------
def get_connection(engine_type: str):
    if engine_type == 'redshift':
        return psycopg2.connect(
            host=os.getenv("REDSHIFT_HOST"),
            port=os.getenv("REDSHIFT_PORT", "5439"),
            dbname=os.getenv("REDSHIFT_DB"),
            user=os.getenv("REDSHIFT_USER"),
            password=os.getenv("REDSHIFT_PASSWORD")
        )
    elif engine_type == 'postgres':
        return psycopg2.connect(
            host=os.getenv("POSTGRES_HOST"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            dbname=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )
    else:
        raise ValueError(f"Unsupported engine_type: {engine_type}")

# --------------------------------------
# 🧠 Main SQL Executor (PLAIN TEXT ONLY)
# --------------------------------------
def execute_sql(user_email, department, encrypted_sql, engine_type):
    try:
        print("✅ Reached execute_sql")
        print("🟡 Input SQL:", encrypted_sql)

        # 🔓 No decryption applied — using raw SQL input
        sql = encrypted_sql
        print("🔍 Running SQL:", sql)

        if not is_safe_sql(sql):
            return {"error": "❌ Blocked unsafe SQL command."}

        # 🌐 Connect to correct DB
        conn = get_connection(engine_type)
        cursor = conn.cursor()

        # ▶️ Execute the query
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        # 📦 Format results
        result = [dict(row) if isinstance(row, RealDictRow) else dict(zip(columns, row)) for row in rows]
        preview_table = [columns] + rows[:10]

        # 🔒 Cleanup
        cursor.close()
        conn.close()

        print("✅ sql_executor.py --> SQL executed successfully ")


        return {
            "result": result,
            "preview_table": preview_table,
            "columns": columns
        }

    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return {"error": str(e)}


# --------------------------------------
# ⚠️ DEPRECATED: Use run_sql_query from lib/db.py instead
# --------------------------------------
def run_sql_postgres(sql: str):
    return db_run_sql_query(sql, engine="postgres")