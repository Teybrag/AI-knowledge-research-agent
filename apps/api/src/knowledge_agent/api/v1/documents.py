"""Upload and monitor PDF/DOCX documents."""

from __future__ import annotations

import hashlib
from pathlib import PurePath
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from knowledge_agent.core.auth import Principal, get_current_principal
from knowledge_agent.core.config import get_settings
from knowledge_agent.db.models import Document, DocumentVersion, IngestionJob, Library
from knowledge_agent.db.session import get_db
from knowledge_agent.schemas.documents import DocumentRead
from knowledge_agent.services.local_storage import get_storage
from knowledge_agent.services.workspaces import personal_workspace

router = APIRouter(prefix="/libraries/{library_id}/documents", tags=["documents"])

MIME_BY_EXTENSION = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def detect_file_type(filename: str, data: bytes) -> str:
    extension = PurePath(filename).suffix.lower()
    mime_type = MIME_BY_EXTENSION.get(extension)
    if mime_type == "application/pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("The file extension says PDF, but the file signature does not.")
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        if not data.startswith(b"PK\x03\x04"):
            raise ValueError(
                "The file extension says DOCX, but the file is not a valid Office archive."
            )
    if mime_type is None:
        raise ValueError("Choose a PDF or DOCX file.")
    return mime_type


def _library_for_user(session: Session, library_id: UUID, workspace_id: UUID) -> Library:
    library = session.scalar(
        select(Library).where(Library.id == library_id, Library.workspace_id == workspace_id)
    )
    if library is None:
        raise HTTPException(status_code=404, detail="Library not found.")
    return library


@router.post("", response_model=DocumentRead, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    library_id: str,
    file: UploadFile = File(...),
    principal: Principal = Depends(get_current_principal),
    session: Session = Depends(get_db),
) -> Document:
    try:
        parsed_library_id = UUID(library_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Library not found.") from exc

    workspace = personal_workspace(session, principal.user_id)
    library = _library_for_user(session, parsed_library_id, workspace.id)
    data = await file.read(get_settings().max_upload_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail="The file exceeds the 20 MB upload limit.")
    raw_filename = (file.filename or "document").replace("\\", "/")
    filename = raw_filename.rsplit("/", maxsplit=1)[-1][:255]
    try:
        mime_type = detect_file_type(filename, data)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    file_hash = hashlib.sha256(data).hexdigest()
    duplicate = session.scalar(
        select(Document).where(Document.library_id == library.id, Document.sha256 == file_hash)
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This file is already in the library.",
                "document_id": str(duplicate.id),
            },
        )

    document_id = uuid4()
    storage_key = (
        f"workspaces/{workspace.id}/documents/{document_id}{PurePath(filename).suffix.lower()}"
    )
    storage = get_storage()
    await run_in_threadpool(storage.save, storage_key, data)
    document = Document(
        id=document_id,
        library_id=library.id,
        original_filename=filename,
        storage_key=storage_key,
        sha256=file_hash,
        mime_type=mime_type,
        status="queued",
    )
    version = DocumentVersion(
        document=document,
        version=1,
        parser_version="text-extraction-v1",
        embedding_model=get_settings().embedding_model_name,
    )
    job = IngestionJob(document_version=version, status="queued")
    session.add_all([document, version, job])
    try:
        session.commit()
        session.refresh(document)
    except IntegrityError as exc:
        session.rollback()
        await run_in_threadpool(storage.delete, storage_key)
        raise HTTPException(
            status_code=409,
            detail="This file is already in the library.",
        ) from exc
    except Exception:
        session.rollback()
        await run_in_threadpool(storage.delete, storage_key)
        raise
    if get_settings().ingestion_queue == "vercel":
        try:
            from vercel.queue import send

            await send("document-ingestion", {"job_id": str(job.id)}, idempotency_key=str(job.id))
        except Exception as exc:
            session.delete(document)
            session.commit()
            await run_in_threadpool(storage.delete, storage_key)
            raise HTTPException(
                status_code=503,
                detail="The document queue is unavailable. Please retry the upload.",
            ) from exc
    return document


@router.get("", response_model=list[DocumentRead])
def list_documents(
    library_id: str,
    principal: Principal = Depends(get_current_principal),
    session: Session = Depends(get_db),
) -> list[Document]:
    try:
        parsed_library_id = UUID(library_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Library not found.") from exc
    workspace = personal_workspace(session, principal.user_id)
    _library_for_user(session, parsed_library_id, workspace.id)
    return list(
        session.scalars(
            select(Document)
            .where(Document.library_id == parsed_library_id)
            .order_by(Document.created_at.desc())
        )
    )
