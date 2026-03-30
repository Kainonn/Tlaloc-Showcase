"""Rule-based markdown knowledge loader with safe path resolution."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import re
from typing import Any


@dataclass(slots=True)
class KnowledgeDocument:
    """Structured representation of a loaded knowledge markdown document."""

    path: str
    title: str
    raw_content: str
    metadata: dict[str, Any]
    domain: str | None
    audience: list[str] | None
    product: str | None
    priority: str | None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary representation."""
        return asdict(self)


class KnowledgeLoader:
    """Loads markdown documents from knowledge/ with strict path boundaries."""

    def __init__(self, base_dir: str | Path | None = None) -> None:
        if base_dir is None:
            base_dir = Path(__file__).resolve().parent
        self.base_dir = Path(base_dir).resolve()

    def load_document(self, relative_path: str) -> KnowledgeDocument:
        """Load and parse a single markdown document by relative path."""
        file_path = self._resolve_safe_path(relative_path)
        if not file_path.exists() or not file_path.is_file():
            raise FileNotFoundError(f"Knowledge document not found: {relative_path}")

        raw_content = file_path.read_text(encoding="utf-8")
        metadata, body = self._extract_front_matter(raw_content)

        normalized_path = file_path.relative_to(self.base_dir).as_posix()
        title = self._infer_title(normalized_path, body, metadata)
        domain = self._infer_domain(normalized_path, metadata)
        audience = self._normalize_list(metadata.get("audience"))
        product = self._normalize_scalar(metadata.get("product"))
        priority = self._normalize_scalar(metadata.get("priority"))

        return KnowledgeDocument(
            path=normalized_path,
            title=title,
            raw_content=body,
            metadata=metadata,
            domain=domain,
            audience=audience,
            product=product,
            priority=priority,
        )

    def load_documents(self, relative_paths: list[str]) -> list[KnowledgeDocument]:
        """Load multiple markdown documents preserving input order."""
        return [self.load_document(path) for path in relative_paths]

    def _resolve_safe_path(self, relative_path: str) -> Path:
        """Resolve user-provided paths while blocking traversal outside base_dir."""
        candidate = Path(relative_path)
        if candidate.is_absolute():
            raise ValueError("Only relative knowledge paths are allowed")

        resolved = (self.base_dir / candidate).resolve()
        if not resolved.is_relative_to(self.base_dir):
            raise ValueError(f"Path escapes knowledge directory: {relative_path}")

        return resolved

    def _extract_front_matter(self, content: str) -> tuple[dict[str, Any], str]:
        """Parse lightweight YAML front matter if present; otherwise return empty metadata."""
        if not content.startswith("---\n"):
            return {}, content

        end_marker = content.find("\n---\n", 4)
        if end_marker == -1:
            return {}, content

        yaml_block = content[4:end_marker]
        body = content[end_marker + 5 :]
        return self._parse_simple_yaml(yaml_block), body

    def _parse_simple_yaml(self, raw_yaml: str) -> dict[str, Any]:
        """Parse a restricted YAML subset used by knowledge metadata headers."""
        parsed: dict[str, Any] = {}
        active_list_key: str | None = None

        for line in raw_yaml.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            if line.startswith("  - ") and active_list_key is not None:
                parsed.setdefault(active_list_key, []).append(line[4:].strip())
                continue

            active_list_key = None
            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()

            if value == "":
                parsed[key] = []
                active_list_key = key
                continue

            if value.startswith("[") and value.endswith("]"):
                items = [item.strip() for item in value[1:-1].split(",") if item.strip()]
                parsed[key] = items
                continue

            if value.lower() in {"null", "none"}:
                parsed[key] = None
                continue

            parsed[key] = value

        return parsed

    def _infer_title(self, path: str, body: str, metadata: dict[str, Any]) -> str:
        """Infer title from metadata, markdown heading, or file name."""
        title = self._normalize_scalar(metadata.get("title"))
        if title:
            return title

        heading_match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
        if heading_match:
            return heading_match.group(1).strip()

        stem = Path(path).stem.replace("_", " ").replace("-", " ")
        return stem.title()

    def _infer_domain(self, path: str, metadata: dict[str, Any]) -> str | None:
        """Infer document domain from metadata or known path patterns."""
        explicit_domain = self._normalize_scalar(metadata.get("domain"))
        if explicit_domain:
            return explicit_domain

        if path.startswith("brand/"):
            return "brand"
        if path.startswith("products/"):
            return "product"
        if path.startswith("operations/"):
            return "operations"
        if path.startswith("technical/"):
            return "technical"

        file_name = Path(path).name
        if file_name in {"endex_identity.md", "endex_team.md"}:
            return "identity"
        if file_name in {"endex_ecosystem.md", "web_solutions.md"}:
            return "ecosystem"
        if file_name in {"saas_catalog.md", "iaaas_catalog.md"}:
            return "catalog"

        return None

    def _normalize_list(self, value: Any) -> list[str] | None:
        if value is None:
            return None
        if isinstance(value, list):
            items = [str(item).strip() for item in value if str(item).strip()]
            return items or None
        if isinstance(value, str):
            items = [item.strip() for item in value.split(",") if item.strip()]
            return items or None
        return None

    def _normalize_scalar(self, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() in {"null", "none", "n/a"}:
            return None
        return text
