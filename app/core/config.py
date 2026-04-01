import logging
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import List

class Settings(BaseSettings):
    # Reads all values from environment variables and .env file
    model_config = SettingsConfigDict(env_file=".env")

    app_name: str = "DevLink"
    app_version: str = "1.0.0"
    debug: bool = False
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    database_url: str = "sqlite:///./devlink.db"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:8000"]
    rate_limit_per_minute: int = 30
    cache_ttl: int = 300

    @field_validator('ALLOWED_ORIGINS', mode='before')
    @classmethod
    def parse_allowed_origins(cls, v):
        if isinstance(v, str):
            # Parse JSON string from env
            import json
            return json.loads(v)
        return v

# Export a singleton
settings = Settings()