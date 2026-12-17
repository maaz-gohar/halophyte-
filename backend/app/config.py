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
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./halophyte.db")
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "50"))
        self.data_mode = os.getenv("DATA_MODE", "demo")
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_publishable_key = os.getenv("SUPABASE_PUBLISHABLE_KEY")


settings = Settings()
