# lib/llm_pipeline.py

import json
from routes.vector_search import find_similar_columns
from lib.llm_composer import compose_llm_response
from lib.db import run_sql_query, get_user_info
from sql_executor import execute_sql
from access_control import extract_tables_from_sql
from fastapi import Request

# Block potentially dangerous SQL keywords
def is_safe_sql(query: str) -> bool:
    """
    Prevent unsafe SQL execution:
    - Disallow DDL (DROP, TRUNCATE, ALTER, CREATE, REPLACE)
    - Disallow multiple statements
    """
    ddl_keywords = ["DROP", "TRUNCATE", "ALTER", "CREATE", "REPLACE"]
    if any(kw in query.upper() for kw in ddl_keywords):
        return False
    if ";" in query.strip().rstrip(";"):
        return False
    return True

# Main function for generating SQL + explanation + result
def generate_sql_response(prompt: str, request: Request):
    try:
        # Step 1: Vector search for context
        matches = find_similar_columns(prompt)
        if not matches:
            return {
                "error": "No relevant columns found in vector search.",
                "sql": None,
                "explanation": None,
                "matches": [],
                "result": []
            }

        # Step 2: Call LLM to compose response
        llm_response = compose_llm_response(prompt, matches)
        print("🧠 Raw LLM response:", llm_response)

        # Step 3: Parse JSON
        try:
            response_dict = json.loads(llm_response)
            sql = response_dict.get("sql")
            explanation = response_dict.get("explanation")
        except json.JSONDecodeError as e:
            return {"error": f"❌ JSON parsing failed: {str(e)}", "raw_response": llm_response}

        # Step 4: Check SQL safety
        if not is_safe_sql(sql):
            return {"error": "❌ Unsafe SQL detected. Execution blocked.", "sql": sql}

        # Step 5: Access control check and execute
        try:
            user_email = request.headers.get("X-User-Email")
            if not user_email:
                return {"error": "❌ User email not found in request headers."}
            department = get_user_info(user_email)
            table_names = extract_tables_from_sql(sql)

            if not all(
                table_name in [row["table_name"] for row in department.get("tables", [])]
                for table_name in table_names
            ):
                return {"error": "⛔ Unauthorized table access.", "sql": sql}

            exec_result = execute_sql(user_email, department["name"], sql, "postgres")
        except Exception as e:
            return {"error": f"❌ SQL execution error: {str(e)}", "sql": sql}

        return {
            "sql": sql,
            "explanation": explanation,
            "result": exec_result.get("result", []),
            "preview_table": exec_result.get("preview_table", []),
            "columns": exec_result.get("columns", []),
            "matches": matches
        }

    except Exception as e:
        print(f"❌ Exception in generate_sql_response: {str(e)}")
        return {"error": str(e)}