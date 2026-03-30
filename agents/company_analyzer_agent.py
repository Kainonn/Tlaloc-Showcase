"""Company analyzer agent."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import re
from typing import Any

import httpx

from agents.base_agent import BaseAgent
from config.prompts import COMPANY_ANALYZER_PROMPT
from config.settings import get_settings


@dataclass(slots=True)
class AnalysisSignals:
    """Normalized signals extracted from request/context for analysis."""

    company_name: str
    city: str
    website: str
    industry: str
    product_hint: str


@dataclass(slots=True)
class OperationalAssessment:
    """Operational risk assessment focused on fragmentation and ERP readiness."""

    fragmentation_score: int
    has_fragmentation_signals: bool
    has_erp_need_signals: bool
    has_weak_website_signal: bool
    has_sparse_context: bool


logger = logging.getLogger(__name__)


_INDUSTRY_PRODUCT_MAP: dict[str, list[str]] = {
    "health": ["products/endexcare.md"],
    "salud": ["products/endexcare.md"],
    "retail": ["products/endexpos.md"],
    "logistics": ["products/endextrack.md"],
    "logistica": ["products/endextrack.md"],
    "concrete": ["products/endexmix.md"],
    "industria_concreto": ["products/endexmix.md"],
    "education": ["products/endexschool.md"],
    "educacion": ["products/endexschool.md"],
    "b2b": ["products/endexagents.md", "products/endexerp.md"],
    "b2b_comercial": ["products/endexagents.md", "products/endexerp.md"],
}

_PRODUCT_HINT_MAP: dict[str, str] = {
    "endexcare": "products/endexcare.md",
    "endexpos": "products/endexpos.md",
    "endextrack": "products/endextrack.md",
    "endexmix": "products/endexmix.md",
    "endexschool": "products/endexschool.md",
    "endexagents": "products/endexagents.md",
    "endexerp": "products/endexerp.md",
    "endexcheck": "products/endexcheck.md",
}


class CompanyAnalyzerAgent(BaseAgent):
    """Generates a first-pass company analysis using governed knowledge context."""

    def __init__(self, llm_refiner: Any | None = None) -> None:
        # Optional injectable refiner used by tests or custom integrations.
        self._llm_refiner = llm_refiner

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        """Execute heuristic analysis from normalized runtime context."""
        request = context.get("request_data", {})
        signals = context.get("context_signals", {})
        knowledge_docs = context.get("selected_knowledge_documents", [])

        normalized = self._normalize_signals(request, signals)
        industry = self._infer_industry(normalized)
        operational = self._assess_operational_fragmentation(
            normalized=normalized,
            signals=signals,
            industry=industry,
        )
        problem_mode = self._detect_problem_mode(
            normalized=normalized,
            knowledge_docs=knowledge_docs,
            operational=operational,
        )
        mapped_products = self._map_products(
            industry=industry,
            product_hint=normalized.product_hint,
            knowledge_docs=knowledge_docs,
            intent=str(signals.get("intent", "")).strip().lower(),
            problem_mode=problem_mode,
            prioritize_erp=operational.has_erp_need_signals,
        )

        observations: list[str] = []
        if normalized.website:
            observations.append("Website signal available for initial digital posture check")
        else:
            observations.append("No website provided; digital posture cannot be verified in this pass")

        if normalized.city:
            observations.append(f"Geographic signal detected: {normalized.city}")

        if industry:
            observations.append(f"Industry signal detected: {industry}")
        else:
            observations.append("Industry not specified; recommendations remain broad")

        observations.append(f"Operating mode signal: {problem_mode}")
        observations.append(
            f"Operational fragmentation score: {operational.fragmentation_score}/9"
        )
        if operational.has_weak_website_signal:
            observations.append("Weak digital footprint signal detected")

        product_docs = [
            doc.get("path", "")
            for doc in knowledge_docs
            if str(doc.get("path", "")).startswith("products/")
        ]
        selected_paths = context.get("selected_document_paths", [])

        hypotheses: list[str] = []
        if operational.has_erp_need_signals:
            hypotheses.append(
                "Current operation likely runs on scattered workflows, disconnected tools and delayed handoffs"
            )
            hypotheses.append(
                "A unified ERP backbone is likely missing, limiting end-to-end operational traceability"
            )
        elif problem_mode == "manual_or_fragmented":
            hypotheses.append(
                "Current operation likely depends on manual workflows and disconnected tools"
            )
        else:
            hypotheses.append(
                "Business shows signals of partial structure, but still has optimization headroom"
            )

        hypotheses.append(
            "Operational control can improve by anchoring one domain-specific module first"
        )
        if industry:
            hypotheses.append(
                "Industry-specific workflow can be accelerated by matching a vertical Endex product"
            )

        if operational.has_erp_need_signals:
            opportunities = [
                "Run an operational structure assessment (process map, handoff map, and system inventory)",
                "Validate ERP-fit scope with products/endexerp.md to unify scattered processes",
                "Prioritize one high-friction workflow (order-to-cash or service-to-billing) for phased standardization",
            ]
        else:
            opportunities = [
                "Run a targeted operational diagnostic to identify highest-friction process",
                "Map current process to one initial Endex module and define adoption scope",
            ]
        if mapped_products:
            opportunities.append(
                f"Validate fit of mapped products: {', '.join(mapped_products)}"
            )
        elif product_docs:
            opportunities.append(
                f"Validate fit of pre-selected vertical modules: {', '.join(product_docs)}"
            )

        confidence = 0.55
        if industry:
            confidence += 0.1
        if normalized.website:
            confidence += 0.1
        if mapped_products or product_docs:
            confidence += 0.1
        confidence = min(confidence, 0.9)

        if operational.has_erp_need_signals:
            summary_parts = [
                f"{normalized.company_name} shows clear signs of operational fragmentation and ERP-like coordination needs.",
                "Detected risk profile suggests scattered processes and limited cross-area traceability.",
                f"Knowledge references loaded: {len(selected_paths)} document(s).",
            ]
        else:
            summary_parts = [
                f"{normalized.company_name} shows signals compatible with structured operational improvement.",
                "Analysis is based on role-governed knowledge and early contextual signals.",
                f"Knowledge references loaded: {len(selected_paths)} document(s).",
            ]

        if operational.has_erp_need_signals:
            next_step = (
                "Run a focused operational structure evaluation and validate a phased rollout blueprint "
                "centered on products/endexerp.md."
            )
        else:
            next_step = "Schedule a focused discovery call and run a flow-specific demo scenario."

        heuristic_output = {
            "matched_company": normalized.company_name,
            "confidence": round(confidence, 2),
            "summary": " ".join(summary_parts),
            "hypotheses": hypotheses,
            "opportunities": opportunities,
            "recommended_next_step": next_step,
            "observations": observations,
        }

        refinement_context = {
            "industry": industry,
            "problem_mode": problem_mode,
            "mapped_products": mapped_products,
            "selected_document_paths": selected_paths,
            "request_data": request,
            "context_signals": signals,
        }

        return self._refine_with_llm(
            heuristic_output=heuristic_output,
            refinement_context=refinement_context,
        )

    def _normalize_signals(
        self,
        request: dict[str, Any],
        signals: dict[str, Any],
    ) -> AnalysisSignals:
        """Extract normalized request/context signals."""
        return AnalysisSignals(
            company_name=str(request.get("company_name", "Unknown Company")).strip(),
            city=str(request.get("city", "")).strip(),
            website=str(request.get("website", "")).strip().lower(),
            industry=str(signals.get("industry") or request.get("industry") or "")
            .strip()
            .lower(),
            product_hint=str(signals.get("product_hint") or request.get("product_hint") or "")
            .strip()
            .lower(),
        )

    def _infer_industry(self, normalized: AnalysisSignals) -> str:
        """Infer industry using explicit signal first and fallback keyword heuristics."""
        if normalized.industry:
            return normalized.industry

        fingerprint = f"{normalized.company_name} {normalized.website}".lower()
        rules = {
            "health": ["clinic", "clinica", "medical", "hospital", "dental", "vet"],
            "retail": ["shop", "store", "tienda", "retail", "pos"],
            "logistics": ["logistic", "logistica", "fleet", "delivery", "transporte"],
            "concrete": ["concrete", "concreto", "cement"],
            "education": ["school", "escuela", "academy", "colegio"],
            "b2b": [
                "b2b",
                "distributor",
                "distribuidor",
                "industrial",
                "sales",
                "acquisition",
                "lead",
                "pipeline",
            ],
        }
        for industry, keywords in rules.items():
            if any(keyword in fingerprint for keyword in keywords):
                return industry

        return ""

    def _detect_problem_mode(
        self,
        normalized: AnalysisSignals,
        knowledge_docs: list[dict[str, Any]],
        operational: OperationalAssessment,
    ) -> str:
        """Classify whether operation looks manual/fragmented or partially structured."""
        if operational.has_fragmentation_signals:
            return "manual_or_fragmented"

        docs_loaded = len(knowledge_docs)
        has_website = bool(normalized.website)

        if not has_website and docs_loaded <= 5:
            return "manual_or_fragmented"
        if has_website and docs_loaded >= 6:
            return "partially_structured"
        if not has_website:
            return "manual_or_fragmented"
        return "partially_structured"

    def _map_products(
        self,
        industry: str,
        product_hint: str,
        knowledge_docs: list[dict[str, Any]],
        intent: str,
        problem_mode: str,
        prioritize_erp: bool,
    ) -> list[str]:
        """Return explicit product mapping from industry, hint and selected docs."""
        mapped: list[str] = []

        if product_hint and product_hint in _PRODUCT_HINT_MAP:
            mapped.append(_PRODUCT_HINT_MAP[product_hint])

        mapped.extend(_INDUSTRY_PRODUCT_MAP.get(industry, []))

        fragmented_markers = {"fragmented", "manual", "erp", "excel", "spreadsheet"}
        if problem_mode == "manual_or_fragmented" and (
            any(marker in intent for marker in fragmented_markers)
            or industry in {"", "b2b", "b2b_comercial"}
            or prioritize_erp
        ):
            mapped.append("products/endexerp.md")

        selected_products = [
            str(doc.get("path", ""))
            for doc in knowledge_docs
            if str(doc.get("path", "")).startswith("products/")
        ]
        mapped.extend(selected_products)

        seen: set[str] = set()
        ordered: list[str] = []
        for path in mapped:
            if path and path not in seen:
                seen.add(path)
                ordered.append(path)

        if prioritize_erp and "products/endexerp.md" in ordered:
            ordered = ["products/endexerp.md"] + [
                path for path in ordered if path != "products/endexerp.md"
            ]

        return ordered

    def _assess_operational_fragmentation(
        self,
        normalized: AnalysisSignals,
        signals: dict[str, Any],
        industry: str,
    ) -> OperationalAssessment:
        """Score operational fragmentation risk using conservative heuristic signals."""
        intent = str(signals.get("intent", "")).strip().lower()
        blob = " ".join(
            [
                normalized.company_name,
                normalized.website,
                normalized.industry,
                intent,
            ]
        ).lower()

        fragmented_keywords = {
            "fragment",
            "fragmented",
            "manual",
            "excel",
            "spreadsheet",
            "disconnected",
            "silo",
            "rework",
            "duplicate",
            "paper",
            "whatsapp",
            "no integration",
            "integracion manual",
            "procesos dispersos",
        }
        erp_need_keywords = {
            "erp",
            "centralize",
            "centralizar",
            "consolidate",
            "consolidar",
            "single source",
            "traceability",
            "trazabilidad",
            "sync",
        }
        weak_website_markers = {
            "instagram.com",
            "facebook.com",
            "wa.me",
            "linktr.ee",
            "wixsite.com",
            "blogspot.com",
            "notion.site",
        }

        has_fragmentation_signals = any(keyword in blob for keyword in fragmented_keywords)
        has_erp_need_signals = any(keyword in blob for keyword in erp_need_keywords)
        has_weak_website_signal = bool(normalized.website) and any(
            marker in normalized.website for marker in weak_website_markers
        )
        has_missing_website = not normalized.website
        has_missing_industry = not industry
        has_sparse_context = has_missing_website and has_missing_industry

        score = 0
        if has_fragmentation_signals:
            score += 2
        if has_erp_need_signals:
            score += 2
        if has_missing_website:
            score += 2
        if has_missing_industry:
            score += 2
        if has_weak_website_signal:
            score += 1

        fragmentation_detected = has_fragmentation_signals or score >= 4
        erp_need_detected = has_erp_need_signals or score >= 4

        return OperationalAssessment(
            fragmentation_score=score,
            has_fragmentation_signals=fragmentation_detected,
            has_erp_need_signals=erp_need_detected,
            has_weak_website_signal=has_weak_website_signal,
            has_sparse_context=has_sparse_context,
        )

    def _refine_with_llm(
        self,
        heuristic_output: dict[str, Any],
        refinement_context: dict[str, Any],
    ) -> dict[str, Any]:
        """Refine narrative fields with LLM while preserving heuristic authority."""
        llm_payload = self._build_llm_payload(heuristic_output, refinement_context)

        llm_result = self._invoke_llm_refiner(llm_payload)
        if not llm_result:
            return heuristic_output

        validated = self._validate_refinement(
            refined=llm_result,
            heuristic_output=heuristic_output,
            mapped_products=list(refinement_context.get("mapped_products", [])),
        )
        if not validated:
            return heuristic_output

        merged = dict(heuristic_output)
        merged.update(validated)
        return merged

    def _build_llm_payload(
        self,
        heuristic_output: dict[str, Any],
        refinement_context: dict[str, Any],
    ) -> dict[str, Any]:
        """Build constrained LLM payload from heuristic base and selected knowledge."""
        return {
            "matched_company": heuristic_output.get("matched_company"),
            "confidence": heuristic_output.get("confidence"),
            "industry": refinement_context.get("industry"),
            "problem_mode": refinement_context.get("problem_mode"),
            "mapped_products": refinement_context.get("mapped_products", []),
            "observations": heuristic_output.get("observations", []),
            "selected_document_paths": refinement_context.get("selected_document_paths", []),
            "heuristic_summary": heuristic_output.get("summary", ""),
            "heuristic_hypotheses": heuristic_output.get("hypotheses", []),
            "heuristic_opportunities": heuristic_output.get("opportunities", []),
            "heuristic_next_step": heuristic_output.get("recommended_next_step", ""),
            "request_data": refinement_context.get("request_data", {}),
            "context_signals": refinement_context.get("context_signals", {}),
        }

    def _invoke_llm_refiner(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Call external LLM endpoint (or injected mock) and parse a JSON refinement."""
        try:
            settings = get_settings()
        except Exception as exc:  # pragma: no cover - environment-specific fallback
            logger.warning("llm_refiner_settings_unavailable error=%s", exc)
            return None

        if self._llm_refiner is not None:
            try:
                candidate = self._llm_refiner(payload)
                return candidate if isinstance(candidate, dict) else None
            except Exception as exc:  # pragma: no cover - mocked refiner failure
                logger.warning("llm_refiner_injected_failed error=%s", exc)
                return None

        if not settings.enable_company_llm_refinement:
            return None

        prompt = (
            f"{COMPANY_ANALYZER_PROMPT}\n\n"
            "Return ONLY valid JSON with keys: summary, hypotheses, opportunities, "
            "recommended_next_step.\n"
            f"Analysis base:\n{json.dumps(payload, ensure_ascii=True)}"
        )

        request_body = {
            "message": prompt,
            "model": settings.llm_model,
            "system_prompt": "",
            "context_type": "general",
        }

        try:
            with httpx.Client(timeout=settings.timeout_seconds) as client:
                response = client.post(
                    f"{settings.llm_endpoint.rstrip('/')}/api/chat/stateless",
                    json=request_body,
                )
                response.raise_for_status()
            raw = response.json()
        except Exception as exc:
            logger.warning("llm_refiner_http_failed error=%s", exc)
            return None

        text = self._extract_llm_text(raw)
        if not text:
            return None

        return self._parse_json_object(text)

    def _extract_llm_text(self, raw: Any) -> str:
        """Extract plain text response from varying provider payload shapes."""
        if isinstance(raw, dict):
            for key in ("response", "answer", "text", "message"):
                value = raw.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        if isinstance(raw, str):
            return raw.strip()
        return ""

    def _parse_json_object(self, text: str) -> dict[str, Any] | None:
        """Parse a JSON object, tolerating fenced code wrappers."""
        candidate = text.strip()
        fenced = re.search(r"\{[\s\S]*\}", candidate)
        if fenced:
            candidate = fenced.group(0)
        try:
            parsed = json.loads(candidate)
        except Exception:
            return None
        return parsed if isinstance(parsed, dict) else None

    def _validate_refinement(
        self,
        refined: dict[str, Any],
        heuristic_output: dict[str, Any],
        mapped_products: list[str],
    ) -> dict[str, Any] | None:
        """Validate refined fields and reject contradictions to heuristic output."""
        keys = ["summary", "hypotheses", "opportunities", "recommended_next_step"]
        if not all(key in refined for key in keys):
            return None

        summary = refined.get("summary")
        hypotheses = refined.get("hypotheses")
        opportunities = refined.get("opportunities")
        next_step = refined.get("recommended_next_step")

        if not isinstance(summary, str) or not summary.strip():
            return None
        if not isinstance(next_step, str) or not next_step.strip():
            return None
        if not isinstance(hypotheses, list) or not hypotheses:
            return None
        if not isinstance(opportunities, list) or not opportunities:
            return None

        if not all(isinstance(item, str) and item.strip() for item in hypotheses):
            return None
        if not all(isinstance(item, str) and item.strip() for item in opportunities):
            return None

        # Keep heuristic authority: reject refinements mentioning products outside mapped set.
        allowed_names = {self._product_name_from_path(path) for path in mapped_products}
        disallowed = self._find_disallowed_products(
            " ".join([summary, next_step] + hypotheses + opportunities),
            allowed_names,
        )
        if disallowed:
            logger.warning("llm_refiner_disallowed_products products=%s", sorted(disallowed))
            return None

        return {
            "summary": summary.strip(),
            "hypotheses": [item.strip() for item in hypotheses],
            "opportunities": [item.strip() for item in opportunities],
            "recommended_next_step": next_step.strip(),
            # Preserve observations from heuristics for traceability.
            "observations": heuristic_output.get("observations", []),
        }

    def _product_name_from_path(self, path: str) -> str:
        """Convert product markdown path to canonical name used in text matching."""
        stem = path.split("/")[-1].replace(".md", "")
        return stem.lower().replace("_", "")

    def _find_disallowed_products(self, text: str, allowed_names: set[str]) -> set[str]:
        """Detect explicit Endex product mentions not present in mapped products."""
        mentions = {
            match.lower().replace("_", "")
            for match in re.findall(r"endex[a-zA-Z0-9_]+", text, flags=re.IGNORECASE)
        }
        return {mention for mention in mentions if mention not in allowed_names}
