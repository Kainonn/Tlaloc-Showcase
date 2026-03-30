"""Permission checks for orchestrator actions."""


class PermissionService:
    """Applies minimal role gates for safe defaults."""

    allowed_chat_roles = {"visitor", "client", "admin", "operator"}

    def can_chat(self, role: str) -> bool:
        """Check if role can use chat endpoint."""
        return role in self.allowed_chat_roles
