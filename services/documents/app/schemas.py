import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    road_id: uuid.UUID
    title: str
    filename: str
    content_type: str
    size_bytes: int
    doc_type: str
    uploaded_at: datetime
