"""Central orchestration engine."""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from agents.company_analyzer_agent import CompanyAnalyzerAgent
from agents.conversation_agent import ConversationAgent
from orchestrator.context_builder import ContextBuilder
from orchestrator.permissions import PermissionService
from orchestrator.router import RouteDecision, RouteRouter
from schemas.analysis import AnalyzeCompanyRequest, AnalyzeCompanyResponse
from schemas.chat import ChatRequest, ChatResponse


logger = logging.getLogger(__name__)


class OrchestratorEngine:
    """Coordinates routing, permissions and agent execution."""

    def __init__(self) -> None:
        self.router = RouteRouter()
        self.permissions = PermissionService()
        self.context_builder = ContextBuilder()
        self.conversation_agent = ConversationAgent()
        self.company_analyzer_agent = CompanyAnalyzerAgent()

    def handle_chat(self, payload: ChatRequest) -> ChatResponse:
        """Route chat payload to the corresponding conversational flow."""
        request_id = self._new_request_id()
        if not self.permissions.can_chat(payload.role):
            logger.info(
                "orchestrator_chat_denied request_id=%s role=%s",
                request_id,
                payload.role,
            )
            return ChatResponse(
                session_id=payload.session_id,
                role=payload.role,
                answer="Access denied for role.",
                route="denied",
            )

        decision: RouteDecision = self.router.route_chat(payload.message, role=payload.role)
        context = self.context_builder.build_context(
            session_id=payload.session_id,
            role=payload.role,
            flow=decision.flow,
            request_data=payload.model_dump(),
            context_signals={
                "intent": payload.message,
                "query_type": "chat",
                "language": self._detect_language(payload.message),
            },
        )
        context["request_id"] = request_id
        logger.info(
            "orchestrator_chat request_id=%s flow=%s agent_name=%s docs_count=%s docs=%s",
            request_id,
            decision.flow,
            decision.agent_name,
            len(context.get("selected_document_paths", [])),
            context.get("selected_document_paths", []),
        )
        agent_result = self._execute_agent(decision, context)
        answer = str(agent_result.get("answer", "Unable to build response with current context."))

        return ChatResponse(
            session_id=payload.session_id,
            role=payload.role,
            answer=answer,
            route=decision.flow,
        )

    def handle_company_analysis(
        self,
        payload: AnalyzeCompanyRequest,
        role: str = "visitor",
    ) -> AnalyzeCompanyResponse:
        """Execute company analysis flow from routing to agent output."""
        request_id = self._new_request_id()
        decision = self.router.route_analyze_company()
        request_data = payload.model_dump()
        context_signals = self._build_analyze_signals(request_data)
        context = self.context_builder.build_context(
            session_id=f"analyze-{payload.company_name.lower().replace(' ', '-')}",
            role=role,
            flow=decision.flow,
            request_data=request_data,
            context_signals=context_signals,
        )
        context["request_id"] = request_id
        logger.info(
            "orchestrator_analyze request_id=%s flow=%s agent_name=%s docs_count=%s docs=%s",
            request_id,
            decision.flow,
            decision.agent_name,
            len(context.get("selected_document_paths", [])),
            context.get("selected_document_paths", []),
        )

        result = self._execute_agent(decision, context)

        return AnalyzeCompanyResponse(
            matched_company=str(result.get("matched_company", payload.company_name)),
            confidence=float(result.get("confidence", 0.0)),
            summary=str(result.get("summary", "No summary available")),
            hypotheses=list(result.get("hypotheses", [])),
            opportunities=list(result.get("opportunities", [])),
            recommended_next_step=str(
                result.get("recommended_next_step", "No recommendation available")
            ),
        )

    def _execute_agent(
        self,
        decision: RouteDecision,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute routed agent with a uniform context contract."""
        if decision.agent_name == "company_analyzer_agent":
            return self.company_analyzer_agent.run(context)
        if decision.agent_name == "conversation_agent":
            return self.conversation_agent.run(context)
        raise ValueError(f"Unsupported agent: {decision.agent_name}")

    def _build_analyze_signals(self, request_data: dict[str, Any]) -> dict[str, Any]:
        """Extract selector signals from analysis payload with safe defaults."""
        signals: dict[str, Any] = {
            "query_type": "analysis",
            "intent": "analyze_company",
        }

        industry = request_data.get("industry")
        if industry:
            signals["industry"] = str(industry).strip().lower()

        product_hint = request_data.get("product_hint")
        if product_hint:
            signals["product_hint"] = str(product_hint).strip().lower()

        return signals

    def _new_request_id(self) -> str:
        """Generate a short request identifier for basic traceability."""
        return f"req-{uuid4().hex[:12]}"

    def _detect_language(self, message: str) -> str:
        """Detect user language for chat context with a lightweight heuristic."""
        text = message.strip().lower()
        spanish_markers = {
            "hola",
            "quiero",
            "necesito",
            "empresa",
            "operacion",
            "proceso",
            "gracias",
            "como",
            "qué",
        }
        if any(marker in text for marker in spanish_markers):
            return "es"
        return "en"
