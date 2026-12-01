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

    # With email confirmation on, there is no session until the user clicks the email link.
    confirmed = res.session is not None
    return {
        "message": "Account created!" if confirmed
        else "Account created. Check your email to confirm it, then log in.",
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
        "user_id": res.user.id,
        "email": res.user.email,
        "access_token": res.session.access_token,
        "refresh_token": res.session.refresh_token,
    }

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