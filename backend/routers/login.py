from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from supabase import create_client, Client
from dotenv import load_dotenv
import os

load_dotenv()

supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_KEY"]
)

response = supabase.table("test_table").select("*").limit(5).execute()

print(response.data)

