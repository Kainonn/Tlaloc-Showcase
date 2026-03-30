"""Diagnostic agent placeholder."""

from agents.base_agent import BaseAgent


class DiagnosticAgent(BaseAgent):
    """Reserved for deeper business diagnostics in future phases."""

    def run(self, *args, **kwargs) -> dict[str, str]:
        return {"status": "not_implemented", "phase": "future"}
