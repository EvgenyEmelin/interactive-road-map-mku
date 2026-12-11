from shared.settings import BaseServiceSettings


class AssistantSettings(BaseServiceSettings):
    gigachat_auth_key: str = ""
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_model: str = "GigaChat"
    gigachat_verify_ssl: bool = False
    embedding_dim: int = 1024


settings = AssistantSettings()
