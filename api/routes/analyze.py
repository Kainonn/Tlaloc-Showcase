"""Company analysis routes."""

from fastapi import APIRouter
from fastapi import HTTPException

from orchestrator.engine import OrchestratorEngine
from schemas.analysis import AnalyzeCompanyRequest, AnalyzeCompanyResponse

router = APIRouter(tags=["analysis"])
engine = OrchestratorEngine()


@router.post("/analyze-company", response_model=AnalyzeCompanyResponse)
def analyze_company(payload: AnalyzeCompanyRequest) -> AnalyzeCompanyResponse:
    """Analyze a company using the orchestrator."""
    if not payload.company_name.strip():
        raise HTTPException(status_code=400, detail="company_name cannot be empty")

    try:
        return engine.handle_company_analysis(payload, role=payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
