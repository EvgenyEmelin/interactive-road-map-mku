from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/auth_db"
    jwt_secret: str = "CHANGE_ME_SUPER_SECRET_KEY_32_CHARS_MIN"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Первый администратор создаётся автоматически при старте, если задан
    first_admin_email: str | None = "admin@roadatlas.local"
    first_admin_password: str | None = "admin12345"


settings = Settings()
