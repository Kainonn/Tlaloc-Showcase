# Analyze Company Validation Guide (Public)

This public file documents how analyze-company behavior can be validated without exposing internal datasets, private evidence, or customer-facing evaluation transcripts.

## Validation Goals

- Confirm stable response contract.
- Confirm role-aware governance remains active.
- Confirm recommendations are bounded to loaded product context.

## Recommended Public Checks

1. Contract consistency
- Validate response keys remain stable:
  - matched_company
  - confidence
  - summary
  - hypotheses
  - opportunities
  - recommended_next_step

2. Governance consistency
- Validate selected documents are role and flow compatible.

3. Recommendation safety
- Validate product recommendations remain within selected knowledge scope.

4. Fallback behavior
- Validate service still returns coherent output when external inference is unavailable.

## Confidentiality

Detailed internal runbooks and scenario evidence were removed for confidentiality.
