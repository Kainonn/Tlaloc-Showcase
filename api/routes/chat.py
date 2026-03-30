"""Chat routes."""

from fastapi import APIRouter

from orchestrator.engine import OrchestratorEngine
from schemas.chat import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])
engine = OrchestratorEngine()


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    """Expose the governed chat flow through the orchestrator."""
    return engine.handle_chat(payload)
