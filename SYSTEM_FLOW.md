# Tlaloc System Flow

## End-to-End Flow

1. HTTP Request
- Incoming request reaches api/routes.

2. Route Handling
- Route delegates to OrchestratorEngine.

3. Permission and Flow Resolution
- Engine validates role access.
- Router resolves internal flow and target agent.

4. Governed Context Build
- ContextBuilder calls KnowledgeSelector with role, flow, and signals.
- Selected paths are loaded by KnowledgeLoader.

5. Agent Execution
- Engine dispatches to the resolved agent.
- Agent returns structured output using loaded context only.

6. Response Assembly
- Engine maps result into schema response models.
- API returns a stable payload contract.

## Flow Types

- chat_visitor: public conversation flow with strict context boundaries.
- analyze_company: structured company analysis flow.
- admin_query: routed into operational or technical subflow.

## Safety Controls

- Role-based permissions for chat access.
- Flow-based knowledge scope restrictions.
- Explicit fallback responses when inference is unavailable.
- No direct tool execution in public showcase paths by default.
