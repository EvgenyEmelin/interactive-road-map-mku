from pydantic import BaseModel, Field


class IngestTextRequest(BaseModel):
    document_id: str = Field(..., description="ID документа из documents-service")
    text: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=3, ge=1, le=10)


class SourceChunk(BaseModel):
    document_id: str
    chunk_index: int
    content: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
