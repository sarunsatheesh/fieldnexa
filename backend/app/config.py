from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from typing import Optional


class Settings(BaseSettings):
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "fieldnexa_db"

    SECRET_KEY: str = "change-this-secret-key"
    ENCRYPTION_KEY: Optional[str] = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    ALLOWED_ORIGINS: str = ""

    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None
    GOOGLE_MAPS_ROUTES_API_KEY: SecretStr | None = None

    APP_NAME: str = "FieldNexa"
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="allow", protected_namespaces=())

    def allowed_origins(self) -> list[str]:
        configured = [origin.strip().rstrip("/") for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]
        if configured:
            return configured
        if self.ENVIRONMENT == "production":
            return [self.FRONTEND_URL.rstrip("/")]
        return [
            self.FRONTEND_URL.rstrip("/"),
            "http://localhost:5173", "http://127.0.0.1:5173",
            "http://localhost:5174", "http://localhost:5175", "http://localhost:8081",
            "http://localhost:4174", "http://localhost:19006", "http://127.0.0.1:4174",
        ]


settings = Settings()
