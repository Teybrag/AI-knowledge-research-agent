"""Document API schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    library_id: UUID
    original_filename: str
    mime_type: str
    status: str
    status_message: str | None
    page_count: int | None
    created_at: datetime
