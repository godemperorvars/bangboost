import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from supabase import create_client
from supabase_auth.errors import AuthApiError

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()

# log in
# res = supabase.auth.sign_in_with_password({
#     "email": "example@gmail.com",
#     "password": "strong-password",
# })
def new_client():
    # New client per request, so one user's session never leaks into another's.
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

admin = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])

def get_current_user(authorization: str = Header(...)):
    token = authorization.removeprefix("Bearer ")
    try:
        return new_client().auth.get_user(token).user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

class SignupRequest(BaseModel):
    email: str
    password: str
    username: str


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/signup")
def signup(body: SignupRequest):
    client = new_client()
    try:
        res = client.auth.sign_up({
            "email": body.email.strip().lower(),
            "password": body.password,
            "options": {"data": {"username": body.username.strip()}},
        })
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)

    # No session means the email still has to be confirmed.
    if res.session is None:
        return {
            "logged_in": False,
            "message": "Account created. Check your email to confirm it, then log in.",
        }

    return {
        "logged_in": True,
        "message": "Account created!",
        "username": display_name(res.user),
        "email": res.user.email,
        "access_token": res.session.access_token,
        "refresh_token": res.session.refresh_token,
    }


@router.post("/login")
def login(body: LoginRequest):
    client = new_client()
    try:
        res = client.auth.sign_in_with_password({
            "email": body.email.strip().lower(),
            "password": body.password,
        })
    except AuthApiError as e:
        raise HTTPException(status_code=401, detail=e.message)

    return {
        "username": display_name(res.user),
        "email": res.user.email,
        "access_token": res.session.access_token,
        "refresh_token": res.session.refresh_token,
    }


def display_name(user):
    meta = user.user_metadata or {}
    return meta.get("username") or (user.email or "").split("@")[0]

class ChangeUsernameRequest(BaseModel):
    username: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.put("/account/username")
def change_username(body: ChangeUsernameRequest, user=Depends(get_current_user)):
    username = body.username.strip()
    if not 3 <= len(username) <= 30:
        raise HTTPException(status_code=400, detail="Username must be 3-30 characters.")
    try:
        admin.auth.admin.update_user_by_id(
            user.id, {"user_metadata": {"username": username}}
        )
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Username updated.", "username": username}


@router.put("/account/password")
def change_password(body: ChangePasswordRequest, user=Depends(get_current_user)):
    if body.new_password == body.current_password:
        raise HTTPException(status_code=400, detail="New password must be different.")

    # Re-check the current password so a stolen token alone can't change it.
    try:
        new_client().auth.sign_in_with_password(
            {"email": user.email, "password": body.current_password}
        )
    except AuthApiError:
        raise HTTPException(status_code=401, detail="Current password is incorrect.")

    try:
        admin.auth.admin.update_user_by_id(user.id, {"password": body.new_password})
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Password updated."}