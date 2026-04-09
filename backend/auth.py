import os
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from lib.db import get_connection

# -------------------------------
# Config
# -------------------------------
JWT_SECRET = os.getenv("JWT_SECRET", "super-secret")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter()

# -------------------------------
# Request Schema
# -------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# -------------------------------
# Utilities
# -------------------------------
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

# -------------------------------
# Authenticate from DB
# -------------------------------
def authenticate_user(email: str, password: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT name, email, department, role, password_hash FROM tabletalk.user_department_access WHERE email = %s",
        (email,),
    )
    result = cur.fetchone()
    cur.close()
    conn.close()

    if not result:
        return None
    name, email, dept, role, hashed_pw = result
    if not verify_password(password, hashed_pw):
        return None

    return {"email": email, "name": name, "department": dept, "role": role}

# -------------------------------
# Create JWT token
# -------------------------------


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    print("📦 create_access_token data:", data)  # Debug line
    if "email" not in data:
        data["email"] = data.get("sub")

    to_encode = {
        "sub": data["email"],
        "email": data["email"],
        "name": data.get("name", ""),
        "department": data.get("department", ""),
        "role": data.get("role", ""),
    }

    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=30))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt

# -------------------------------
# Decode JWT token
# -------------------------------
def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        print("✅ JWT Payload:", payload)
        return payload
    except JWTError as e:
        print("❌ Token decode error:", e)
        return None

# -------------------------------
# Login Route
# -------------------------------
@router.post("/login")
def login_user(payload: LoginRequest):
    user = authenticate_user(payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(user)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "email": user["email"],
                "name": user["name"],
                "department": user["department"],
                "role": user["role"],
            }
        }
    )