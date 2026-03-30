# Flow Matrix

Public-safe matrix preserving selector-compatible format.

### chat_visitor
| field | value |
|---|---|
| baseline_documents | endex_identity.md; endex_ecosystem.md; brand/voice_and_positioning.md |
| conditional_documents | web_solutions.md; saas_catalog.md; iaaas_catalog.md; products/*; brand/what_endex_is_not.md |
| deny_rules | No cargar technical/* ni operations/* por defecto |
| triggers | Product intent may load products/*; out_of_scope may load brand/what_endex_is_not.md |

### analyze_company
| field | value |
|---|---|
| baseline_documents | endex_identity.md; endex_ecosystem.md; brand/voice_and_positioning.md; saas_catalog.md; iaaas_catalog.md |
| conditional_documents | web_solutions.md; brand/what_endex_is_not.md; operations/sales_process.md; operations/sales_process_endexagents.md; operations/demo_policy.md; products/* por vertical |
| deny_rules | No cargar technical/* por defecto. Cargar operations/* solo si mejora recomendacion comercial |
| triggers | Industry and product_hint signals map to products/* according to selector rules |

### admin_operational_query
| field | value |
|---|---|
| baseline_documents | endex_identity.md; endex_ecosystem.md; operations/support_boundaries.md |
| conditional_documents | endex_team.md; operations/lead_handling.md; operations/sales_process.md; operations/demo_policy.md; saas_catalog.md; products/*; technical/roles_and_permissions.md |
| deny_rules | No cargar technical/architecture_overview.md ni technical/integration_map.md por defecto |
| triggers | Permission-sensitive operations may load technical/roles_and_permissions.md |

### admin_technical_query
| field | value |
|---|---|
| baseline_documents | endex_identity.md; endex_ecosystem.md; technical/architecture_overview.md; technical/integration_map.md; technical/roles_and_permissions.md; operations/support_boundaries.md |
| conditional_documents | iaaas_catalog.md; endex_team.md; operations/*; saas_catalog.md; products/*; web_solutions.md |
| deny_rules | No deny adicional por dominio; filtrar por relevancia para evitar sobrecarga |
| triggers | Technical architecture requests may load related technical and product references |
