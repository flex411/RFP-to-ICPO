from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/icpo.db"
    SECRET_KEY: str = "icpo-secret-key-change-in-production-2024"
    SESSION_COOKIE_NAME: str = "icpo_session"
    SESSION_MAX_AGE: int = 86400 * 7  # 7 days

settings = Settings()
