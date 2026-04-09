# llm_handler.py

import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import requests
import json
from vector_db.vector_config import get_vectorstore_retriever
from encryption_utils import encrypt_output
from access_control import (
    is_query_authorized,
    extract_tables_from_sql,
    log_query
)

__all__ = ["process_query"]  # ensure export

# ============================
# Nebius API call
# ============================

def call_nebius(prompt: str) -> str:
    print("[call_nebius] Sending prompt to Nebius API...")

    api_key = os.getenv("NEBIUS_API_KEY")
    base_url = os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1")
    model = os.getenv("LLM_MODEL", "Qwen/Qwen3-30B-A3B-Instruct-2507")

    full_url = f"{base_url}/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful SQL assistant for AWS RDS Postgres. Only generate SELECT queries with no modification or DDL. Always return SQL and a short explanation."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1,
        "max_tokens": 1024
    }

    print("🔗 Calling:", full_url)

    response = requests.post(full_url, headers=headers, json=payload)

    if response.status_code != 200:
        print("❌ Nebius API Error:", response.text)
        raise Exception(f"Nebius error: {response.text}")

    try:
        output = response.json()["choices"][0]["message"]["content"]
        print("🧠 [Nebius LLM Response]:\n", output)
        return output.strip()
    except Exception as e:
        print("❌ Failed to parse Nebius response:", response.text)
        raise e

# ============================
# Main Processing Function
# ============================
def process_query(user_id: str, department: str, user_input: str) -> dict:
    print(f"\n [process_query] New request from user: {user_id}, department: {department}")
    print(f"📝 User question: {user_input}")

    # Step 1: Retrieve relevant metadata docs from pgvector
    print("🔍 [Step 1] Retrieving context from pgvector...")
    retriever = get_vectorstore_retriever()
    relevant_docs = retriever.get_relevant_documents(user_input)
    print(f"📚 Retrieved {len(relevant_docs)} relevant documents.")
    context_snippets = "\n".join([doc.page_content for doc in relevant_docs])

    # Step 2: Compose the prompt for the LLM
    print("🧠 [Step 2] Composing prompt for Nebius...")
    prompt = f"""You are TableTalk — an intelligent Data Warehouse assistant from Data Wing at NEXT Ventures. You help users analyze data using Redshift and PostgreSQL, generate SQL, and explain results in clear language. Always be helpful, secure, and conversational.

User input: {user_input}
Relevant metadata:
{context_snippets}

Your behavior:
- If the user asks a normal question, reply conversationally like a helpful assistant.
- If the user asks a question that requires SQL, return a Redshift & Postgres compatible SQL query and explain what it does.
- Use only the column names, table names, and schema names exactly as mentioned in the relevant metadata above. Do not guess or assume other columns.
- If the required metadata is not available, return a message indicating that sufficient information is unavailable.
- Format SQL in this format (if needed):
-- SQL: <query>
-- Explanation: <plain English explanation>
- If a result is expected and metadata is present, also return a response in human form like: \"✅ Yes, a customer named Tanzim exists\" or \"❌ No customer named Tanzim found.\" — include a Markdown table if possible.

NEVER return DROP, DELETE, TRUNCATE, UPDATE, INSERT, or other DDL/DML queries.
"""

    # Step 3: Call the LLM and parse response
    print("🧑‍💻 [Step 3] Calling Nebius LLM...")
    llm_response = call_nebius(prompt)

    print("🧾 [LLM Raw Response]:")
    print(llm_response)

    # Parse SQL and explanation from the LLM output
    sql_text = ""
    explanation = ""
    for line in llm_response.split("\n"):
        if line.startswith("-- SQL:"):
            sql_text = line.replace("-- SQL:", "").strip()
        elif line.startswith("-- Explanation:"):
            explanation = line.replace("-- Explanation:", "").strip()

    print("✅ Parsed SQL:", sql_text)
    print("✅ Explanation:", explanation)

    # === Patch SQL with schema names ===
    from lib.db import get_table_schema_mapping

    if sql_text:
        try:
            table_schema_map = get_table_schema_mapping()
            for table, schema in table_schema_map.items():
                # Replace only if unqualified table name exists as a full word
                sql_text = sql_text.replace(f" {table}", f" {schema}.{table}")
                sql_text = sql_text.replace(f"FROM {table}", f"FROM {schema}.{table}")
                sql_text = sql_text.replace(f"JOIN {table}", f"JOIN {schema}.{table}")
                sql_text = sql_text.replace(f"UPDATE {table}", f"UPDATE {schema}.{table}")
        except Exception as e:
            print("⚠️ Failed to patch schema names:", str(e))

    # Step 4: Access Control Enforcement
    print("🔐 [Step 4] Checking access control for SQL...")
    if sql_text and not is_query_authorized(department, sql_text):
        print("⛔ [ACCESS DENIED] Unauthorized table access detected!")
        log_query(user_id, department, sql_text, explanation, extract_tables_from_sql(sql_text), 'unauthorized')
        return {
            "error": "⛔ Unauthorized table access detected!",
            "generated_sql": sql_text,
            "explanation_text": explanation,
            "message": "⛔ Unauthorized table access detected!",
            "messageType": "error"
        }

    if sql_text:
        print("✅ [ACCESS GRANTED] Authorized SQL query.")
        log_query(user_id, department, sql_text, explanation, extract_tables_from_sql(sql_text), 'success')

    # Step 5: Return plaintext response to frontend
    print("🔓 [Step 5] Returning plaintext response to frontend...")
    is_sql = sql_text.strip().lower().startswith("select")

    if is_sql:
        from sql_executor import run_sql_postgres
        try:
            result = run_sql_postgres(sql_text)
            rows = result.get("result", [])
            columns = list(rows[0].keys()) if rows else []
            preview_table = [columns] + [list(row.values()) for row in rows[:10]]
            result_rows = rows

            if len(rows) > 0:
                result_message = f"✅ Yes, found {len(rows)} matching record(s)."
            else:
                result_message = "❌ No matching records found."

        except Exception as e:
            print("❌ SQL Execution Error:", str(e))
            return {
                "generated_sql": sql_text,
                "explanation_text": explanation,
                "message": "⚠️ SQL execution failed: " + str(e),
                "messageType": "error"
            }

        return {
            "generated_sql": sql_text,
            "explanation_text": explanation,
            "preview_table": preview_table,
            "columns": columns,
            "result_rows": result_rows,
            "result": result_rows,
            "table": result_rows,
            "message": result_message,
            "messageType": "info"
        }
    elif explanation:
        return {
            "generated_sql": None,
            "explanation_text": explanation,
            "result_rows": [],
            "columns": [],
            "preview_table": [],
            "message": explanation,
            "messageType": "info"
        }
    else:
        return {
            "generated_sql": None,
            "explanation_text": None,
            "result_rows": [],
            "columns": [],
            "preview_table": [],
            "message": llm_response if llm_response else "⚠️ No response generated.",
            "messageType": "info"
        }