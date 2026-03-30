"""Minimal AIChat client for stateless text generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from config.settings import get_settings


@dataclass(slots=True)
class AIChatResult:
    """Normalized AIChat response payload."""

    text: str
    raw: dict[str, Any]


class AIChatClient:
    """Internal client for AIChat stateless generation endpoint."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        stateless_path: str | None = None,
        timeout_seconds: int | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.aichat_base_url).rstrip("/")
        self.stateless_path = stateless_path or settings.aichat_stateless_path
        self.timeout_seconds = timeout_seconds or settings.aichat_timeout_seconds
        self._transport = transport

    def generate_stateless(
        self,
        *,
        message: str,
        model: str,
        system_prompt: str = "",
        context_type: str | None = "general",
        image_paths: list[str] | None = None,
    ) -> AIChatResult:
        """Call AIChat stateless endpoint and normalize text response."""
        payload: dict[str, Any] = {
            "message": message,
            "model": model,
            "system_prompt": system_prompt,
            "context_type": context_type,
            "image_paths": image_paths,
        }
        url = self._build_url(self.stateless_path)

        with httpx.Client(timeout=self.timeout_seconds, transport=self._transport) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            raw = response.json()

        text = self._extract_text(raw)
        return AIChatResult(text=text, raw=raw if isinstance(raw, dict) else {"raw": raw})

    def _build_url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        normalized = path if path.startswith("/") else f"/{path}"
        return f"{self.base_url}{normalized}"

    def _extract_text(self, raw: Any) -> str:
        if isinstance(raw, dict):
            for key in ("response", "answer", "text", "message"):
                value = raw.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        if isinstance(raw, str):
            return raw.strip()
        return ""
