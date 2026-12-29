from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    redis_url: str
    database_url: str
    # Accept legacy .env files that still contain SECRET_KEY.
    secret_key: SecretStr | None = None
    ftc_api_username: str
    ftc_api_token: SecretStr
    ftc_api_season: int
    web_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    google_client_id: str
    google_client_secret: SecretStr
    google_redirect_uri: str

    github_client_id: str
    github_client_secret: SecretStr
    github_redirect_uri: str

    oauth_session_secret: SecretStr

    frontend_url: str
    production: bool

    firebase_credential_path: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
