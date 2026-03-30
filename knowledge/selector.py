"""Rule-based knowledge path selector driven by governance markdown matrices."""

from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
import re
from typing import Any


VALID_ROLES = {"visitor", "prospect", "client", "admin", "operator"}
VALID_FLOWS = {"chat_visitor", "analyze_company", "admin_query"}

_INTERNAL_ROLES = {"prospect", "client", "admin", "operator"}
_RESTRICTED_ROLES = {"admin", "operator"}

_INDUSTRY_TO_DOCS = {
    "salud": ["products/endexcare.md"],
    "health": ["products/endexcare.md"],
    "retail": ["products/endexpos.md"],
    "logistica": ["products/endextrack.md"],
    "logistics": ["products/endextrack.md"],
    "industria_concreto": ["products/endexmix.md"],
    "concrete": ["products/endexmix.md"],
    "educacion": ["products/endexschool.md"],
    "education": ["products/endexschool.md"],
    "b2b_comercial": ["products/endexagents.md", "products/endexerp.md"],
    "b2b": ["products/endexagents.md", "products/endexerp.md"],
}

_PRODUCT_HINT_TO_DOC = {
    "endexagents": "products/endexagents.md",
    "endexcare": "products/endexcare.md",
    "endexcheck": "products/endexcheck.md",
    "endexerp": "products/endexerp.md",
    "endexmix": "products/endexmix.md",
    "endexpos": "products/endexpos.md",
    "endexschool": "products/endexschool.md",
    "endextrack": "products/endextrack.md",
}

_CHAT_VISITOR_PRODUCT_SIGNALS: list[tuple[str, tuple[str, ...]]] = [
    (
        "products/endexcare.md",
        (
            "clinica",
            "clínica",
            "dental",
            "consultorio",
            "paciente",
            "pacientes",
            "expediente",
            "expedientes",
            "cita",
            "citas",
            "pago clínico",
            "pagos clinicos",
            "pagos clínicos",
        ),
    ),
    (
        "products/endexagents.md",
        (
            "lead",
            "leads",
            "seguimiento",
            "prospecto",
            "prospectos",
            "campaña",
            "campanas",
            "campañas",
            "outreach",
        ),
    ),
    (
        "products/endexerp.md",
        (
            "operación empresarial",
            "operacion empresarial",
            "inventario",
            "áreas",
            "areas",
            "administración",
            "administracion",
            "erp",
            "empresa",
        ),
    ),
]


@dataclass(slots=True)
class SelectorResult:
    """Selection output with final paths and resolved metadata."""

    role: str
    flow: str
    resolved_flow: str
    document_paths: list[str]


