from pydantic import BaseModel, Field


class IngestTextRequest(BaseModel):
    document_id: str = Field(..., description="ID документа из documents-service или код ГОСТа")
    title: str = Field(default="Документ", description="Название документа или ГОСТа")
    source_type: str = Field(default="gost", description="gost или road_doc")
    road_id: str | None = Field(default=None, description="UUID дороги (для road_doc)")
    text: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    road_id: str | None = Field(default=None, description="ID выбранной на карте дороги")
    top_k: int = Field(default=5, ge=1, le=12)
    session_id: str = Field(default="default")


class SourceChunk(BaseModel):
    document_id: str
    title: str
    source_type: str
    road_id: str | None = None
    page_num: int
    chunk_index: int
    content: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]


class IndexedDocumentInfo(BaseModel):
    document_id: str
    title: str
    source_type: str
    road_id: str | None = None
    chunks_count: int
