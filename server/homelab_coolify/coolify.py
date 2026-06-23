"""Thin, typed REST client for the Coolify API.

Reads configuration from the environment:
  COOLIFY_BASE_URL    e.g. http://10.0.0.34:8000   (default)
  COOLIFY_API_TOKEN   root-scope Bearer token       (required)

All write/destructive control lives in the MCP tool layer; this module is a
plain HTTP wrapper — one method per endpoint, returns parsed JSON.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://10.0.0.34:8000"


class CoolifyError(RuntimeError):
    """Raised when the Coolify API returns a non-2xx response."""


class CoolifyClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = (base_url or os.environ.get("COOLIFY_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.token = token or os.environ.get("COOLIFY_API_TOKEN")
        if not self.token:
            raise CoolifyError(
                "COOLIFY_API_TOKEN is not set. Export the root-scope Coolify API "
                "token (see the plugin README) before launching the MCP server."
            )
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )

    # ── low-level ────────────────────────────────────────────────────
    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            resp = self._client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise CoolifyError(f"Cannot reach Coolify at {self.base_url}: {exc}") from exc
        if resp.status_code >= 400:
            raise CoolifyError(
                f"{method} {path} → HTTP {resp.status_code}: {resp.text[:600]}"
            )
        if not resp.content:
            return None
        ctype = resp.headers.get("content-type", "")
        if "application/json" in ctype:
            return resp.json()
        return resp.text

    # ── health (no /v1 prefix) ───────────────────────────────────────
    def health(self) -> str:
        """GET /api/health — plain 'OK' when Coolify is up."""
        return self._request("GET", "/api/health")

    # ── read ─────────────────────────────────────────────────────────
    def list_servers(self) -> Any:
        return self._request("GET", "/api/v1/servers")

    def list_projects(self) -> Any:
        return self._request("GET", "/api/v1/projects")

    def get_project(self, uuid: str) -> Any:
        return self._request("GET", f"/api/v1/projects/{uuid}")

    def list_applications(self) -> Any:
        return self._request("GET", "/api/v1/applications")

    def get_application(self, uuid: str) -> Any:
        return self._request("GET", f"/api/v1/applications/{uuid}")

    def get_application_logs(self, uuid: str, lines: int = 100) -> Any:
        return self._request(
            "GET", f"/api/v1/applications/{uuid}/logs", params={"lines": lines}
        )

    def list_env_vars(self, uuid: str) -> Any:
        return self._request("GET", f"/api/v1/applications/{uuid}/envs")

    # ── write ────────────────────────────────────────────────────────
    def set_env_vars(self, uuid: str, data: list[dict[str, Any]]) -> Any:
        """PATCH bulk env upsert. `data` items: {key, value, is_literal?, ...}."""
        return self._request(
            "PATCH", f"/api/v1/applications/{uuid}/envs/bulk", json={"data": data}
        )

    def create_app_from_public_repo(self, payload: dict[str, Any]) -> Any:
        """POST /api/v1/applications/public — create app from a public GitHub repo."""
        return self._request("POST", "/api/v1/applications/public", json=payload)

    def update_application(self, uuid: str, payload: dict[str, Any]) -> Any:
        """PATCH /api/v1/applications/{uuid} — edit fields (e.g. ports_mappings)."""
        return self._request("PATCH", f"/api/v1/applications/{uuid}", json=payload)

    def deploy(self, uuid: str, force: bool = False) -> Any:
        """GET /api/v1/deploy?uuid=&force= — trigger (re)deploy; returns deployment uuid(s)."""
        return self._request(
            "GET", "/api/v1/deploy", params={"uuid": uuid, "force": str(force).lower()}
        )

    def close(self) -> None:
        self._client.close()
