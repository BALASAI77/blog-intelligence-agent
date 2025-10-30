import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class Settings:
    ENV: str = os.getenv("ENV", "development")
    API_KEY: Optional[str] = os.getenv("API_KEY")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-this-in-prod")
    JWT_ALG: str = os.getenv("JWT_ALG", "HS256")

    # LLM providers
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")  # gemini | openai
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-1.5-flash")

    TIMEOUT_SECONDS: int = int(os.getenv("TIMEOUT_SECONDS", "60"))
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))

settings = Settings()
