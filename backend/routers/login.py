import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from supabase import ClientOptions, create_client
from supabase_auth.errors import AuthApiError

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()

# Where the emailed reset link sends the user. Must also be listed under
# Supabase -> Authentication -> URL Configuration -> Redirect URLs.
RESET_REDIRECT_URL = os.environ.get(
    "RESET_REDIRECT_URL", "https://godemperorvars.github.io/bangboost/reset.html"
)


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
# Forgot password
# ============================================================

class ForgotRequest(BaseModel):
    email: str


class ResetRequest(BaseModel):
    new_password: str


@router.post("/password/forgot")
def forgot_password(body: ForgotRequest):
    email = body.email.strip().lower()
    if len(email) > 254 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    try:
        # Must be the "implicit" flow: the default (pkce) needs a code verifier that only lives
        # inside the client that sent the email, and we create a fresh client per request.
        client = create_client(
            os.environ["SUPABASE_URL"],
            os.environ["SUPABASE_KEY"],
            options=ClientOptions(flow_type="implicit"),
        )
        client.auth.reset_password_for_email(email, {"redirect_to": RESET_REDIRECT_URL})
    except AuthApiError as e:
        if getattr(e, "status", None) == 429:
            raise HTTPException(status_code=429, detail="Too many requests. Try again in a few minutes.")
        logging.warning("reset email failed: %s", e.message)   # don't reveal whether the account exists
    except Exception as e:
        logging.warning("reset email failed: %s", type(e).__name__)
    # same answer whether or not the email has an account
    return {"message": "If an account exists for that email, a reset link has been sent."}


@router.post("/password/reset")
def reset_password(body: ResetRequest, user=Depends(get_current_user)):
    """Called from reset.html with the temporary token from the emailed link (no old password needed)."""
    if not 6 <= len(body.new_password) <= 200:
        raise HTTPException(status_code=400, detail="Password must be 6-200 characters.")
    try:
        admin.auth.admin.update_user_by_id(user.id, {"password": body.new_password})
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Password updated. You can log in now."}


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
    if len(email) > 254 or not re.match(EMAIL_PATTERN, email):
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
    if not 6 <= len(body.new_password) <= 200:
        raise HTTPException(status_code=400, detail="New password must be 6-200 characters.")
    if body.new_password == body.current_password:
        raise HTTPException(status_code=400, detail="New password must be different.")
    verify_password(user, body.current_password)
    try:
        admin.auth.admin.update_user_by_id(user.id, {"password": body.new_password})
    except AuthApiError as e:
        raise HTTPException(status_code=400, detail=e.message)
    return {"message": "Password updated."}