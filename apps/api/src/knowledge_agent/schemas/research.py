"""Research question and cited answer schemas."""

from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ResearchQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=5000)
    library_ids: list[UUID] = Field(min_length=1, max_length=20)
    use_hosted_ai: bool = False

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Question must contain at least three non-space characters.")
        return value


class Citation(BaseModel):
    source_id: UUID
    document_id: UUID
    document_name: str
    page_number: int | None
    locator: str
    excerpt: str


class ResearchAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    insufficient_evidence: bool
    model: str
