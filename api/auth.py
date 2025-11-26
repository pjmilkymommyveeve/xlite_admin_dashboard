# routers/auth_router.py
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from core.auth import hash_password, verify_password, create_access_token
from core.deps import require_roles
from db.connection import get_db
import asyncpg
from datetime import timedelta
from settings import settings

router = APIRouter(prefix="/auth", tags=["Auth"])


# -----------------------------
# Pydantic Schemas
# -----------------------------
class UserCreate(BaseModel):
    username: str
    password: str
    role: str | None = "user"  # default role


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# -----------------------------
# CREATE USER
# -----------------------------
@router.post("/create_user", response_model=dict)
async def create_user(user: UserCreate, db=Depends(get_db),
		             admin=Depends(require_roles(["admin", "user"]))):
    """
    Create a new user.
    Only accessible by admin.
    """
    # check if username exists
    # exists = await db.fetchrow("SELECT 1 FROM users WHERE username=$1", user.username)
    # if exists:
    #     raise HTTPException(
    #         status_code=status.HTTP_400_BAD_REQUEST,
    #         detail="Username already exists"
    #     )

    hashed = hash_password(user.password)

    await db.execute(
        "INSERT INTO users (username, password_hash, role) VALUES ($1, $2, $3)",
        user.username, hashed, user.role
    )

    return {"message": "User created"}


# -----------------------------
# LOGIN
# -----------------------------
@router.post("/login", response_model=TokenResponse)
async def login(user: UserLogin, db=Depends(get_db)):
    """
    Login user and return JWT token
    """
    row = await db.fetchrow("SELECT id, password_hash, role FROM users WHERE username=$1", user.username)
    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    if not verify_password(user.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    # token payload
    payload = {
        "sub": str(row["id"]),
        "roles": [row["role"]]
    }

    token = create_access_token(payload, expires_delta=timedelta(minutes=settings.auth.access_token_expire_minutes))

    return TokenResponse(access_token=token)
