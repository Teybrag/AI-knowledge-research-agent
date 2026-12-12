"""Workspace-scoped document library routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from knowledge_agent.core.auth import Principal, get_current_principal
from knowledge_agent.db.models import Library
from knowledge_agent.db.session import get_db
from knowledge_agent.schemas.libraries import LibraryCreate, LibraryRead
from knowledge_agent.services.workspaces import personal_workspace

router = APIRouter(prefix="/libraries", tags=["libraries"])


@router.get("", response_model=list[LibraryRead])
def list_libraries(
    principal: Principal = Depends(get_current_principal), session: Session = Depends(get_db)
) -> list[Library]:
    workspace = personal_workspace(session, principal.user_id)
    return list(
        session.scalars(
            select(Library)
            .where(Library.workspace_id == workspace.id)
            .order_by(Library.created_at.desc())
        )
    )


@router.post("", response_model=LibraryRead, status_code=status.HTTP_201_CREATED)
def create_library(
    payload: LibraryCreate,
    principal: Principal = Depends(get_current_principal),
    session: Session = Depends(get_db),
) -> Library:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Library name cannot be blank.")
    workspace = personal_workspace(session, principal.user_id)
    library = Library(workspace_id=workspace.id, name=name, description=payload.description)
    session.add(library)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409, detail="A library with this name already exists."
        ) from exc
    session.refresh(library)
    return library
