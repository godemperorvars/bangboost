import os
from pathlib import Path
from datetime import datetime, timezone

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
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
        lines.append(
            f"- {c['name']} | {c['attribute']} {c['specialty']} | "
            f"faction: {c.get('faction') or 'n/a'} | "
            f"tags: {', '.join(c.get('tags') or []) or 'none'} | "
            f"Lv{row['level']} M{row['mindscape']} | "
            f"notes: {c.get('notes') or 'none'}"
        )
    return "\n".join(lines)


def get_current_user(authorization: str = Header(...)):
    token = authorization.removeprefix("Bearer ")
    try:
        return supabase.auth.get_user(token).user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

MODEL = "llama-3.3-70b-versatile"

MAX_HISTORY = 20  # messages sent to Claude each time

class ChatRequest(BaseModel):
    question: str
    conversation_id: str | None = None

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

    # 2. Find or create the conversation (check ownership!)
    if body.conversation_id:
        found = (
            supabase.table("conversations").select("id")
            .eq("id", body.conversation_id).eq("user_id", user.id).execute().data
        )
        if not found:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conv_id = body.conversation_id
    else:
        conv_id = (
            supabase.table("conversations")
            .insert({"user_id": user.id, "title": body.question[:60]})
            .execute().data[0]["id"]
        )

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
                max_tokens=1024,
                temperature=0.3,
                messages=[system_msg] + messages,
            )
    except Exception:
        raise HTTPException(status_code=502, detail="AI service error, try again.")
    
    answer = reply.choices[0].message.content

    # 5. Save both messages, then bump the conversation
    supabase.table("messages").insert([
        {"conversation_id": conv_id, "user_id": user.id, "role": "user", "content": body.question},
        {"conversation_id": conv_id, "user_id": user.id, "role": "assistant", "content": answer},
    ]).execute()
    supabase.table("conversations").update(
        {"updated_at": datetime.now(timezone.utc).isoformat()}
    ).eq("id", conv_id).execute()

    return {"conversation_id": conv_id, "answer": answer}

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