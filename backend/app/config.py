from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str
    app_version: str
    database_url: str
    secret_key: str
    access_token_minutes: int
    admin_username: str
    admin_password: str
    admin_role: str
    cors_origins: str
    default_product_category: str
    default_product_unit_price: float
    default_product_quantity: int
    default_product_reorder_level: int
    default_product_is_active: bool
    dashboard_recent_transactions_limit: int
    transaction_history_limit: int

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