class KnowledgeSelector:
    """Select knowledge document paths based on role, flow and context signals."""

    def __init__(self, knowledge_dir: str | Path | None = None) -> None:
        if knowledge_dir is None:
            knowledge_dir = Path(__file__).resolve().parent
        self.knowledge_dir = Path(knowledge_dir).resolve()

        self.index_metadata = self._parse_index_metadata(self.knowledge_dir / "index.md")
        self.role_rules = self._parse_matrix_sections(self.knowledge_dir / "role_matrix.md")
        self.flow_rules = self._parse_matrix_sections(self.knowledge_dir / "flow_matrix.md")

    def select_documents(
        self,
        role: str,
        flow: str,
        context_signals: dict[str, Any] | None = None,
    ) -> SelectorResult:
        """Return governed knowledge document paths for the given context."""
        normalized_role = role.strip().lower()
        normalized_flow = flow.strip().lower()
        signals = {k: v for k, v in (context_signals or {}).items() if v is not None}

        if normalized_role not in VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        if normalized_flow not in VALID_FLOWS:
            raise ValueError(f"Invalid flow: {flow}")

        resolved_flow = self._resolve_flow(normalized_flow, signals)
        role_rule = self.role_rules.get(normalized_role, {})
        flow_rule = self.flow_rules.get(resolved_flow, {})

        baseline = self._extract_doc_tokens(flow_rule.get("baseline_documents", ""))
        role_defaults = self._extract_doc_tokens(role_rule.get("default_documents", ""))
        restricted_patterns = self._extract_doc_tokens(role_rule.get("restricted_documents", ""))

        selected_default: list[str] = []
        for doc in baseline + role_defaults:
            if self._is_restricted_by_pattern(doc, restricted_patterns):
                continue
            selected_default.append(doc)

        selected_conditional = self._resolve_conditional_documents(
            role=normalized_role,
            flow=resolved_flow,
            signals=signals,
        )

        selected = self._dedupe_preserve_order(selected_default + selected_conditional)
        selected = self._filter_placeholder_docs(selected, signals)
        selected = self._filter_by_role_and_exposure(
            documents=selected,
            role=normalized_role,
            role_rule=role_rule,
        )

        return SelectorResult(
            role=normalized_role,
            flow=normalized_flow,
            resolved_flow=resolved_flow,
            document_paths=selected,
        )

    def _resolve_flow(self, flow: str, signals: dict[str, Any]) -> str:
        if flow != "admin_query":
            return flow

        subtype = str(signals.get("admin_query_subtype", "")).strip().lower()
        if subtype in {"technical", "tech", "admin_technical_query"}:
            return "admin_technical_query"
        if subtype in {"operational", "operations", "admin_operational_query"}:
            return "admin_operational_query"

        query_type = str(signals.get("query_type", "")).strip().lower()
        intent = str(signals.get("intent", "")).strip().lower()
        query_blob = f"{query_type} {intent}"
        technical_markers = {
            "technical",
            "architecture",
            "integration",
            "permissions",
            "infra",
            "component",
        }
        if any(marker in query_blob for marker in technical_markers):
            return "admin_technical_query"

        return "admin_operational_query"

    def _resolve_conditional_documents(
        self,
        role: str,
        flow: str,
        signals: dict[str, Any],
    ) -> list[str]:
        docs: list[str] = []

        if flow == "chat_visitor":
            query_type = str(signals.get("query_type", "")).strip().lower()
            intent = str(signals.get("intent", "")).strip().lower()
            if query_type in {"web", "acquisition"} or "web" in intent:
                docs.append("web_solutions.md")
            if query_type in {"product", "catalog"}:
                docs.extend(["saas_catalog.md", "iaaas_catalog.md"])
            if signals.get("out_of_scope") is True:
                docs.append("brand/what_endex_is_not.md")

            mapped_visitor_product = self._map_chat_visitor_product_from_intent(intent)
            if mapped_visitor_product:
                docs.append(mapped_visitor_product)

        if flow == "analyze_company":
            industry = str(signals.get("industry", "")).strip().lower()
            docs.extend(_INDUSTRY_TO_DOCS.get(industry, []))

            product_hint = str(signals.get("product_hint", "")).strip().lower()
            if product_hint:
                mapped = _PRODUCT_HINT_TO_DOC.get(product_hint)
                if mapped:
                    docs.append(mapped)

            docs.extend(["web_solutions.md", "brand/what_endex_is_not.md"])
            if signals.get("recommend_endexagents") is True or product_hint == "endexagents":
                docs.append("operations/sales_process_endexagents.md")
            if signals.get("propose_demo") is True:
                docs.append("operations/demo_policy.md")

        if flow == "admin_operational_query":
            docs.extend([
                "endex_team.md",
                "operations/lead_handling.md",
                "operations/sales_process.md",
                "operations/demo_policy.md",
            ])
            if signals.get("requires_permission_policy") is True:
                docs.append("technical/roles_and_permissions.md")

            if signals.get("product_hint"):
                product_hint = str(signals["product_hint"]).strip().lower()
                mapped = _PRODUCT_HINT_TO_DOC.get(product_hint)
                if mapped:
                    docs.extend(["saas_catalog.md", mapped])

        if flow == "admin_technical_query":
            docs.extend(["iaaas_catalog.md", "endex_team.md"])
            query_type = str(signals.get("query_type", "")).strip().lower()
            if query_type in {"web", "acquisition"}:
                docs.append("web_solutions.md")

            if signals.get("product_hint"):
                product_hint = str(signals["product_hint"]).strip().lower()
                mapped = _PRODUCT_HINT_TO_DOC.get(product_hint)
                if mapped:
                    docs.extend(["saas_catalog.md", mapped])

        # Honor an explicit product hint on any flow where it is relevant.
        if role in {"prospect", "client", "admin", "operator"}:
            product_hint = str(signals.get("product_hint", "")).strip().lower()
            if product_hint in _PRODUCT_HINT_TO_DOC:
                docs.append(_PRODUCT_HINT_TO_DOC[product_hint])

        return self._dedupe_preserve_order(docs)

    def _map_chat_visitor_product_from_intent(self, intent: str) -> str | None:
        """Map visitor chat intent to one product document when signal is clear."""
        normalized_intent = " ".join(intent.lower().split())
        if not normalized_intent:
            return None

        for product_doc, markers in _CHAT_VISITOR_PRODUCT_SIGNALS:
            if any(marker in normalized_intent for marker in markers):
                return product_doc

        return None

    def _filter_by_role_and_exposure(
        self,
        documents: list[str],
        role: str,
        role_rule: dict[str, str],
    ) -> list[str]:
        denied_domains = {
            domain.strip()
            for domain in role_rule.get("denied_domains", "").split(",")
            if domain.strip() and not domain.strip().startswith("none")
        }

        allowed: list[str] = []
        for doc in documents:
            metadata = self.index_metadata.get(doc)
            domain = metadata.get("domain") if metadata else None
            exposure = metadata.get("exposure") if metadata else None

            if domain and domain in denied_domains:
                continue
            if not self._is_exposure_allowed(exposure, role):
                continue

            # Ensure selected docs exist in current knowledge index.
            if metadata is None:
                continue

            allowed.append(doc)

        return allowed

    def _is_exposure_allowed(self, exposure: str | None, role: str) -> bool:
        if exposure is None or exposure == "public":
            return True
        if exposure == "internal":
            return role in _INTERNAL_ROLES
        if exposure == "restricted":
            return role in _RESTRICTED_ROLES
        return False

    def _is_restricted_by_pattern(self, doc: str, patterns: list[str]) -> bool:
        for pattern in patterns:
            if pattern.endswith("/*") and fnmatch(doc, f"{pattern[:-2]}/*"):
                return True
            if fnmatch(doc, pattern):
                return True
        return False

    def _filter_placeholder_docs(self, documents: list[str], signals: dict[str, Any]) -> list[str]:
        product_hint = str(signals.get("product_hint", "")).strip().lower()
        resolved_product_doc = _PRODUCT_HINT_TO_DOC.get(product_hint)

        filtered: list[str] = []
        for doc in documents:
            if "{producto_contratado}" in doc:
                if resolved_product_doc:
                    filtered.append(resolved_product_doc)
                continue
            filtered.append(doc)
        return filtered

    def _extract_doc_tokens(self, raw_value: str) -> list[str]:
        token_pattern = re.compile(r"([a-zA-Z0-9_./{}*-]+\.md|[a-zA-Z0-9_./{}*-]+/\*)")
        return token_pattern.findall(raw_value)

    def _parse_matrix_sections(self, file_path: Path) -> dict[str, dict[str, str]]:
        content = file_path.read_text(encoding="utf-8")
        sections: dict[str, dict[str, str]] = {}

        current_section: str | None = None
        inside_table = False

        for line in content.splitlines():
            header_match = re.match(r"^###\s+([a-zA-Z0-9_]+)\s*$", line.strip())
            if header_match:
                current_section = header_match.group(1).strip().lower()
                sections.setdefault(current_section, {})
                inside_table = False
                continue

            if current_section is None:
                continue

            if line.startswith("| field | value |"):
                inside_table = True
                continue
            if line.startswith("|---|"):
                continue
            if inside_table and line.startswith("|"):
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                if len(cells) >= 2:
                    sections[current_section][cells[0]] = cells[1]
                continue

            if inside_table and not line.startswith("|"):
                inside_table = False

        return sections

    def _parse_index_metadata(self, file_path: Path) -> dict[str, dict[str, str]]:
        content = file_path.read_text(encoding="utf-8")
        metadata: dict[str, dict[str, str]] = {}

        in_table = False
        for line in content.splitlines():
            if line.startswith("| path | title | domain |"):
                in_table = True
                continue
            if not in_table:
                continue
            if line.startswith("|---"):
                continue
            if not line.startswith("|"):
                if metadata:
                    break
                continue

            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 10:
                continue

            raw_path = cells[0].strip()
            if not (raw_path.startswith("`") and raw_path.endswith("`")):
                continue

            path = raw_path.strip("`")
            metadata[path] = {
                "domain": cells[2].strip(),
                "exposure": cells[5].strip(),
            }

        return metadata

    def _dedupe_preserve_order(self, items: list[str]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            ordered.append(item)
        return ordered
