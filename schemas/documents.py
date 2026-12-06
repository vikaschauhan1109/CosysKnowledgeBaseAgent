
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    filename: str
    status: Literal["extracted"]
    execution_rows: int
    screenshots: int
    rows_with_screenshots: int
    format_warnings: int
    knowledge_base_connected: bool = False

class DocumentSummary(BaseModel):
    document_id: UUID
    source_filename: str
    status: Literal["extracted"]
    step_count: int
    screenshot_count: int
    format_warning_count: int

class ExecutionStep(BaseModel):
    step_number: int = Field(ge=1)
    table_number: int = Field(ge=1)
    source_row_number: int = Field(ge=1)
    timestamp: str
    status_text: str
    status_icon_classes: list[list[str]]
    details: str
    screenshots: list[str]


class StoredDocumentManifest(DocumentSummary):
    steps: list[ExecutionStep]


class DocumentStepsResponse(BaseModel):
    document_id: UUID
    total: int
    offset: int
    limit: int
    has_more: bool
    steps: list[ExecutionStep]

class DocumentListResponse(BaseModel):
    total: int
    offset: int
    limit: int
    has_more: bool
    documents: list[DocumentSummary]