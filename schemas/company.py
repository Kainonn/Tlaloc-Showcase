"""Company schemas placeholders."""

from pydantic import BaseModel


class CompanyProfile(BaseModel):
    """Baseline company profile contract."""

    company_name: str
    industry: str | None = None
    website: str | None = None
