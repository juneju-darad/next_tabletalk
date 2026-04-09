# llm_composer.py

import os
import json
import requests
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

NEBIUS_API_KEY = os.getenv("NEBIUS_API_KEY")
NEBIUS_BASE_URL = os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1/")
LLM_MODEL = os.getenv("LLM_MODEL")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
fernet = Fernet(ENCRYPTION_KEY)

HEADERS = {
    "Authorization": f"Bearer {NEBIUS_API_KEY}",
    "Content-Type": "application/json"
}

# --------------------------------
# Encrypt SQL
# --------------------------------
def encrypt_sql(sql: str) -> str:
    return fernet.encrypt(sql.encode()).decode()

# --------------------------------
# Generate SQL + Explanation
# --------------------------------
def generate_sql_and_explanation(prompt: str, user_context: dict, table_context: str):
    try:
        full_prompt = f"""
            You are a data analyst assistant. 
            Based on the following table context and user prompt, generate:

            1. SQL query (SELECT-only)
            2. Explanation in natural language

            --- Table Context ---
            {table_context}

            --- User Info ---
            Email: {user_context['email']}
            Department: {user_context['department']}

            --- Prompt ---
            {prompt}

            Return in the following JSON format:
            {{
                "sql": "...",
                "explanation": "..."
            }}
        """.strip()

        headers = {
            "Authorization": f"Bearer {NEBIUS_API_KEY}",
            "Content-Type": "application/json"
        }

        response = requests.post(
            url=f"{NEBIUS_BASE_URL}/chat/completions",
            headers=headers,
            json={
                "model": LLM_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a helpful SQL analyst."},
                    {"role": "user", "content": full_prompt}
                ]
            },
            timeout=30
        )

        data = response.json()
        content = data["choices"][0]["message"]["content"]

        # Optional: Handle non-JSON LLM output gracefully
        try:
            import json
            parsed = json.loads(content)
            sql = parsed.get("sql")
            explanation = parsed.get("explanation")
        except Exception:
            sql = None
            explanation = content

        if not sql or not sql.lower().startswith("select"):
            return {"error": "⚠️ LLM did not generate a valid SELECT SQL query."}

        return {
            "sql": sql,
            # "encrypted_sql": encrypt_sql(sql),
            "explanation": explanation.strip()
        }

    except Exception as e:
        print(f"❌ Error in LLM composer: {str(e)}")
        return {"error": str(e)}
    


def compose_llm_response(prompt: str, matches: list[str]) -> str:
    """
    Calls Nebius LLM with prompt + vector matches as context.
    Returns JSON string: { "sql": "...", "explanation": "..." }
    """
    print("🧪 Debug: LLM Compose Triggered")
    print("🔑 NEBIUS_API_KEY:", os.getenv("NEBIUS_API_KEY")[:10], "...")  # Don't log full key
    print("🌐 NEBIUS_BASE_URL:", os.getenv("NEBIUS_BASE_URL"))
    print("🧠 LLM_MODEL:", os.getenv("LLM_MODEL"))
    
    # Build system prompt
    context = "\n".join(f"- {match}" for match in matches)
    system_prompt = f"""
        You are a helpful AI that generates safe SQL queries from user questions.

        Context:
        {context}

        Instructions:
        - Only generate SELECT queries.
        - Do not use INSERT, UPDATE, DELETE, DROP, CREATE, etc.
        - Respond in this exact JSON format (no markdown, no code blocks):

        {{
            "sql": "...",
            "explanation": "..."
        }}
    """

    payload = {
        "model": LLM_MODEL,
        "messages": [
            { "role": "system", "content": system_prompt.strip() },
            { "role": "user", "content": prompt.strip() }
        ]
    }

    try:
        response = requests.post(
            url=f"{NEBIUS_BASE_URL}/chat/completions",
            headers=HEADERS,
            data=json.dumps(payload)
        )

        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    
    except Exception as e:
        print("❌ Error calling Nebius LLM:", str(e))
        return json.dumps({
            "sql": "-- Error",
            "explanation": f"Failed to generate SQL. Error: {str(e)}"
        })