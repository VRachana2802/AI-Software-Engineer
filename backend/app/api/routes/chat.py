"""Assistant endpoints: chat about a repository, read and clear the memory."""
from fastapi import APIRouter, HTTPException, Response, status

from app.agents.assistant.llm import LLMNotConfiguredError
from app.api.deps import CurrentUser, DbSession
from app.api.routes.repositories import _get_owned_repository
from app.core.logging import get_logger
from app.rag.store import IndexNotFoundError
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.chat import ChatRequest, ChatResponse, MessageResponse
from app.services.assistant_service import AssistantService

logger = get_logger(__name__)

router = APIRouter(prefix="/repositories", tags=["assistant"])


@router.post("/{repository_id}/chat", response_model=ChatResponse)
async def chat(
    repository_id: str, payload: ChatRequest, current_user: CurrentUser, db: DbSession
) -> ChatResponse:
    repo, _ = await _get_owned_repository(repository_id, current_user, db)
    if repo.indexed_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Repository has not been indexed yet")
    if payload.task == "review" and not payload.diff:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A review needs a diff")

    service = AssistantService(ConversationRepository(db))
    try:
        state = await service.chat(repo, payload.message, payload.task, payload.diff)
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except IndexNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - model or network failure
        logger.exception("Assistant request failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service request failed; check the server log",
        ) from exc

    return ChatResponse(task=state["task"], answer=state["answer"], sources=state["context"])


@router.get("/{repository_id}/chat", response_model=list[MessageResponse])
async def history(repository_id: str, current_user: CurrentUser, db: DbSession) -> list[MessageResponse]:
    await _get_owned_repository(repository_id, current_user, db)
    messages = await ConversationRepository(db).recent(repository_id, 100)
    return [MessageResponse.model_validate(m) for m in messages]


@router.delete("/{repository_id}/chat", status_code=status.HTTP_204_NO_CONTENT)
async def clear_history(repository_id: str, current_user: CurrentUser, db: DbSession) -> Response:
    await _get_owned_repository(repository_id, current_user, db)
    conversations = ConversationRepository(db)
    await conversations.clear(repository_id)
    await conversations.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
