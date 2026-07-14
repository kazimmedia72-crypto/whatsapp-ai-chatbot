from typing import List, Dict
from google import genai
from google.genai import types
from app.config import get_settings
from app.logging_config import logger

_client = None


def _get_client() -> genai.Client | None:
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    if not settings.gemini_api_key:
        logger.warning("GEMINI_API_KEY not set; AI responses disabled.")
        return None
    try:
        _client = genai.Client(api_key=settings.gemini_api_key)
        logger.info("Google Gemini client initialized.")
    except Exception as exc:
        logger.error("Failed to initialize Gemini client: %s", exc)
        _client = None
    return _client


def generate_reply(history: List[Dict[str, str]], user_message: str) -> str:
    settings = get_settings()
    client = _get_client()
    if client is None:
        return "I'm sorry, the AI service is not configured right now. Please contact the administrator."

    try:
        contents: List[types.Content] = []
        for msg in history:
            role = msg.get("role", "user")
            text = msg.get("content", "")
            gemini_role = "user" if role == "user" else "model"
            contents.append(types.Content(role=gemini_role, parts=[types.Part(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

        config = types.GenerateContentConfig(
            system_instruction=settings.gemini_system_instruction,
        )

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=config,
        )
        text = getattr(response, "text", "") or ""
        if not text:
            logger.warning("Gemini returned empty response.")
            return "I'm sorry, I couldn't generate a response. Please try again."
        return text[: settings.max_message_chars]
    except Exception as exc:
        logger.error("Gemini generation failed: %s", exc)
        return "I'm sorry, I encountered an error processing your request. Please try again later."
