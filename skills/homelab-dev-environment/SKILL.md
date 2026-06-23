---
name: homelab-dev-environment
description: Use when a project reaches a "ready to run/preview/test live" point, or when the user says "make X live", "deploy to the homelab", "run it on the server", or asks where an app should run. There is a dedicated self-hosted Coolify PaaS on the majlis-lab homelab — deploy there instead of spinning up a local dev server, using the homelab-coolify MCP tools.
---

# Homelab Dev Environment (Coolify on majlis-lab)

**Do NOT stand up a dev/test/preview server on this PC.** There is a dedicated
homelab server — `majlis-lab` — running **Coolify**, a self-hosted PaaS (private
Heroku/Vercel). It pulls a project straight from its **GitHub repo**, builds it,
and runs it live. That is where apps get tested and demoed.

## During development

- Write code, commit, and push to GitHub as normal on this PC.
- Quick unit tests / linters locally are fine.
- **When the app is ready to run live, do NOT `npm run dev` / start Docker / spin
  up a local server here.** Deploy it to the homelab via the MCP tools below.

## How to deploy (homelab-coolify MCP tools)

The `homelab-coolify` MCP server is bundled with this plugin. Use it directly —
don't ask the user to click around the Coolify UI unless a tool can't do it.

1. **Confirm it's up:** `coolify_health` → expect `OK`. If it fails, the laptop
   (`majlis-lab`) is likely off/asleep — ask the user to wake it.
2. **Redeploy an existing app:** find it with `list_applications`, then
   `deploy(uuid)`. The deploy is **async** — poll `get_application(uuid)` status
   or retry the app URL before declaring success.
3. **Make a brand-new repo live:** `create_app_from_public_repo(...)`. You need a
   `project_uuid` + `environment_name` (from `list_projects` / `get_project`) and
   the `server_uuid` (from `list_servers`; the `localhost` server). Set
   `ports_exposes` to the app's real listening port and pass `ports_mappings`
   (e.g. `"8090:80"`) for LAN access.
4. **Env vars:** `set_env_vars(uuid, {...})`, then redeploy.
5. **Debug:** `get_application_logs(uuid)`.

The live app appears at **`http://10.0.0.34:<host-port>`** on the LAN.

## Gotchas (already learned — apply them)

- **`ports_exposes` must match the app's real port.** Coolify defaults it to
  `3000`; wrong port = broken routing/health checks (nginx → `80`).
- **Auto-generated domains use the PUBLIC/WAN IP** sslip (`*.<wan-ip>.sslip.io`),
  which is **not LAN-reachable**. For LAN use a host **port mapping** (preferred)
  or a **LAN-IP sslip** domain (`*.10.0.0.34.sslip.io`, routed by Traefik).
- **8GB RAM box** — keep deployed apps lightweight; heavy `npm` installs run tight.
- **Confirm with the user before destructive actions** (deleting an app/project),
  even though the root token technically allows them.

## Key facts

| Thing | Value |
|---|---|
| Server | `majlis-lab` — Ubuntu Server 24.04, headless, 8GB RAM |
| LAN IP | `10.0.0.34` |
| Coolify UI | `http://10.0.0.34:8000` (LAN) · `http://100.78.25.5:8000` (Tailscale) |
| Live apps | `http://10.0.0.34:<PORT>` |
| Build types | static, Dockerfile, docker-compose, Nixpacks (auto-detect) |
| SSH | `ssh -i ~/.ssh/homelab_ed25519 ameer@10.0.0.34` |

## For the user (manual access)

- **Is it up?** Open `http://10.0.0.34:8000`; if the Coolify dashboard loads, it's
  up. If not, wake `majlis-lab` and retry after ~1 min.
- **Dashboard:** `http://10.0.0.34:8000` (log in with the admin account) — connect
  repos, deploy, set env vars, view build logs, see live URLs.
- **From outside home:** Tailscale — `http://100.78.25.5:8000` (the connecting
  device must have the Tailscale client signed into the tailnet).
