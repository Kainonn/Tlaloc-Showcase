"""Summary store placeholder."""


class SummaryStore:
    """Stores lightweight summaries by key."""

    def __init__(self) -> None:
        self._summaries: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._summaries.get(key)

    def set(self, key: str, summary: str) -> None:
        self._summaries[key] = summary
