"""FastMCP server exposing Coolify deploy/read control as MCP tools.

Phase 1 (read + redeploy): coolify_health, list_servers, list_projects,
list_applications, get_application, get_application_logs, deploy.
Phase 2 (create + env): list_env_vars, set_env_vars, create_app_from_public_repo.

Every tool is a thin wrapper over one Coolify endpoint with typed inputs and
structured output. Gotchas learned by hand are baked into the docstrings so the
calling agent applies them.
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from .coolify import CoolifyClient

mcp = FastMCP("homelab-coolify")

_client: CoolifyClient | None = None


def _c() -> CoolifyClient:
    """Lazily build the client so a missing token surfaces as a tool error,
    not an import-time crash that kills the whole MCP connection."""
    global _client
    if _client is None:
        _client = CoolifyClient()
    return _client


def _summarize_apps(apps: Any) -> list[dict[str, Any]]:
    if not isinstance(apps, list):
        return apps
    keep = ("uuid", "name", "status", "fqdn", "git_repository", "git_branch", "build_pack")
    return [{k: a.get(k) for k in keep} for a in apps if isinstance(a, dict)]


# ── Phase 1: read ───────────────────────────────────────────────────
@mcp.tool
def coolify_health() -> str:
    """Probe whether the Coolify PaaS is up. Returns 'OK' when reachable."""
    return _c().health()


@mcp.tool
def list_servers() -> Any:
    """List Coolify servers (use to resolve the 'localhost' server_uuid for deploys)."""
    return _c().list_servers()


@mcp.tool
def list_projects() -> Any:
    """List Coolify projects. Call get_project(uuid) for a project's environments."""
    return _c().list_projects()


@mcp.tool
def get_project(uuid: str) -> Any:
    """Get one project incl. its environments (need environment_name to create apps)."""
    return _c().get_project(uuid)


@mcp.tool
def list_applications() -> Any:
    """List all deployed apps (uuid, name, status, fqdn, repo). Trimmed for brevity —
    call get_application(uuid) for the full object."""
    return _summarize_apps(_c().list_applications())


@mcp.tool
def get_application(uuid: str) -> Any:
    """Full detail for one application, including ports_exposes and ports_mappings."""
    return _c().get_application(uuid)


@mcp.tool
def get_application_logs(uuid: str, lines: int = 100) -> Any:
    """Runtime logs for an application (most recent `lines`)."""
    return _c().get_application_logs(uuid, lines)


# ── Phase 1: deploy ─────────────────────────────────────────────────
@mcp.tool
def deploy(uuid: str, force: bool = False) -> Any:
    """Trigger a (re)deploy of an existing application by its uuid.

    Returns the deployment uuid(s). The deploy is ASYNC — the container is not
    up the instant this returns; poll get_application(uuid) status or retry the
    app URL before reporting success/failure.
    """
    return _c().deploy(uuid, force)


# ── Phase 2: env vars ───────────────────────────────────────────────
@mcp.tool
def list_env_vars(uuid: str) -> Any:
    """List an application's environment variables."""
    return _c().list_env_vars(uuid)


@mcp.tool
def set_env_vars(uuid: str, variables: dict[str, str], is_literal: bool = True) -> Any:
    """Bulk upsert environment variables for an application.

    `variables` is a simple {KEY: VALUE} map. Set is_literal=True (default) so
    values are not interpolated by the shell. Redeploy afterwards for changes to
    take effect.
    """
    data = [
        {"key": k, "value": v, "is_literal": is_literal} for k, v in variables.items()
    ]
    return _c().set_env_vars(uuid, data)


# ── Phase 2: create ─────────────────────────────────────────────────
@mcp.tool
def create_app_from_public_repo(
    project_uuid: str,
    server_uuid: str,
    environment_name: str,
    git_repository: str,
    ports_exposes: str,
    name: str | None = None,
    git_branch: str = "main",
    build_pack: str = "dockerfile",
    ports_mappings: str | None = None,
    domains: str | None = None,
    base_directory: str | None = None,
    dockerfile_location: str | None = None,
    deploy_now: bool = True,
) -> dict[str, Any]:
    """Create an application from a PUBLIC GitHub repo and make it live on the homelab.

    The headline "make X live" tool. Verified-correct defaults baked in:
      - ports_exposes is REQUIRED and must be the app's real listening port
        (e.g. "80" for nginx). Coolify otherwise defaults it to "3000" and
        Traefik/health-checks point at the wrong port.
      - build_pack one of: nixpacks | static | dockerfile | dockercompose.
      - For LAN access, pass ports_mappings like "8090:80" (host:container).
        Coolify's auto-generated domain uses the PUBLIC/WAN IP sslip, which is
        NOT LAN-reachable. As an alternative to a port mapping you may pass a
        LAN-IP sslip `domains` value like "http://myapp.10.0.0.34.sslip.io".

    Flow: create (no instant deploy) → PATCH ports_mappings (if given, since the
    create endpoint's support for it is unconfirmed) → deploy. Returns the new
    application uuid plus the deploy result.
    """
    payload: dict[str, Any] = {
        "project_uuid": project_uuid,
        "server_uuid": server_uuid,
        "environment_name": environment_name,
        "git_repository": git_repository,
        "git_branch": git_branch,
        "build_pack": build_pack,
        "ports_exposes": ports_exposes,
        "instant_deploy": False,
    }
    if name:
        payload["name"] = name
    if domains:
        payload["domains"] = domains
    if base_directory:
        payload["base_directory"] = base_directory
    if dockerfile_location:
        payload["dockerfile_location"] = dockerfile_location

    created = _c().create_app_from_public_repo(payload)
    app_uuid = created.get("uuid") if isinstance(created, dict) else None
    result: dict[str, Any] = {"created": created, "uuid": app_uuid}

    if app_uuid and ports_mappings:
        result["port_mapping_patch"] = _c().update_application(
            app_uuid, {"ports_mappings": ports_mappings}
        )

    if app_uuid and deploy_now:
        result["deploy"] = _c().deploy(app_uuid)

    return result


def main() -> None:
    mcp.run()  # stdio transport (default)


if __name__ == "__main__":
    main()
