import asyncio
import logging
import os
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import genshin
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from groq import Groq
from pydantic import BaseModel, Field
from supabase import create_client

load_dotenv(Path(__file__).parent / ".env")

router = APIRouter()

# Secret-key client for database work (bypasses RLS, so always filter by user_id).
# Never use this client to log users in or out.
supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_SECRET_KEY"],
)
groq_client = Groq()

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_HISTORY = 20  # messages sent to the AI each time

SYSTEM_PROMPT = """You are a team-building assistant for Zenless Zone Zero.
You are only limited to answering prompts related to teambuilding advice.
Recommend teams using ONLY the agents in the player's roster below.
The roster below is exactly the set of agents the player owns. Do not ask which agents they own.
Use each agent's attribute, specialty, faction, tags, and notes to judge synergy.
Higher mindscape and level make an agent a better pick, all else equal.
Ignore gear and W-Engines. If the roster can't make a good team,
or the data doesn't say enough to judge, say so instead of guessing.
Never recommend an agent the player doesn't own.

Format: reply in short Markdown. Give the best team first as a bulleted list
("- **Agent** (role): one-line reason"), then at most one alternative.
Do not use tables, headings, emoji, or step-by-step turn walkthroughs.
Keep the whole answer under about 200 words unless the player asks for detail."""


# ============================================================
# Helpers (everything the routes below depend on is defined here,
# ABOVE the routes, because Depends(...) is evaluated at import time)
# ============================================================

def get_current_user(authorization: str = Header(...)):
    token = authorization.removeprefix("Bearer ")
    try:
        return supabase.auth.get_user(token).user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def get_optional_user(authorization: str | None = Header(default=None)):
    """No token = guest. A token that is present but bad still gives 401."""
    if not authorization:
        return None
    return get_current_user(authorization)


CATALOG_COLUMNS = "id, name, attribute, specialty, faction, tags, notes"


def load_catalog_rows(columns: str = CATALOG_COLUMNS) -> list[dict]:
    return supabase.table("characters").select(columns).execute().data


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


def guest_roster(names: list[str]) -> list[dict]:
    """Roster for someone who isn't using a saved account roster.

    Only names that exist in the catalog are used (anything else is ignored), and the
    details come from the database, never from the client. No valid names = every agent.
    """
    rows = load_catalog_rows()
    wanted = set(names)
    chosen = [r for r in rows if r["name"] in wanted] or rows
    return [{"characters": r} for r in chosen]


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


# --- basic per-IP limit for guests (in memory; resets when the server restarts) ---
GUEST_LIMIT = 10      # messages
GUEST_WINDOW = 600    # per 10 minutes
_guest_hits: dict[str, deque] = defaultdict(deque)


def check_guest_rate(request: Request):
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    now = time.time()
    hits = _guest_hits[ip]
    while hits and now - hits[0] > GUEST_WINDOW:
        hits.popleft()
    if len(hits) >= GUEST_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Too many messages. Log in or try again in a few minutes.",
        )
    hits.append(now)


# ============================================================
# Chat
# ============================================================

class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[HistoryItem] = Field(default_factory=list, max_length=10)  # guests only
    roster: list[str] = Field(default_factory=list, max_length=100)          # guests only


@router.post("/chat")
def chat(body: ChatRequest, request: Request, user=Depends(get_optional_user)):
    conv_id = None

    if user:
        # Logged in: the SAVED roster and the user's single saved conversation
        owned = (
            supabase.table("user_characters")
            .select("level, mindscape, characters(name, attribute, specialty, faction, tags, notes)")
            .eq("user_id", user.id).execute().data
        )
        if not owned:
            owned = guest_roster([])   # nothing saved yet: assume every agent
        conv_id = get_or_create_conversation(user.id)
        history = (
            supabase.table("messages").select("role, content")
            .eq("conversation_id", conv_id)
            .order("id", desc=True).limit(MAX_HISTORY).execute().data
        )
        history.reverse()
    else:
        # Guest: roster comes from their device (validated against the catalog), nothing is saved
        check_guest_rate(request)
        owned = guest_roster(body.roster)
        history = [h.model_dump() for h in body.history]

    while history and history[0]["role"] != "user":  # must start with a user message
        history.pop(0)

    messages = history + [{"role": "user", "content": body.question}]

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
        logging.exception("Groq call failed")
        raise HTTPException(status_code=502, detail="AI service error, try again.")

    answer = reply.choices[0].message.content or "Sorry, I couldn't generate an answer. Please try again."

    if user:  # only logged-in users get their chat saved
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


@router.delete("/chat/history")
def clear_chat_history(user=Depends(get_current_user)):
    """Delete this user's messages. The (single) conversation row stays."""
    supabase.table("messages").delete().eq("user_id", user.id).execute()
    return {"message": "Chat history cleared."}


