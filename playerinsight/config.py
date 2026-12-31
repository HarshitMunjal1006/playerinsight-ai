"""Reads settings from the environment so no secret lives in the code."""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str = field(repr=False)  # repr=False keeps the key out of logs
    model: str
    database_path: str
    provider: str = "openai"

    @property
    def demo_mode(self) -> bool:
        return not self.api_key


def load_settings() -> Settings:
    load_dotenv()
    database = os.getenv("DATABASE_PATH", "").strip() or "data/playerinsight.db"
    gemini = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini:  # a Gemini key takes priority over an OpenAI key
        model = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.6-flash"
        return Settings(gemini, model, database, "gemini")
    return Settings(
        api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        model=os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4-mini",
        database_path=database,
    )
