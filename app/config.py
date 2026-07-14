import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Server
    host: str = "0.0.0.0"
    port: int = int(os.getenv("PORT", "8080"))
    log_level: str = "INFO"

    # Meta WhatsApp Cloud API
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_business_account_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_api_version: str = "v21.0"

    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    gemini_system_instruction: str = (
        "You are a helpful, friendly WhatsApp assistant. "
        "Keep replies concise (under 1000 characters) and suitable for SMS-style chat. "
        "Do not use markdown formatting."
    )
    conversation_history_limit: int = 20

    # Supabase
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_anon_key: str = ""

    # Misc
    request_timeout_seconds: int = 30
    max_message_chars: int = 4000


@lru_cache
def get_settings() -> Settings:
    return Settings()
