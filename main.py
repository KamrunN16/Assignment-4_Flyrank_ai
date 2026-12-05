import os
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from supabase import create_client

# ---------- Stage 0: setup ----------
load_dotenv()
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]


def new_client():
    # fresh client per request so one user's session never leaks into another's
    return create_client(SUPABASE_URL, SUPABASE_KEY)


new_client()
print("Server running and connected to Supabase")

app = FastAPI(title="Auth API", version="1.0")
bearer = HTTPBearer(auto_error=False)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


# ---------- Stage 1: signup & login ----------
class Credentials(BaseModel):
    email: Optional[str] = None
    password: Optional[str] = None


@app.post("/auth/signup", status_code=201, tags=["auth"], summary="Create account")
def signup(c: Credentials):
    if not c.email or not c.password:
        raise HTTPException(status_code=400, detail="email and password are required")
    try:
        res = new_client().auth.sign_up({"email": c.email, "password": c.password})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return res.user


@app.post("/auth/login", tags=["auth"], summary="Log in, get JWT")
def login(c: Credentials):
    if not c.email or not c.password:
        raise HTTPException(status_code=400, detail="email and password are required")
    try:
        res = new_client().auth.sign_in_with_password(
            {"email": c.email, "password": c.password}
        )
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid login credentials")
    return {
        "access_token": res.session.access_token,
        "refresh_token": res.session.refresh_token,
    }


# ---------- Stage 2: public route ----------
@app.get("/public/info", tags=["public"], summary="Public info")
def public_info():
    return {"message": "Welcome stranger! This info is public."}


# ---------- Stage 3 + 4: the guard (dependency) ----------
def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
):
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Access token required")
    try:
        res = new_client().auth.get_user(creds.credentials)
        if res is None or res.user is None:
            raise ValueError("no user")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return res.user


@app.get("/protected/profile", tags=["protected"], summary="My profile")
def profile(user=Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "created_at": user.created_at}


@app.get("/protected/dashboard", tags=["protected"], summary="My dashboard")
def dashboard(user=Depends(get_current_user)):
    return {"message": f"Welcome to your dashboard, {user.email}"}


@app.post("/auth/logout", status_code=204, tags=["auth"], summary="Log out")
def logout(
    user=Depends(get_current_user),
    creds: HTTPAuthorizationCredentials = Depends(bearer),
):
    # revoke THIS caller's session via Supabase's logout endpoint
    httpx.post(
        f"{SUPABASE_URL}/auth/v1/logout",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {creds.credentials}"},
    )
    return Response(status_code=204)