from typing import List, Dict, Optional
from app.config import get_settings
from app.logging_config import logger

try:
    from supabase import create_client, Client
except ImportError:  # pragma: no cover
    create_client = None
    Client = None


_client: Optional["Client"] = None


def _get_client() -> Optional["Client"]:
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        logger.warning("Supabase credentials not configured; persistence disabled.")
        return None
    if create_client is None:
        logger.warning("supabase package not installed; persistence disabled.")
        return None
    try:
        _client = create_client(
            settings.supabase_url, settings.supabase_service_role_key
        )
        logger.info("Supabase client initialized.")
    except Exception as exc:
        logger.error("Failed to initialize Supabase client: %s", exc)
        _client = None
    return _client


def save_message(phone_number: str, role: str, content: str) -> None:
    client = _get_client()
    if client is None:
        return
    try:
        client.table("wa_conversations").insert(
            {
                "phone_number": phone_number,
                "role": role,
                "content": content,
            }
        ).execute()
    except Exception as exc:
        logger.error("Failed to save message to Supabase: %s", exc)


def get_history(phone_number: str, limit: Optional[int] = None) -> List[Dict[str, str]]:
    client = _get_client()
    if client is None:
        return []
    if limit is None:
        limit = get_settings().conversation_history_limit
    try:
        result = (
            client.table("wa_conversations")
            .select("role,content")
            .eq("phone_number", phone_number)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        rows = result.data or []
        rows.reverse()
        return [{"role": r["role"], "content": r["content"]} for r in rows]
    except Exception as exc:
        logger.error("Failed to fetch conversation history: %s", exc)
        return []
