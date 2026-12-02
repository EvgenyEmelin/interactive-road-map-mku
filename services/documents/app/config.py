from pydantic import Field

from shared.settings import BaseServiceSettings


class DocumentsSettings(BaseServiceSettings):
    roads_url: str = "http://roads:8000"
    minio_endpoint: str = Field(default="minio:9000")
    minio_access_key: str = Field(default="minio")
    minio_secret_key: str = Field(default="minio12345")
    minio_bucket: str = Field(default="road-documents")
    minio_secure: bool = Field(default=False)
    max_upload_bytes: int = Field(default=25 * 1024 * 1024)


settings = DocumentsSettings()
