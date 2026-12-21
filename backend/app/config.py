import os
from dotenv import load_dotenv

load_dotenv()


def as_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if origin.strip()
        ]
        self.app_env = os.getenv("APP_ENV", "development").strip().lower()
        self.database_url = os.getenv("DATABASE_URL")
        if self.app_env != "test" and not self.database_url:
            raise RuntimeError(
                "DATABASE_URL is required unless APP_ENV=test. "
                "Set the Supabase PostgreSQL Session pooler URL."
            )
        if self.app_env == "test" and not self.database_url:
            self.database_url = "sqlite:///./halophyte-test.db"
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "50"))
        self.read_only = as_bool(os.getenv("READ_ONLY"), True)
        self.admin_api_key = os.getenv("ADMIN_API_KEY")
        self.demo_seed = as_bool(os.getenv("DEMO_SEED"), False)
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_publishable_key = os.getenv("SUPABASE_PUBLISHABLE_KEY")


settings = Settings()
