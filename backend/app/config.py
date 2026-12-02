from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    db_engine: str = "sqlite"
    sqlite_db_path: str = "data/inventory.db"

    oracle_user: str = "system"
    oracle_password: str = "1234"
    oracle_dsn: str = "localhost:1521/XE"

    seed_demo_data: bool = True
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_sqlite_path(self) -> Path:
        path = Path(self.sqlite_db_path)
        if not path.is_absolute():
            return BASE_DIR / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
