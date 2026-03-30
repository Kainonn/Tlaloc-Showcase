"""Routing decisions for orchestrator flows."""

from dataclasses import dataclass


@dataclass(slots=True)
class RouteDecision:
    """Routing output used by orchestrator engine."""

    flow: str
    agent_name: str
    task_type: str

    @property
    def route_name(self) -> str:
        """Backward-compatible alias for legacy callers."""
        return self.flow


class RouteRouter:
    """Resolves which internal flow should handle a request."""

    def route_chat(self, message: str, role: str = "visitor") -> RouteDecision:
        """Return role-aware route metadata for chat requests."""
        _ = message
        normalized_role = role.strip().lower()
        flow = "admin_query" if normalized_role in {"admin", "operator"} else "chat_visitor"
        return RouteDecision(
            flow=flow,
            agent_name="conversation_agent",
            task_type="chat",
        )

    def route_analyze_company(self) -> RouteDecision:
        """Return route metadata for company analysis requests."""
        return RouteDecision(
            flow="analyze_company",
            agent_name="company_analyzer_agent",
            task_type="analyze_company",
        )
