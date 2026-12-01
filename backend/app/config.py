import logging
import os
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

DEV_SECRET = "dev-only-secret-change-me-before-deploying"


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./mindlattice.db"
    llm_provider: str = "mock"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-5"
    seed_demo_data: bool = True
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5173"])
    secret_key: str = DEV_SECRET
    token_ttl_minutes: int = 60 * 24 * 7
    teacher_email: str = ""
    teacher_password: str = ""
    allow_registration: bool = True


def get_settings() -> Settings:
    settings = Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./mindlattice.db"),
        llm_provider=os.getenv("LLM_PROVIDER", "mock"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
        seed_demo_data=_flag("SEED_DEMO_DATA", "true"),
        cors_origins=_split(os.getenv("CORS_ORIGINS", "http://localhost:5173")),
        secret_key=os.getenv("SECRET_KEY", DEV_SECRET),
        token_ttl_minutes=int(os.getenv("TOKEN_TTL_MINUTES", str(60 * 24 * 7))),
        teacher_email=os.getenv("TEACHER_EMAIL", ""),
        teacher_password=os.getenv("TEACHER_PASSWORD", ""),
        allow_registration=_flag("ALLOW_REGISTRATION", "true"),
    )
    if settings.secret_key == DEV_SECRET:
        logger.warning("SECRET_KEY is not set, using the dev default. Don't do this in production.")
    return settings
