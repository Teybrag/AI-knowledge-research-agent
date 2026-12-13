"""Source-grounded research endpoint."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from knowledge_agent.core.auth import Principal, get_current_principal
from knowledge_agent.core.config import get_settings
from knowledge_agent.db.session import get_db
from knowledge_agent.schemas.research import ResearchAnswer, ResearchQuestion
from knowledge_agent.services.research import answer_question
from knowledge_agent.services.workspaces import personal_workspace

router = APIRouter(prefix="/research", tags=["research"])


@router.get("/capabilities")
def research_capabilities() -> dict[str, bool]:
    """Tell the UI whether this deployment offers an opt-in hosted model."""
    return {"hosted_ai_enabled": get_settings().ai_backend == "vercel_gateway"}


@router.post("", response_model=ResearchAnswer)
def research(
    request: ResearchQuestion,
    http_request: Request,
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
        use_hosted_ai=request.use_hosted_ai,
        gateway_token=http_request.headers.get("x-vercel-oidc-token"),
    )
