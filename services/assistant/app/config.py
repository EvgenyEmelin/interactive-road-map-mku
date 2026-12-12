from shared.settings import BaseServiceSettings


class AssistantSettings(BaseServiceSettings):
    gigachat_credentials: str = ""
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_model: str = "GigaChat-2"
    gigachat_verify_ssl_certs: bool = False
    embedding_model_name: str = "intfloat/multilingual-e5-large"
    embedding_dim: int = 1024


settings = AssistantSettings()
