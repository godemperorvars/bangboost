import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from supabase import create_client
from supabase_auth.errors import AuthApiError

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()

# log in
# res = supabase.auth.sign_in_with_password({
#     "email": "customarycomrade@gmail.com",
#     "password": "strong-password",
# })
def new_client():
    # New client per request, so one user's session never leaks into another's.
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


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