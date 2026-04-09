# access_control.py

import os
import re
from lib.db import get_connection

TABLETALK_SCHEMA = os.getenv("TABLETALK_SCHEMA", "tabletalk")

# -------------------------------
# 📤 Extract table names from SQL
# -------------------------------
def extract_tables_from_sql(sql: str) -> list:
    pattern = r"\bFROM\s+([a-zA-Z0-9_.]+)|\bJOIN\s+([a-zA-Z0-9_.]+)"
    matches = re.findall(pattern, sql, flags=re.IGNORECASE)
    return list(set([m[0] or m[1] for m in matches]))

# -------------------------------
# ✅ Get list of allowed tables
# -------------------------------
def get_allowed_tables(department: str) -> list:
    conn = get_connection("postgres")
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT table_name
        FROM {TABLETALK_SCHEMA}.department_table_access
        WHERE department = %s
        """,
        (department,)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    allowed = [r[0] for r in rows]
    return '*' if '*' in allowed else allowed

# -------------------------------
# 🔐 Access Control Checker
# -------------------------------
def is_query_authorized(department: str, sql: str) -> bool:
    tables = extract_tables_from_sql(sql)
    allowed = get_allowed_tables(department)
    if allowed == '*':
        return True
    for t in tables:
        if t not in allowed:
            return False
    return True

# -------------------------------
# 🧾 Log all user queries
# -------------------------------
def log_query(user_email, department, sql, explanation, tables, status, notes=None):
    conn = get_connection("postgres")
    cur = conn.cursor()
    cur.execute(
        f"""
        INSERT INTO {TABLETALK_SCHEMA}.query_logs 
        (user_email, department, generated_sql, explanation, tables_used, status, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (user_email, department, sql, explanation, tables, status, notes)
    )
    conn.commit()
    cur.close()
    conn.close()