import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Inventory & Purchase Management API"
    database_url: str = "postgresql+psycopg://inventory_user:inventory_password@localhost:5433/inventory_db"
    secret_key: str = "CHANGE_THIS_SECRET_KEY_BEFORE_DEPLOYMENT"
    access_token_minutes: int = 480
    admin_username: str = "admin"
    admin_password: str = "Admin@123"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
