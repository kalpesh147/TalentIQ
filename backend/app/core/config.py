from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_name: str = "TalentIQ"
    environment: str = "development"
    debug: bool = True

    # --- Infrastructure (matches docker-compose.yml) ---
    database_url: str = (
        "postgresql+asyncpg://talentiq:talentiq_dev@localhost:5433/talentiq"
    )
    redis_url: str = "redis://localhost:6379/0"
    upload_dir: str = "uploads/resumes"
    github_token: str = ""

    # --- Auth ---
    # Dev-only default. Override JWT_SECRET in .env for anything real.
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # --- CORS (frontend dev servers) ---
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # --- LLM (Groq free tier) ---
    groq_api_key: str = ""
    llm_model_strong: str = "openai/gpt-oss-120b"  # hard reasoning
    llm_model_fast: str = "openai/gpt-oss-20b"  # cheap, simple tasks
    llm_max_retries: int = 4


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
