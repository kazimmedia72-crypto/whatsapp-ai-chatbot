import hashlib
import hmac
import json
from typing import Any, Dict, List

from fastapi import APIRouter, Request, Query, HTTPException, status

from app.config import get_settings
from app.logging_config import logger
from app.whatsapp import send_text_message
from app.gemini import generate_reply
from app.supabase_client import save_message, get_history

router = APIRouter()


def _verify_webhook_token(token: str) -> bool:
    settings = get_settings()
    if not settings.whatsapp_verify_token:
        logger.error("WHATSAPP_VERIFY_TOKEN not set; rejecting verification.")
        return False
    return hmac.compare_digest(token, settings.whatsapp_verify_token)


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_challenge: str = Query(..., alias="hub.challenge"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
):
    if hub_mode == "subscribe" and _verify_webhook_token(hub_verify_token):
        logger.info("Webhook verified successfully.")
        return int(hub_challenge)
    logger.warning("Webhook verification failed.")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


def _extract_messages(body: Dict[str, Any]) -> List[Dict[str, str]]:
    messages: List[Dict[str, str]] = []
    try:
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                if value.get("messaging_product") != "whatsapp":
                    continue
                for msg in value.get("messages", []):
                    if msg.get("type") != "text":
                        continue
                    contacts = value.get("contacts", [])
                    wa_id = ""
                    name = ""
                    if contacts:
                        profile = contacts[0].get("profile", {})
                        name = profile.get("name", "")
                        wa_id = contacts[0].get("wa_id", "")
                    text = msg.get("text", {}).get("body", "")
                    messages.append(
        {"phone": wa_id, "name": name, "text": text}
                    )
    except Exception as exc:
        logger.error("Error parsing webhook payload: %s", exc)
    return messages


@router.post("/webhook")
async def receive_webhook(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    logger.debug("Received webhook payload: %s", json.dumps(body)[:1000])

    messages = _extract_messages(body)
    if not messages:
        return {"status": "no_messages"}

    settings = get_settings()
    for msg in messages:
        phone = msg["phone"]
        text = msg["text"]
        if not phone or not text:
            continue

        logger.info("Incoming from %s: %s", phone, text[:80])

        save_message(phone, "user", text)
        history = get_history(phone)
        reply = generate_reply(history, text)
        save_message(phone, "assistant", reply)
        send_text_message(phone, reply)

    return {"status": "ok"}


@router.get("/health")
async def health():
    return {"status": "ok"}
