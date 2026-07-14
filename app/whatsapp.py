import httpx
from typing import Optional
from app.config import get_settings
from app.logging_config import logger


def send_text_message(to: str, text: str) -> Optional[dict]:
    settings = get_settings()
    if not settings.whatsapp_token or not settings.whatsapp_phone_number_id:
        logger.error("WhatsApp credentials not configured; cannot send message.")
        return None

    url = (
        f"https://graph.facebook.com/{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    }

    try:
        with httpx.Client(timeout=settings.request_timeout_seconds) as client:
            resp = client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            logger.error(
                "WhatsApp API error %s: %s", resp.status_code, resp.text
            )
            return None
        logger.info("Message sent to %s (status %s).", to, resp.status_code)
        return resp.json()
    except Exception as exc:
        logger.error("Failed to send WhatsApp message: %s", exc)
        return None
