from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Tennis Match Predictor API"
    database_url: str = "postgresql://postgres:postgres@localhost:5432/tennis_predictor"
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    admin_token: str
    # Comma-separated list of allowed CORS origins for the frontend SPA
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        extra = 'allow'

@lru_cache()
def get_settings():
    return Settings()
