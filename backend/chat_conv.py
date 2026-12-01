import os
from pathlib import Path
from datetime import datetime, timezone

import time
from collections import defaultdict, deque
from typing import Literal
import logging
from fastapi import Request

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from supabase import create_client
from groq import Groq

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()

# Secret-key client for database work (bypasses RLS, so always filter by user_id).
# Never use this client to log users in or out.
supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_SECRET_KEY"],
)
groq_client = Groq()


SYSTEM_PROMPT = """You are a team-building assistant for Zenless Zone Zero.
Recommend teams using ONLY the agents in the player's roster below.
Use each agent's attribute, specialty, faction, tags, and notes to judge synergy.
Higher mindscape and level make an agent a better pick, all else equal.
Ignore gear and W-Engines. If the roster can't make a good team,
or the data doesn't say enough to judge, say so instead of guessing.
Never recommend an agent the player doesn't own."""


def format_roster(owned: list[dict]) -> str:
    lines = []
    for row in owned:
        c = row["characters"]
        build = (
            f"Lv{row['level']} M{row['mindscape']}"
            if row.get("level") is not None
            else "build unknown"
        )
        lines.append(
            f"- {c['name']} | {c['attribute']} {c['specialty']} | "
            f"faction: {c.get('faction') or 'n/a'} | "
            f"tags: {', '.join(c.get('tags') or []) or 'none'} | "
            f"{build} | "
            f"notes: {c.get('notes') or 'none'}"
        )
    return "\n".join(lines)


def get_current_user(authorization: str = Header(...)):
    token = authorization.removeprefix("Bearer ")
    try:
        return supabase.auth.get_user(token).user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

def get_optional_user(authorization: str | None = Header(default=None)):
    if not authorization:
        return None
    return get_current_user(authorization)

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

MAX_HISTORY = 20  # messages sent to the AI each time


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)  # caps cost per message


def get_or_create_conversation(user_id: str) -> str:
    """Every user has exactly one conversation (the unique constraint enforces it)."""
    def find():
        return (
            supabase.table("conversations").select("id")
            .eq("user_id", user_id).limit(1).execute().data
        )

    rows = find()
    if not rows:
        # ignore_duplicates covers two first messages arriving at the same moment
        supabase.table("conversations").upsert(
            {"user_id": user_id}, on_conflict="user_id", ignore_duplicates=True
        ).execute()
        rows = find()
    return rows[0]["id"]


@router.post("/chat")
def chat(body: ChatRequest, user=Depends(get_current_user)):
    # 1. Roster (fetched fresh each time, not stored in the chat)
    owned = (
        supabase.table("user_characters")
        .select("level, mindscape, characters(name, attribute, specialty, faction, tags, notes)")
        .eq("user_id", user.id).execute().data
    )
    if not owned:
        raise HTTPException(status_code=400, detail="No agents in your roster yet.")

    # 2. The user's single conversation
    conv_id = get_or_create_conversation(user.id)

    # 3. Load recent history, oldest first
    history = (
        supabase.table("messages").select("role, content")
        .eq("conversation_id", conv_id)
        .order("id", desc=True).limit(MAX_HISTORY).execute().data
    )
    history.reverse()
    while history and history[0]["role"] != "user":  # must start with a user message
        history.pop(0)

    messages = history + [{"role": "user", "content": body.question}]

    # 4. Ask Groq
    system_msg = {
        "role": "system",
        "content": f"{SYSTEM_PROMPT}\n\nPlayer's roster:\n{format_roster(owned)}",
    }
    try:
        reply = groq_client.chat.completions.create(
            model=MODEL,
            max_tokens=2048,
            temperature=0.3,
            messages=[system_msg] + messages,
        )
    
    except Exception:
        logging.exception("Groq call failed")   # full error goes to the logs
        raise HTTPException(status_code=502, detail="AI service error, try again.")

    answer = reply.choices[0].message.content or "Sorry, I couldn't generate an answer. Please try again."

    # 5. Save both messages, then bump the conversation
    supabase.table("messages").insert([
        {"conversation_id": conv_id, "user_id": user.id, "role": "user", "content": body.question},
        {"conversation_id": conv_id, "user_id": user.id, "role": "assistant", "content": answer},
    ]).execute()
    supabase.table("conversations").update(
        {"updated_at": datetime.now(timezone.utc).isoformat()}
    ).eq("id", conv_id).execute()

    return {"answer": answer}


@router.get("/chat/history")
def chat_history(user=Depends(get_current_user)):
    rows = (
        supabase.table("conversations").select("id")
        .eq("user_id", user.id).limit(1).execute().data
    )
    if not rows:
        return []
    msgs = (
        supabase.table("messages").select("role, content, created_at")
        .eq("conversation_id", rows[0]["id"])
        .order("id", desc=True).limit(100).execute().data
    )
    msgs.reverse()
    return msgs


@router.get("/conversations")
def list_conversations(user=Depends(get_current_user)):
    return (
        supabase.table("conversations").select("id, title, updated_at")
        .eq("user_id", user.id).order("updated_at", desc=True).execute().data
    )

@router.get("/conversations/{conv_id}")
def get_conversation(conv_id: str, user=Depends(get_current_user)):
    return (
        supabase.table("messages").select("role, content, created_at")
        .eq("conversation_id", conv_id).eq("user_id", user.id)
        .order("id").execute().data
    )

@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: str, user=Depends(get_current_user)):
    supabase.table("conversations").delete().eq("id", conv_id).eq("user_id", user.id).execute()
    return {"ok": True}

@router.delete("/chat/history")
def clear_history(user=Depends(get_current_user)):
    supabase.table("messages").delete().eq("user_id", user.id).execute()
    return {"ok": True}

class RosterSave(BaseModel):
    agents: list[str] = Field(max_length=100)


@router.get("/roster")
def get_roster(user=Depends(get_current_user)):
    rows = (
        supabase.table("user_characters")
        .select("characters(name)")
        .eq("user_id", user.id).execute().data
    )
    return {"agents": [r["characters"]["name"] for r in rows]}


@router.put("/roster")
def save_roster(body: RosterSave, user=Depends(get_current_user)):
    catalog = supabase.table("characters").select("id, name").execute().data
    id_by_name = {c["name"]: c["id"] for c in catalog}

    unknown = [n for n in body.agents if n not in id_by_name]
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown agents: {', '.join(unknown)}")

    wanted = {id_by_name[n] for n in body.agents}
    existing = {
        r["character_id"]
        for r in supabase.table("user_characters")
        .select("character_id").eq("user_id", user.id).execute().data
    }

    to_add = wanted - existing
    to_remove = existing - wanted

    if to_add:
        supabase.table("user_characters").insert(
            [{"user_id": user.id, "character_id": cid} for cid in to_add]
        ).execute()
    if to_remove:
        (
            supabase.table("user_characters").delete()
            .eq("user_id", user.id).in_("character_id", list(to_remove)).execute()
        )

    return {"saved": len(wanted)}