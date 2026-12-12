"""Source-grounded research endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from knowledge_agent.core.auth import Principal, get_current_principal
from knowledge_agent.db.session import get_db
from knowledge_agent.schemas.research import ResearchAnswer, ResearchQuestion
from knowledge_agent.services.research import answer_question
from knowledge_agent.services.workspaces import personal_workspace

router = APIRouter(prefix="/research", tags=["research"])


@router.post("", response_model=ResearchAnswer)
def research(
    request: ResearchQuestion,
    principal: Principal = Depends(get_current_principal),
    session: Session = Depends(get_db),
) -> dict:
    workspace = personal_workspace(session, principal.user_id)
    return answer_question(
        session,
        workspace_id=workspace.id,
        owner_user_id=principal.user_id,
        library_ids=request.library_ids,
        question=request.question.strip(),
    )
