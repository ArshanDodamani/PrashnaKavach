import os
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseModel):
    PROJECT_NAME: str = "PrashnaKavach"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api"

    # JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "prashnakavach-jwt-secret-change-me-in-prod-2026")
    ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # KMS Master Key
    MASTER_KMS_KEY_HEX: str = os.getenv(
        "MASTER_KMS_KEY_HEX",
        "4f8a3c8e9b21d5a7e6f10c9b4e3d2a1f8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e"
    )

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./prashnakavach.db")

    # Exam schedule
    EXAM_DATE: str = os.getenv("EXAM_DATE", "2026-12-18")
    EXAM_TIME: str = os.getenv("EXAM_TIME", "14:00")
    T_MINUS_RELEASE_MINUTES: int = int(os.getenv("T_MINUS_RELEASE_MINUTES", "40"))
    MAX_HISTORICAL_REUSE_RATIO: float = float(os.getenv("MAX_HISTORICAL_REUSE_RATIO", "0.20"))

settings = Settings()