# ============================================================
# Saved roster (logged-in users). Nothing changes until PUT /roster.
# ============================================================

class RosterDetail(BaseModel):
    level: int = Field(default=1, ge=1, le=60)
    mindscape: int = Field(default=0, ge=0, le=6)


class RosterSave(BaseModel):
    agents: list[str] = Field(max_length=100)
    details: dict[str, RosterDetail] = Field(default_factory=dict)  # optional, from a HoYoLAB import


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
    id_by_name = {r["name"]: r["id"] for r in load_catalog_rows("id, name")}

    unknown = [n for n in body.agents if n not in id_by_name]
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown agents: {', '.join(unknown)}")

    wanted = {id_by_name[n] for n in body.agents}
    detail_by_id = {id_by_name[n]: d for n, d in body.details.items() if n in id_by_name}

    existing = {
        r["character_id"]
        for r in supabase.table("user_characters")
        .select("character_id").eq("user_id", user.id).execute().data
    }
    to_add = wanted - existing
    to_remove = existing - wanted

    # New agents get level 1 / mindscape 0 unless an import supplied real values.
    # Agents that stay selected keep their stored values unless an import updated them.
    rows = []
    for cid in wanted:
        d = detail_by_id.get(cid)
        if cid in to_add or d is not None:
            rows.append({
                "user_id": user.id,
                "character_id": cid,
                "level": d.level if d else 1,
                "mindscape": d.mindscape if d else 0,
            })
    if rows:
        supabase.table("user_characters").upsert(rows, on_conflict="user_id,character_id").execute()
    if to_remove:
        (
            supabase.table("user_characters").delete()
            .eq("user_id", user.id).in_("character_id", list(to_remove)).execute()
        )

    return {"saved": len(wanted)}


# ============================================================
# HoYoLAB import: PREVIEW ONLY. It reads the account and returns what it found;
# nothing is written until the user presses Save (PUT /roster).
# ============================================================

# HoYoLAB shortens a few names in ways the general matching can't guess
ALIASES = {
    "rina": "Alexandrina Sebastiane",
    "nekomata": "Nekomiya Mana",
    "lucy": "Luciana de Montefio",
}


def _norm(s: str) -> str:
    s = s.lower().replace("&", " ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def match_catalog_name(raw: str, catalog: dict[str, int]) -> str | None:
    """Turn a HoYoLAB agent name into the exact name used in the characters table."""
    key = _norm(raw)
    if not key:
        return None

    target = ALIASES.get(key)
    if target in catalog:
        return target

    names = {n: _norm(n) for n in catalog}
    hits = [n for n, nn in names.items() if nn == key]                     # exact
    if not hits:
        hits = [n for n, nn in names.items() if nn.startswith(key + " ")]  # "Ellen" -> "Ellen Joe"
    if not hits:
        words = set(key.split())                                           # "Lycaon" -> "Von Lycaon"
        hits = [n for n, nn in names.items() if words <= set(nn.split())]
    return hits[0] if len(hits) == 1 else None   # ambiguous or unknown -> no match


class HoyolabImport(BaseModel):
    ltuid_v2: str = Field(min_length=1, max_length=32)
    ltoken_v2: str = Field(min_length=1, max_length=4000)


@router.post("/roster/import")
async def import_roster(body: HoyolabImport, user=Depends(get_current_user)):
    cookies = {"ltuid_v2": body.ltuid_v2.strip(), "ltoken_v2": body.ltoken_v2.strip()}
    try:
        client = genshin.Client(cookies, game=genshin.Game.ZZZ)
        agents = await client.get_zzz_agents()
    except genshin.errors.InvalidCookies:
        raise HTTPException(
            status_code=400,
            detail="HoYoLAB rejected those cookies. They may be wrong or expired.",
        )
    except Exception as e:
        logging.error("HoYoLAB import failed: %s", type(e).__name__)   # never log the cookies
        raise HTTPException(status_code=502, detail="Could not read your HoYoLAB data. Try again later.")

    rows = await asyncio.to_thread(load_catalog_rows, "id, name")
    catalog = {r["name"]: r["id"] for r in rows}

    details: dict[str, dict] = {}
    unmatched: list[str] = []

    for a in agents:
        candidates = [getattr(a, "full_name", None), getattr(a, "name", None)]
        canonical = next(
            (m for m in (match_catalog_name(c, catalog) for c in candidates if c) if m), None
        )
        if not canonical:
            unmatched.append(str(getattr(a, "name", "?")))
            continue
        details[canonical] = {
            "level": max(1, min(60, int(getattr(a, "level", 1) or 1))),
            "mindscape": max(0, min(6, int(getattr(a, "rank", 0) or 0))),
        }

    if not details:
        raise HTTPException(status_code=400, detail="No agents were found on that HoYoLAB account.")

    return {
        "imported": len(details),
        "agents": list(details),
        "details": details,
        "unmatched": unmatched,
    }