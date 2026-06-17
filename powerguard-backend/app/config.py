from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BASE_DIR / ".env"
_DATA_DIR = _BASE_DIR / "data"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and `.env`."""

    PROJECT_NAME: str = "PowerGuard AI"
    PROJECT_VERSION: str = "1.0.0"

    # Database — SQLite by default (no Postgres install needed on Pi)
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_DATA_DIR / 'powerguard.db'}"
    DB_ECHO: bool = False

    # MQTT (Mosquitto on Raspberry Pi or LAN broker)
    MQTT_BROKER_HOST: str = Field(
        default="localhost",
        validation_alias=AliasChoices("MQTT_BROKER_HOST", "MQTT_BROKER"),
    )
    MQTT_BROKER_PORT: int = Field(
        default=1883,
        validation_alias=AliasChoices("MQTT_BROKER_PORT", "MQTT_PORT"),
    )
    MQTT_USERNAME: str | None = None
    MQTT_PASSWORD: str | None = None
    MQTT_KEEPALIVE: int = 60
    MQTT_TELEMETRY_TOPIC: str = "powerguard/sensors"
    MQTT_RELAY_COMMAND_TOPIC: str = "powerguard/relay/command"

    # Google Gemini API (Arabic diagnostic summaries)
    GEMINI_API_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    )
    # Use gemini-2.5-flash on free tier; older models (gemini-1.x, gemini-2.0-flash)
    # are removed or have zero quota on many AI Studio projects.
    GEMINI_MODEL: str = Field(
        default="gemini-2.5-flash",
        validation_alias=AliasChoices("GEMINI_MODEL"),
    )

    # Running mode: 'test' (simulation) or 'real' (live API)
    POWERGUARD_MODE: str = Field(
        default="test",
        validation_alias=AliasChoices("POWERGUARD_MODE"),
    )

    # HTTP / ASGI server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "*"

    # Socket.IO
    SOCKET_CORS_ALLOWED_ORIGINS: str = "*"

    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @field_validator("DATABASE_URL")
    @classmethod
    def ensure_async_driver(cls, value: str) -> str:
        """Normalize database URLs to async drivers."""
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        if value.startswith("sqlite:///") and "aiosqlite" not in value:
            return value.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        return value

    @property
    def data_dir(self) -> Path:
        return _DATA_DIR

    @property
    def cors_origins_list(self) -> list[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def socket_cors_origins_list(self) -> list[str]:
        if self.SOCKET_CORS_ALLOWED_ORIGINS.strip() == "*":
            return ["*"]
        return [
            origin.strip()
            for origin in self.SOCKET_CORS_ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
