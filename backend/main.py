import os
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel
from lib.db import get_user_info 

# Local module imports (since we run uvicorn from inside backend/)
from llm_handler import process_query
from sql_executor import execute_sql
from auth import authenticate_user, create_access_token, decode_access_token

from routes.vector_search import router as vector_router
from routes.generate import router as generate_router

from dotenv import load_dotenv
load_dotenv()



NEBIUS_API_KEY = os.getenv("NEBIUS_API_KEY")
NEBIUS_BASE_URL = os.getenv("NEBIUS_BASE_URL")


# -------------------------------------------------
# App
# -------------------------------------------------
app = FastAPI(title="TableTalk", version="1.0.0")
app.include_router(vector_router)
app.include_router(generate_router)

# -------------------------------------------------
# CORS
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # TODO: restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------
# Request Models
# -------------------------------------------------
class ChatRequest(BaseModel):
    query: str

class SQLRequest(BaseModel):
    encrypted_sql: str
    engine_type: str  # 'postgres' or 'redshift'

class LoginRequest(BaseModel):
    email: str
    password: str

# -------------------------------------------------
# Endpoints
# -------------------------------------------------

@app.post("/chat")
async def chat_endpoint(request: Request, payload: ChatRequest):
    # 1️⃣ Extract user email from Authorization header
    auth_header = request.headers.get("Authorization", "")
    user_email = auth_header.replace("Bearer ", "").strip()

    if not user_email:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    # 2️⃣ Get user info from DB
    user_info = get_user_info(user_email)
    if not user_info:
        raise HTTPException(status_code=403, detail="User not authorized")

    # 3️⃣ Extract department and user name (for logging/future use)
    department = user_info["department"]
    user_name = user_info["name"]  # not used now, but useful to return in future

    # 4️⃣ Call your LLM query processor
    try:
        response = process_query(
            user_id=user_email,
            department=department,
            user_input=payload.query
        )
        return {
            "generated_sql": response.get("generated_sql"),
            "explanation_text": response.get("explanation_text"),
            "result": response.get("result"),
            "message": response.get("message") or "No message generated."
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/run_sql")
async def run_sql_endpoint(request: Request, payload: SQLRequest):
    # Expect Authorization: Bearer <jwt>
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return JSONResponse(status_code=401, content={"error": "Missing or invalid Authorization header"})

    token = auth_header.removeprefix("Bearer ").strip()
    user = decode_access_token(token)
    if not user:
        return JSONResponse(status_code=401, content={"error": "Invalid or expired token"})

    user_email = user.get("sub")
    department = user.get("department")

    try:
        result = execute_sql(
            user_email=user_email,
            department=department,
            encrypted_sql=payload.encrypted_sql,
            engine_type=payload.engine_type
        )
        return result
    except Exception as e:
        print("❌ SQL Execution Error:", str(e))
        return {"error": str(e)}

@app.post("/login")
async def login_endpoint(payload: LoginRequest):
    user = authenticate_user(payload.email, payload.password)
    if not user:
        return JSONResponse(status_code=401, content={"error": "Invalid credentials"})

    token = create_access_token({
        "sub": user["email"],
        "department": user["department"],
        "role": user["role"],
    })
    return {"access_token": token, "token_type": "bearer"}

# -------------------------------------------------
# OpenAPI customization
# -------------------------------------------------
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="TableTalk",
        version="1.0.0",
        description="Internal BI Assistant API",
        routes=app.routes,
    )

    openapi_schema.setdefault("components", {}).setdefault("securitySchemes", {})
    openapi_schema["components"]["securitySchemes"]["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }

    # Mark protected endpoints as requiring bearer (optional visual cue)
    for path in openapi_schema.get("paths", {}):
        for method in openapi_schema["paths"][path]:
            if path in ["/run_sql", "/chat"]:
                openapi_schema["paths"][path][method]["security"] = [{"BearerAuth": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi