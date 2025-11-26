# settings.py
import os
from dotenv import load_dotenv

load_dotenv()

class DatabaseSettings:
    url: str = os.getenv("DATABASE_URL")


class AuthSettings:
    secret_key: str = os.getenv("SECRET_KEY")
    algorithm: str = os.getenv("JWT_ALGORITHM")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))

class IngestionSettings:
    key: str = os.getenv("INGESTION_KEY")

class Settings:
    db: DatabaseSettings = DatabaseSettings()
    auth: AuthSettings = AuthSettings()
    ingestion: IngestionSettings = IngestionSettings()

settings = Settings()
