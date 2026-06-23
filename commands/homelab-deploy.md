---
description: Deploy a GitHub project to the homelab Coolify PaaS (make it live on majlis-lab)
argument-hint: "[repo or app name] (e.g. owner/repo, or an existing app to redeploy)"
---

Deploy to the homelab Coolify PaaS using the `homelab-coolify` MCP tools. Target: **$ARGUMENTS**

Follow this flow:

1. **Health check** — call `coolify_health`. If it isn't `OK`, stop and tell the
   user the homelab (`majlis-lab`) appears down; ask them to wake it.

2. **Decide redeploy vs. create:**
   - Run `list_applications`. If `$ARGUMENTS` matches an existing app (by name or
     git_repository), this is a **redeploy** → call `deploy(uuid)`.
   - Otherwise it's a **new deploy** from a public GitHub repo → go to step 3.

3. **New deploy** — gather the required inputs, asking the user only for what you
   can't infer:
   - `server_uuid` from `list_servers` (the `localhost` server).
   - `project_uuid` + `environment_name` from `list_projects` / `get_project`
     (offer to use an existing project or ask which one).
   - `ports_exposes` = the app's **real** listening port (inspect the repo:
     nginx/Dockerfile `EXPOSE`, framework default, etc. — never assume 3000).
   - `ports_mappings` like `"<hostport>:<containerport>"` for LAN access.
   - `build_pack` (`dockerfile` if the repo ships a Dockerfile, else `nixpacks`/
     `static` as appropriate).
   Then call `create_app_from_public_repo(...)`.

4. **Verify (deploys are async):** poll `get_application(uuid)` status and/or fetch
   the live URL `http://10.0.0.34:<host-port>` until it responds, before reporting
   success. On failure, pull `get_application_logs(uuid)` and diagnose.

5. **Report** the live URL and final status to the user.

Confirm with the user before any destructive change. Keep apps lightweight — it's
an 8GB box.
