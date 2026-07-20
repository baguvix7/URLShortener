"""
config.py
---------
Centralised settings loaded from the .env file.
All other modules import from here — no os.getenv() scattered across the codebase.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide configuration.

    Values are read from the .env file at startup. Any variable can be
    overridden by setting the corresponding environment variable directly,
    which makes Docker / cloud deployments straightforward.
    """

    database_url: str = "sqlite:///./shortener.db"
    short_code_length: int = 6

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Single shared instance — import this everywhere
settings = Settings()
