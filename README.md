# homelab-coolify

A Claude Code **plugin** for deploying GitHub projects to a self-hosted
[Coolify](https://coolify.io) PaaS running on a home lab server (`majlis-lab`),
driven by natural language — *"make X live on the homelab."*

It bundles three things:

1. **MCP server** (`server/`, Python + FastMCP) — typed tools wrapping the Coolify
   REST API for full read + deploy control: health, list servers/projects/apps,
   read logs, set env vars, create apps from a GitHub repo, trigger deploys.
2. **Skill** (`skills/homelab-dev-environment/`) — auto-context that steers agents
   to *deploy on the homelab, not spin up a local dev server*, and tells them how.
3. **Command** (`/homelab-deploy`) — a guided deploy flow.

## Requirements

- A reachable Coolify instance with **API access enabled**
  (Settings → Advanced → API Settings) and a root-scope API token.
- [`uv`](https://docs.astral.sh/uv/) on the machine that runs Claude Code (the MCP
  server launches via `uv run`; `uv` provisions a Python 3.11–3.13 interpreter).

## Install

1. Add the plugin to Claude Code (local path or marketplace), e.g. clone this repo
   and point your plugin config at it.
2. Provide the Coolify credentials as **environment variables** — the token is
   *never* committed. The plugin's `.mcp.json` reads them via expansion:

   ```bash
   export COOLIFY_API_TOKEN="2|…"                  # root-scope Coolify token
   export COOLIFY_BASE_URL="http://10.0.0.34:8000" # optional; default shown
   ```

   (Or set them in your Claude Code settings' MCP env for this server.)

3. Restart Claude Code. Verify with the `coolify_health` tool → `OK`.

## Usage

- Say *"make `owner/repo` live on the homelab"* or run `/homelab-deploy owner/repo`.
- Ask *"what's deployed on the homelab?"* → `list_applications`.
- *"redeploy the hello-world app"* → `deploy(uuid)`.

## Security

- The API token is **root scope** = full control of the Coolify instance. Store it
  as an env var only; **never commit it**. `.gitignore` excludes `.env`/secrets.
- Coolify is LAN-only here; remote access is via Tailscale, not public exposure.
- Agents are instructed to confirm before destructive actions (delete app/project).

## Layout

```
homelab-coolify/
├── .claude-plugin/plugin.json   # manifest
├── .mcp.json                    # registers the MCP server (uv run, env-expanded token)
├── skills/homelab-dev-environment/SKILL.md
├── commands/homelab-deploy.md
└── server/                      # Python / FastMCP MCP server
    ├── pyproject.toml
    └── homelab_coolify/{__init__,coolify,server}.py
```
