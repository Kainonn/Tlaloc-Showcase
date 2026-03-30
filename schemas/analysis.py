"""Company analysis schemas."""

from pydantic import BaseModel, Field


class AnalyzeCompanyRequest(BaseModel):
    """Input payload for company analysis endpoint."""

    company_name: str = Field(..., min_length=2, examples=["Endex Labs"])
    city: str | None = Field(default=None, examples=["Monterrey"])
    website: str | None = Field(default=None, examples=["https://example.com"])
    industry: str | None = Field(default=None, examples=["health"])
    product_hint: str | None = Field(default=None, examples=["endexcare"])
    role: str = Field(default="visitor", examples=["visitor"])


class AnalyzeCompanyResponse(BaseModel):
    """Output payload for company analysis endpoint."""

    matched_company: str
    summary: str
    confidence: float
    hypotheses: list[str]
    opportunities: list[str]
    recommended_next_step: str
