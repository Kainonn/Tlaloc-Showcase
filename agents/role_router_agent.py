"""Role router agent placeholder."""

from agents.base_agent import BaseAgent


class RoleRouterAgent(BaseAgent):
    """Maps user role into internal route intent."""

    def run(self, role: str) -> str:
        return role.lower().strip()
