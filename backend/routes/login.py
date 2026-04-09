# backend/routes/login.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.auth import authenticate_user, create_access_token
from datetime import timedelta

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
def login(request: LoginRequest):
    user = authenticate_user(request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token(
        data={
            "sub": user["email"],  # required for JWT decoding
            "email": user["email"],
            "name": user["name"],                
            "department": user["department"],
            "role": user["role"]
        },
        expires_delta=timedelta(hours=24)
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "email": user["email"],
            "name": user["name"],                
            "department": user["department"],
            "role": user["role"]
        }
    }