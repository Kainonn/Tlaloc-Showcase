"""Company context store placeholder."""


class CompanyStore:
    """Stores company context snapshots for future persistence."""

    def __init__(self) -> None:
        self._companies: dict[str, dict] = {}

    def get(self, company_name: str) -> dict:
        return self._companies.get(company_name, {})

    def set(self, company_name: str, payload: dict) -> None:
        self._companies[company_name] = payload
