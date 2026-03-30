"""In-memory session store for phase one."""

from __future__ import annotations


class SessionStore:
    """Stores session-scoped context in memory."""

    def __init__(self) -> None:
        self._data: dict[str, list[dict[str, str]]] = {}

    def _build_key(self, session_id: str, role: str) -> str:
        """Build composite key to isolate context by role and session."""
        normalized_session = session_id.strip() or "anonymous"
        normalized_role = role.strip().lower() or "visitor"
        return f"{normalized_role}:{normalized_session}"

    def get_history(
        self,
        *,
        session_id: str,
        role: str,
        max_messages_per_role: int = 5,
    ) -> list[dict[str, str]]:
        """Return bounded conversation history for session-role key."""
        key = self._build_key(session_id=session_id, role=role)
        history = list(self._data.get(key, []))
        if max_messages_per_role <= 0:
            return []

        user_items = [item for item in history if item.get("role") == "user"]
        assistant_items = [item for item in history if item.get("role") == "assistant"]
        kept_users = user_items[-max_messages_per_role:]
        kept_assistants = assistant_items[-max_messages_per_role:]

        keep_ids = {id(item) for item in kept_users + kept_assistants}
        return [item for item in history if id(item) in keep_ids]

    def append_turn(
        self,
        *,
        session_id: str,
        role: str,
        user_message: str,
        assistant_message: str,
        max_messages_per_role: int = 5,
    ) -> None:
        """Append user+assistant messages and trim oldest entries by role count."""
        key = self._build_key(session_id=session_id, role=role)
        history = list(self._data.get(key, []))

        if user_message.strip():
            history.append({"role": "user", "content": user_message.strip()})
        if assistant_message.strip():
            history.append({"role": "assistant", "content": assistant_message.strip()})

        if max_messages_per_role > 0:
            user_seen = 0
            assistant_seen = 0
            trimmed: list[dict[str, str]] = []
            for item in reversed(history):
                item_role = item.get("role")
                if item_role == "user":
                    if user_seen >= max_messages_per_role:
                        continue
                    user_seen += 1
                elif item_role == "assistant":
                    if assistant_seen >= max_messages_per_role:
                        continue
                    assistant_seen += 1
                trimmed.append(item)
            history = list(reversed(trimmed))

        self._data[key] = history

    def get(self, session_id: str) -> dict:
        """Backward-compatible getter."""
        history = self._data.get(session_id, [])
        return {"history": history}

    def set(self, session_id: str, payload: dict) -> None:
        """Backward-compatible setter."""
        history = payload.get("history", []) if isinstance(payload, dict) else []
        if isinstance(history, list):
            self._data[session_id] = history

    def clear(self) -> None:
        """Clear all in-memory session data."""
        self._data.clear()
