import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from supabase import create_client
from supabase_auth.errors import AuthApiError

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()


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

def verify_password(user, password: str):
    """Re-checks the user's current password. Uses 400, not 401, because the frontend
    logs the user out on any 401."""
    try:
        new_client().auth.sign_in_with_password({"email": user.email, "password": password})
    except AuthApiError:
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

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

# ============================================================
# Account details (settings page)
# ============================================================

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"username": display_name(user), "email": user.email}


def sync_profile_username(user_id: str, username: str):
    """Keep profiles.username in step with the auth metadata (skipped if the table/column differs)."""
    try:
        admin.table("profiles").update({"username": username}).eq("id", user_id).execute()
    except Exception as e:
        logging.warning("profiles update skipped: %s", type(e).__name__)


class AccountUpdate(BaseModel):
    """Everything the settings form can change, in one request."""
    current_password: str = Field(min_length=1, max_length=200)
    username: str | None = Field(default=None, min_length=3, max_length=30)
    email: str | None = Field(default=None, max_length=254, pattern=EMAIL_PATTERN)
    new_password: str | None = Field(default=None, min_length=6, max_length=200)


@router.patch("/account")
def update_account(body: AccountUpdate, user=Depends(get_current_user)):
    if not (body.username or body.email or body.new_password):
        raise HTTPException(status_code=400, detail="Nothing to change.")
    verify_password(user, body.current_password)

    attrs: dict = {}
    username = display_name(user)
    if body.username:
        username = body.username.strip()
        attrs["user_metadata"] = {**(user.user_metadata or {}), "username": username}
    if body.email and body.email.strip().lower() != (user.email or "").lower():
        attrs["email"] = body.email.strip().lower()
        attrs["email_confirm"] = True   # they just proved ownership with their password
    if body.new_password:
        attrs["password"] = body.new_password

    try:
        admin.auth.admin.update_user_by_id(user.id, attrs)
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)

    if body.username:
        sync_profile_username(user.id, username)
    return {"username": username}


# --- one-field-at-a-time versions (same checks) ---

class ChangeUsernameRequest(BaseModel):
    username: str
    current_password: str


class ChangeEmailRequest(BaseModel):
    email: str
    current_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

@router.put("/account/username")
def change_username(body: ChangeUsernameRequest, user=Depends(get_current_user)):
    username = body.username.strip()
    if not 3 <= len(username) <= 30:
        raise HTTPException(status_code=400, detail="Username must be 3-30 characters.")
    verify_password(user, body.current_password)
    try:
        admin.auth.admin.update_user_by_id(
            user.id, {"user_metadata": {**(user.user_metadata or {}), "username": username}}
        )
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    sync_profile_username(user.id, username)
    return {"message": "Username updated.", "username": username}


@router.put("/account/email")
def change_email(body: ChangeEmailRequest, user=Depends(get_current_user)):
    email = body.email.strip().lower()
    if "@" not in email or len(email) > 254:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    verify_password(user, body.current_password)
    try:
        # email_confirm=True applies the change right away, with no confirmation link
        admin.auth.admin.update_user_by_id(user.id, {"email": email, "email_confirm": True})
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Email updated.", "email": email}


@router.put("/account/password")
def change_password(body: ChangePasswordRequest, user=Depends(get_current_user)):
    if body.new_password == body.current_password:
        raise HTTPException(status_code=400, detail="New password must be different.")
    verify_password(user, body.current_password)
    try:
        admin.auth.admin.update_user_by_id(user.id, {"password": body.new_password})
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Password updated."}