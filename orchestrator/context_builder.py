"""Builds structured runtime context for orchestrator flows."""

from __future__ import annotations

from typing import Any

from knowledge.loader import KnowledgeLoader
from knowledge.selector import KnowledgeSelector
from schemas.chat import ChatRequest


class ContextBuilder:
    """Builds governed runtime context from role/flow and knowledge rules."""

    def __init__(self) -> None:
        self.selector = KnowledgeSelector()
        self.loader = KnowledgeLoader()

    def build_context(
        self,
        *,
        session_id: str,
        role: str,
        flow: str,
        request_data: dict[str, Any],
        context_signals: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Assemble role/flow context and selected markdown knowledge payloads."""
        signals = context_signals or {}
        selection = self.selector.select_documents(
            role=role,
            flow=flow,
            context_signals=signals,
        )
        documents = self.loader.load_documents(selection.document_paths)

        return {
            "session_id": session_id,
            "role": selection.role,
            "flow": selection.flow,
            "resolved_flow": selection.resolved_flow,
            "request_data": request_data,
            "context_signals": signals,
            "selected_document_paths": selection.document_paths,
            "selected_knowledge_documents": [doc.to_dict() for doc in documents],
            "memory": {
                "session": None,
                "long_term": None,
            },
            "prompt_references": {
                "role_prompt": None,
                "task_prompt": None,
            },
        }

    def build_chat_context(
        self,
        payload: ChatRequest,
        flow: str = "chat_visitor",
        context_signals: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate chat context from payload plus governed knowledge selection."""
        request_data = payload.model_dump()
        merged_signals = {
            "intent": request_data.get("message", ""),
            **(context_signals or {}),
        }
        return self.build_context(
            session_id=payload.session_id,
            role=payload.role,
            flow=flow,
            request_data=request_data,
            context_signals=merged_signals,
        )
