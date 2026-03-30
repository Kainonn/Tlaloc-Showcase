# Tlaloc

Tlaloc is a context-aware AI orchestration system designed to control how intelligence is applied, not just how responses are generated.

It operates as a governed reasoning layer that dynamically selects knowledge, routes decisions, and adapts behavior based on role, context, and interaction flow.

---

## Executive Summary

Tlaloc is a role-aware AI system that manages reasoning, knowledge access, and decision flow through a controlled orchestration model.

Instead of exposing a single conversational interface, it enforces structured behavior through:

- role detection (admin, client, visitor)
- governed knowledge loading
- context-driven routing
- constrained reasoning based on available evidence

This repository is a public showcase version where architecture and system behavior are preserved, while sensitive logic and proprietary knowledge are sanitized.

---

## What Tlaloc Is

- A governed intelligence layer, not a generic chatbot.
- A role-based reasoning system that adapts behavior depending on the user profile.
- A context-aware orchestration engine that controls what the system knows, when it knows it, and how it uses it.
- A multi-flow runtime where different interaction paths are triggered based on signals, not just endpoints.

---

## Core Concepts

### Governed Knowledge System

Tlaloc does not operate on a flat knowledge base.

It uses a structured knowledge system where:

- documents are categorized by domain (brand, operations, products, technical)
- knowledge is loaded dynamically based on role and interaction context
- only relevant documents are available during reasoning

This prevents uncontrolled responses and ensures contextual accuracy.

---

### Role-Based Reasoning

The system explicitly differentiates between user types:

- **Visitor**
  - exploratory interaction
  - limited knowledge exposure
  - guided discovery

- **Client**
  - product-aware context
  - operational support
  - bounded recommendations

- **Admin / Operator**
  - system-level visibility
  - operational control
  - diagnostic and decision support

Each role triggers different reasoning paths, knowledge loading rules, and response behavior.

---

### Context-Driven Routing

Tlaloc does not respond linearly.

It routes interactions based on:

- user intent
- conversation progression
- detected signals (e.g. confusion, operational issue, interest)
- prior context within the session

This allows:

- multi-turn progression without reset
- escalation of reasoning depth
- adaptive conversation paths

---

### Flow Triggers and Progression

The system detects when a conversation evolves instead of restarting.

Examples:

- from general inquiry → operational problem
- from problem → decision support
- from decision → action recommendation

Each transition activates a new reasoning layer rather than repeating the same response pattern.

---

## Architecture At A Glance

- **API layer**
  - entrypoints and middleware
  - role detection and request normalization

- **Orchestrator layer**
  - routing (router.py)
  - context building (context_builder.py)
  - permissions and flow control

- **Agent layer**
  - domain-specific reasoning modules
  - conversation, diagnostics, company analysis

- **Knowledge layer**
  - governed document system (knowledge/)
  - dynamic loading via loader.py and selector.py

- **Client layer**
  - controlled interface to external models (aichat_client.py)

- **Schema layer**
  - structured contracts for chat, analysis, roles, and outputs

See `ARCHITECTURE.md` and `SYSTEM_FLOW.md` for detailed structure and flow behavior.

---

## Runtime Model (Conceptual)

At runtime, Tlaloc operates as a controlled reasoning pipeline:

1. input is received (chat, analysis request)
2. role is detected (visitor, client, admin)
3. context is built (history + signals + constraints)
4. knowledge is selected (governed loading)
5. route is determined (flow + intent)
6. agent executes reasoning
7. response is generated within controlled boundaries

This ensures the system does not overreach, hallucinate, or operate outside its defined scope.

---

## Public Showcase Scope

Visible in this repository:

- full Python architecture
- agent structure and orchestration layers
- knowledge system structure and governance logic
- routing and context-building mechanisms
- flow-aware conversation model

Sanitized for confidentiality:

- proprietary prompts and reasoning heuristics
- detailed business knowledge content
- internal operational playbooks
- external service credentials and endpoints

Where applicable, content is replaced with summaries or placeholders.

---

## Repository Structure

- `agents/` — reasoning modules
- `api/` — FastAPI entrypoints and middleware
- `clients/` — external model interface
- `config/` — system configuration and definitions
- `orchestrator/` — routing, context, permissions
- `schemas/` — typed data contracts
- `tools/` — controlled tool interfaces
- `knowledge/` — governed knowledge system (sanitized)
- `docs/` — architecture and flow documentation

---

## Why This Matters

Most AI systems focus only on generating responses.

Tlaloc focuses on controlling reasoning.

It demonstrates how to:

- restrict knowledge access by context
- enforce role-based behavior
- route conversations through structured flows
- maintain consistency across multi-turn interactions

This shifts AI from reactive response generation to controlled decision systems.

---

## Confidentiality Note

This repository is a public portfolio version.

Sensitive implementation details are intentionally removed or simplified.

You may encounter markers such as:

- Implementation removed for confidentiality

These indicate protected logic while preserving architectural integrity.