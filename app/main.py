from fastapi import FastAPI
from app.webhook import router
from app.logging_config import logger


def create_app() -> FastAPI:
    app = FastAPI(
        title="WhatsApp AI Chatbot",
        description="FastAPI webhook server for Meta WhatsApp Cloud API + Google Gemini AI.",
        version="1.0.0",
    )
    app.include_router(router)
    logger.info("FastAPI application initialized.")
    return app


app = create_app()
