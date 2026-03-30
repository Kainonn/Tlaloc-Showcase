# Role Matrix

Public-safe matrix preserving selector-compatible format.

### visitor
| field | value |
|---|---|
| allowed_domains | identity, ecosystem, brand, catalog |
| denied_domains | technical, operations |
| default_documents | endex_identity.md; endex_ecosystem.md; brand/voice_and_positioning.md |
| optional_documents | web_solutions.md; brand/endex_manifesto.md; saas_catalog.md; iaaas_catalog.md |
| restricted_documents | technical/*; operations/*; brand/what_endex_is_not.md |

### prospect
| field | value |
|---|---|
| allowed_domains | identity, ecosystem, brand, catalog, product |
| denied_domains | technical |
| default_documents | endex_identity.md; endex_ecosystem.md; brand/voice_and_positioning.md; saas_catalog.md; iaaas_catalog.md |
| optional_documents | web_solutions.md; products/*; operations/demo_policy.md; operations/sales_process.md; brand/what_endex_is_not.md |
| restricted_documents | technical/*; operations/support_boundaries.md |

### client
| field | value |
|---|---|
| allowed_domains | identity, brand, product, catalog, operations |
| denied_domains | technical |
| default_documents | endex_identity.md; brand/voice_and_positioning.md; operations/support_boundaries.md; products/{producto_contratado}.md |
| optional_documents | iaaas_catalog.md; operations/demo_policy.md; saas_catalog.md |
| restricted_documents | operations/lead_handling.md; operations/sales_process.md; operations/sales_process_endexagents.md; technical/* |

### admin
| field | value |
|---|---|
| allowed_domains | identity, ecosystem, brand, catalog, product, operations, technical |
| denied_domains | none |
| default_documents | endex_identity.md; endex_ecosystem.md; iaaas_catalog.md; operations/support_boundaries.md; technical/architecture_overview.md; technical/integration_map.md; technical/roles_and_permissions.md |
| optional_documents | saas_catalog.md; products/*; operations/*; endex_team.md |
| restricted_documents | none |

### operator
| field | value |
|---|---|
| allowed_domains | identity, brand, catalog, product, operations |
| denied_domains | technical |
| default_documents | endex_identity.md; brand/voice_and_positioning.md; operations/lead_handling.md; operations/sales_process.md; operations/support_boundaries.md |
| optional_documents | operations/demo_policy.md; operations/sales_process_endexagents.md; saas_catalog.md; products/*; technical/roles_and_permissions.md |
| restricted_documents | technical/architecture_overview.md; technical/integration_map.md |
