# homelab-coolify-server

The MCP server half of the `homelab-coolify` Claude Code plugin. A
Python/[FastMCP](https://github.com/jlowin/fastmcp) stdio server that wraps the
[Coolify](https://coolify.io) REST API.

## Run standalone (for development)

```bash
cd server
export COOLIFY_API_TOKEN="…"          # root-scope Coolify token
export COOLIFY_BASE_URL="http://10.0.0.34:8000"   # optional; this is the default
uv run homelab-coolify-server
```

It speaks MCP over stdio — normally Claude Code launches it via the plugin's
`.mcp.json`, not by hand.

## Tools

| Tool | Purpose |
|---|---|
| `coolify_health` | Up/down probe |
| `list_servers` / `list_projects` / `get_project` | Resolve uuids for deploys |
| `list_applications` / `get_application` / `get_application_logs` | Read app state + logs |
| `deploy(uuid, force)` | (Re)deploy an existing app |
| `list_env_vars` / `set_env_vars` | Read/upsert env vars |
| `create_app_from_public_repo(...)` | Create + deploy an app from a public GitHub repo |

## Config

| Env var | Default | Required |
|---|---|---|
| `COOLIFY_API_TOKEN` | — | **yes** |
| `COOLIFY_BASE_URL` | `http://10.0.0.34:8000` | no |
