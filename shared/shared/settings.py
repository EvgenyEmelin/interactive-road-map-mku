from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseServiceSettings(BaseSettings):
    """Базовые настройки для всех сервисов. Каждый сервис может расширить."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    db_echo: bool = False
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
