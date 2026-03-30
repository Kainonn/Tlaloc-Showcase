# Analyze Company Release Criteria

Status note:
- This criteria set documents analyze-company release readiness for the v0.1.0 baseline.
- Current stable project reference is `v0.3.0` (`docs/releases/v0.3.0.md`).

Scope:
- Defines minimum quality gates to consider `analyze-company` stable before v0.2.0.

Evaluation scale:
- `covered_by`: `test`, `manual`, or `both`.
- Status should be reviewed per release cycle.

## 1. Correctness

| Criterion | Description | How to verify | covered_by |
|---|---|---|---|
| Stable response schema | Endpoint always returns frozen fields and valid types | Run unit tests for engine/analyzer + sample API calls | both |
| Required request behavior | `company_name` enforced, optional fields handled safely | Unit tests + endpoint checks with partial payloads | both |
| Routing correctness | Analyze always resolves to analyze flow and analyzer agent | Router unit tests | test |

## 2. Consistency

| Criterion | Description | How to verify | covered_by |
|---|---|---|---|
| Heuristic source of truth | Core classification/product mapping is deterministic | Analyzer unit tests + case review | both |
| No product contradiction from LLM | Refinement cannot introduce out-of-map products | Analyzer refinement contradiction test | test |
| Non-generic narrative quality | Summary/hypotheses/opportunities remain specific and structured | Manual case walkthroughs | manual |

## 3. Resilience

| Criterion | Description | How to verify | covered_by |
|---|---|---|---|
| Fallback on LLM failure | If LLM fails/invalid, heuristic output is returned | Analyzer fallback tests (no llm / invalid llm) | test |
| Endpoint stability under refinement off | Works with `ENABLE_COMPANY_LLM_REFINEMENT=false` | Container run with env disabled | both |
| Error containment | Invalid internal refinement does not break API shape | Analyzer validation tests | test |

## 4. Observability

| Criterion | Description | How to verify | covered_by |
|---|---|---|---|
| Request trace id | Every analyze execution emits `request_id` | Engine log test + manual log inspection | both |
| Flow trace | Log includes `flow` value | Engine log test + manual log inspection | both |
| Agent trace | Log includes `agent_name` value | Engine log test + manual log inspection | both |
| Knowledge trace | Log includes `docs_count` and selected docs | Engine log test + manual log inspection | both |

## 5. Product Fit

| Criterion | Description | How to verify | covered_by |
|---|---|---|---|
| Health fit | Health-like input maps to EndexCare | Selector/analyzer tests + manual case | both |
| Retail fit | Retail-like input maps to EndexPOS | Selector tests + manual case | both |
| Logistics fit | Logistics input maps to EndexTrack | Selector tests + manual case | both |
| Education fit | Education input maps to EndexSchool | Selector tests + manual case | both |
| Concrete/industrial fit | Concrete input maps to EndexMix | Selector tests + manual case | both |
| B2B fit | B2B input maps to EndexAgents and/or EndexERP | Selector/analyzer tests + manual case | both |
| Fragmented ops fit | Fragmented/ERP-ish signal can map to EndexERP | Analyzer tests + manual case | both |

## 6. Release Decision Rule

`analyze-company` is considered release-ready for current phase when:
- All relevant automated tests pass in containerized environment.
- Manual checks complete for all required representative cases.
- No schema regressions are found.
- Fallback behavior is confirmed in at least one failure simulation.
- Observability fields are present in logs for sampled runs.

If any critical criterion fails in `Correctness`, `Resilience`, or `Observability`, release is blocked.

## 7. Coverage Status Update (v0.1.0 Heuristic Hardening)

Status update scope:
- This section updates evidence status only.
- Criteria definitions above remain unchanged.

Updated evidence:
- `Fragmented ops fit`: now passing with explicit EndexERP favoring behavior when fragmented/ERP-like signals apply (manual result + analyzer tests).
- `Non-generic narrative quality` in critical fragmented case: now passing with operationally specific summary/hypotheses/opportunities.
- `Recommended next step` operational meaning in fragmented case: now passing with explicit operational-structure evaluation and phased ERP rollout direction.
