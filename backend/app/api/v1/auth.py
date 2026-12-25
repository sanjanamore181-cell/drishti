from fastapi import APIRouter, HTTPException, Header
from app.models import LoginIn, RegisterIn
from app.services.auth import (
    authenticate, create_session, create_user, get_user_by_token
)

router = APIRouter()

@router.post("/auth/login")
def login(payload: LoginIn):
    user = authenticate(payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_session(user["id"])
    return {"token": token, "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]}}

@router.post("/auth/register")
def register(payload: RegisterIn):
    try:
        user = create_user(payload.email, payload.password, payload.full_name or "")
    except Exception:
        raise HTTPException(status_code=409, detail="Email already registered")
    token = create_session(user["id"])
    return {"token": token, "user": user}

@router.get("/auth/me")
def me(authorization: str = Header(default="")):
    token = authorization.replace("Bearer ", "").strip()
    user = get_user_by_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"id": user["id"], "email": user["email"], "full_name": user["full_name"]}
