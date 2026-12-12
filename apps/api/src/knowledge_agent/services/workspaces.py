"""Workspace lookup and creation."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from knowledge_agent.db.models import Workspace, WorkspaceMember


def personal_workspace(session: Session, user_id: UUID) -> Workspace:
    membership = session.scalar(
        select(WorkspaceMember).where(WorkspaceMember.auth_user_id == user_id).limit(1)
    )
    if membership is not None:
        return membership.workspace

    workspace = Workspace(name="Personal workspace")
    session.add(workspace)
    session.flush()
    session.add(WorkspaceMember(workspace_id=workspace.id, auth_user_id=user_id, role="owner"))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        membership = session.scalar(
            select(WorkspaceMember).where(WorkspaceMember.auth_user_id == user_id).limit(1)
        )
        if membership is None:
            raise
        return membership.workspace
    session.refresh(workspace)
    return workspace
