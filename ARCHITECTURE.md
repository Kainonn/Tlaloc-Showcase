# Tlaloc Public Architecture

## Purpose

Tlaloc is designed as a governed orchestration core for role-aware AI behavior.

The repository is intentionally structured to make architecture visible:

- request transport is isolated
- orchestration is centralized
- context loading is governed
- agent execution is controlled

## Layered Design

1. API Layer (api/)
- Exposes HTTP routes and middleware.
- Does not implement business decision logic.

2. Orchestration Layer (orchestrator/)
- Resolves route decisions by role/flow.
- Builds runtime context through governed selectors.
- Executes the correct agent and normalizes responses.

3. Agent Layer (agents/)
- Encapsulates reasoning behavior for each flow.
- Keeps per-agent responsibilities explicit.

4. Knowledge Governance Layer (knowledge/)
- Defines document metadata and selection rules.
- Restricts context exposure by role, flow, and intent signals.

5. Tool and Client Adapters (tools/, clients/)
- Provide boundary points for external actions and model providers.
- Keep side effects isolated from orchestration logic.

6. Contract Layer (schemas/)
- Defines typed request and response models.
- Keeps API and orchestrator contracts stable.

## Governance Principles

- Least-context-first selection.
- Role and flow constrained knowledge loading.
- Explicit boundaries between decision and execution.
- Safe fallbacks when external inference is unavailable.

## Public Sanitization Policy

This portfolio version preserves:

- module names
- class names
- function signatures
- file structure

Sensitive operational details are intentionally summarized with confidentiality placeholders.
