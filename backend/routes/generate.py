from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from lib.llm_pipeline import generate_sql_response

router = APIRouter()

class QueryInput(BaseModel):
    prompt: str

@router.post("/generate")
async def generate_handler(payload: QueryInput, request: Request):
    try:
        data = generate_sql_response(payload.prompt)
        return {
            "status": "success",
            "sql": data["sql"],
            "explanation": data["explanation"],
            "result": data["result"],
            "matches": data["matches"],
        }
    except Exception as e:
        print(f"Error in /generate: {e}")
        raise HTTPException(status_code=500, detail=str(e))