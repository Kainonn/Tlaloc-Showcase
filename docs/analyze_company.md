# Analyze Company Flow (v0.1.0 Freeze)

Status note:
- This document captures the frozen analyze-company baseline from v0.1.0.
- Current stable project reference is `v0.3.0` (`docs/releases/v0.3.0.md`).

## 1. Purpose

`POST /analyze-company` is Tláloc's first production-style analysis flow.

What it does today:
- Receives a normalized company payload.
- Builds governed context (`role + flow + knowledge`).
- Runs `company_analyzer_agent` with heuristics-first analysis.
- Optionally refines narrative fields with controlled LLM.
- Returns a stable, structured API contract.

Why it exists:
- Provide a deterministic and testable analysis baseline before full conversational mode.
- Validate architecture boundaries (API -> orchestrator -> context -> knowledge -> agent).

Scope covered in v0.1.0:
- Company diagnostics and product-fit direction for common verticals.
- Controlled refinement quality improvements with hard fallback.
- Conversation agent work was out of scope for this freeze and was promoted in v0.2.0.

## 2. Request Contract

Endpoint:
- `POST /analyze-company`

Schema source:
- `schemas/analysis.py`

### Required fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `company_name` | `str` | yes | minimum length: 2 |

### Optional fields

| Field | Type | Default | Notes |
|---|---|---|---|
| `city` | `str | null` | `null` | city/location hint |
| `website` | `str | null` | `null` | digital presence signal |
| `industry` | `str | null` | `null` | explicit vertical hint |
| `product_hint` | `str | null` | `null` | explicit product hint |
| `role` | `str` | `visitor` | used by context governance |

## 3. Response Contract (Frozen)

Schema source:
- `schemas/analysis.py`

### Exact shape

```json
{
  "matched_company": "string",
  "summary": "string",
  "confidence": 0.0,
  "hypotheses": ["string"],
  "opportunities": ["string"],
  "recommended_next_step": "string"
}
```

### Field meaning

| Field | Type | Required | Meaning |
|---|---|---|---|
| `matched_company` | `str` | yes | normalized target company name |
| `confidence` | `float` | yes | bounded confidence score from heuristic signals |
| `summary` | `str` | yes | executive analysis summary |
| `hypotheses` | `list[str]` | yes | structured hypotheses based on detected signals |
| `opportunities` | `list[str]` | yes | concrete opportunities and product-fit direction |
| `recommended_next_step` | `str` | yes | single next action recommendation |

### Heuristic fields vs LLM-refined fields

Heuristic source of truth:
- `matched_company`
- `confidence`
- internal observations/signals
- industry inference
- problem classification
- product mapping

Narrative fields eligible for LLM refinement:
- `summary`
- `hypotheses`
- `opportunities`
- `recommended_next_step`

Note:
- Internal `observations` remain in agent internal output for traceability, but are not part of API response.

## 4. Heuristics vs LLM Rules

Principle:
- heuristics first, LLM second.

Hard constraints:
- LLM does not decide routing.
- LLM does not decide flow.
- LLM does not select documents.
- LLM does not replace core classification.
- LLM cannot introduce products outside heuristic mapping.

Conflict policy:
- If LLM contradicts heuristic product mapping, heuristic prevails and refinement is rejected.

## 5. Fallback Rules

Fallback activates when any of the following occurs:
- LLM refinement disabled by config (`ENABLE_COMPANY_LLM_REFINEMENT=false`).
- LLM endpoint call fails/timeout/error.
- LLM response is non-JSON or malformed.
- LLM response misses required keys.
- LLM response has invalid types/empty lists.
- LLM response mentions disallowed products.

Fallback behavior:
- Return full heuristic output.
- Preserve response schema.
- Keep endpoint operational with no runtime break.

## 6. Internal Pipeline

Real pipeline:

`POST /analyze-company`
-> `api/routes/analyze.py`
-> `orchestrator/engine.py`
-> `orchestrator/context_builder.py`
-> `knowledge/selector.py`
-> `knowledge/loader.py`
-> `agents/company_analyzer_agent.py`
-> `AnalyzeCompanyResponse`

## 7. Example Request/Response

### Example request

```json
{
  "company_name": "Clinica Norte",
  "city": "Monterrey",
  "website": "https://clinicanorte.example",
  "industry": "health",
  "product_hint": "endexcare",
  "role": "visitor"
}
```

### Example response

```json
{
  "matched_company": "Clinica Norte",
  "confidence": 0.85,
  "summary": "Clinica Norte shows signals compatible with structured operational improvement.",
  "hypotheses": [
    "Current operation likely depends on manual workflows and disconnected tools",
    "Operational control can improve by anchoring one domain-specific module first",
    "Industry-specific workflow can be accelerated by matching a vertical Endex product"
  ],
  "opportunities": [
    "Run a targeted operational diagnostic to identify highest-friction process",
    "Map current process to one initial Endex module and define adoption scope",
    "Validate fit of mapped products: products/endexcare.md"
  ],
  "recommended_next_step": "Schedule a focused discovery call and run a flow-specific demo scenario."
}
```

## 8. Historical Next Phase (Implemented in v0.2.0)

### Milestone: conversation_agent

Why this was next:
- Analyze flow already validates architecture, governance and fallback discipline.
- Chat route and engine path already exist as stubs.

What already enables it:
- Identity/prompt foundation.
- Governed knowledge selection by role/flow.
- Stable engine orchestration.
- Existing chat endpoint and routing.

What this phase required:
- Use `SYSTEM_PROMPT` consistently.
- Use documents selected by `context_builder`.
- Reply in user language.
- Keep Endex/Tlaloc tone and structural clarity.
- Avoid FAQ-bot behavior.
- Avoid out-of-scope promises.

Not included in this v0.1.0 freeze:
- Real conversation implementation was intentionally deferred and later delivered in v0.2.0.
