# Remote Full Functional Check — MCP Self-Service Onboarding of test-api-server

Paste this whole file as the task prompt on the **remote host**. That host must
already have: MCP client access to the target proxy, a web/HTTP client (curl),
and SSH access to the target machine (`~/.ssh/id_rsa`, no passphrase assumed —
adjust if one is set).

---

## Context

- **Target machine**: this host (`webr0ck@<TARGET_TAILSCALE_IP>`), reachable
  over Tailscale. Run `tailscale ip -4` on the target if the IP is unknown.
- **SSH**: `ssh -i ~/.ssh/id_rsa webr0ck@<TARGET_TAILSCALE_IP>`
- **MCP Security Platform proxy** (already running on the target via the lab
  stack): MCP endpoint `http://<TARGET_TAILSCALE_IP>:8000/mcp`, OAuth 2.1 PKCE
  via Keycloak at `http://<TARGET_TAILSCALE_IP>:8082/realms/mcp`. Do not use
  static bearer tokens for user auth — PKCE only.
- **test-api-server** (`~/Code/test-api-server` on the target, dependency-free
  Python, no install needed): two HTTP listeners —
  - `http://<TARGET_TAILSCALE_IP>:9191` — read-only, **no auth**.
  - `http://<TARGET_TAILSCALE_IP>:9292` — read/write, **Bearer token auth**.
  - Endpoints: `GET /health`, `GET /policies`, `GET /policies/{id}`,
    `POST /policies/{id}/lines` (RW only), `PATCH /policies/{id}/lines/{n}` (RW only).
- A prior local-only check (`mcp-gateway-check-2026-07-04.md` in the same repo)
  found several onboarding/gateway bugs. Those were tracked and reportedly
  fixed on 2026-07-07 (Codex review remediation program + generic OAuth wiring
  gaps closed). This run should independently re-verify that, from a genuinely
  remote network path this time (not localhost-to-localhost).

## Goal

Prove, end-to-end, from a remote client, that the MCP self-service onboarding
flow can register **both** `test-api-server` listeners as MCP tools through
the platform and that a caller can actually invoke them post-approval — not
just that the wizard tools respond.

## Steps

1. **SSH sanity check.** SSH into the target with `-i ~/.ssh/id_rsa`. Confirm
   `test-api-server` is running (`curl http://127.0.0.1:9191/health` and
   `:9292/health` on the target itself). If not running, start it: `cd
   ~/Code/test-api-server && python3 server.py &` (or over SSH with nohup).
   Confirm the MCP proxy stack is up: `curl http://127.0.0.1:8000/health/ready`.

2. **Reachability from the remote host.** From the remote host (not via SSH,
   direct over Tailscale), confirm you can reach:
   - `curl http://<TARGET_TAILSCALE_IP>:9191/health`
   - `curl http://<TARGET_TAILSCALE_IP>:9292/health`
   - `curl http://<TARGET_TAILSCALE_IP>:8000/health/ready`
   If any of these fail, that's a finding (firewall/bind-address issue) — stop
   and report it rather than guessing around it.

3. **Authenticate to the proxy.** Complete OAuth 2.1 PKCE against
   `http://<TARGET_TAILSCALE_IP>:8082/realms/mcp` to get a session against the
   MCP endpoint. Record which role/user you land as (`platform_info` /
   `get_my_profile`).

4. **Onboard the no-auth listener (port 9191).**
   - Call `plan_mcp_server` and follow its guided questions for a read-only,
     no-credential upstream.
   - Call `get_auth_mode_recommendation` describing: no auth, GET-only,
     read-only policy lookup API.
   - Call `get_server_scaffold` for the recommended auth mode and sanity
     check the generated scaffold references `http://<TARGET_TAILSCALE_IP>:9191`
     (not `127.0.0.1` — the upstream must be reachable from wherever the
     platform's MCP runtime containers actually execute, so also verify from
     inside the target's container network if `127.0.0.1` won't resolve there).
   - Call `submit_mcp_server` with:
     ```json
     {
       "name": "test-api-readonly",
       "description": "Read-only policy API on test-api-server, no upstream auth.",
       "upstream_url": "http://<TARGET_TAILSCALE_IP>:9191",
       "injection_mode": "none",
       "has_write_ops": false,
       "data_categories": ["internal_docs", "public"]
     }
     ```
   - Poll `check_submission_status` until it resolves (scan result +
     reviewer/auto-approval outcome). Record the full response, including any
     scan findings.

5. **Onboard the auth listener (port 9292).**
   - Repeat step 4's flow, this time describing Bearer-token auth, read/write
     operations enabled.
   - Confirm `get_auth_mode_recommendation` recommends a credential injection
     mode (not `none`), and that the scaffold/submission wires the bearer
     token through the platform's credential broker rather than hardcoding it.
   - Submit with `has_write_ops: true`, `injection_mode` set to whatever was
     recommended (record it), and provide/register the credential
     (`security-token`, or whatever `server.py --bearer-token` was started
     with on the target) via whatever credential-provisioning step the flow
     requires — do not skip credential setup and call it done.
   - Poll `check_submission_status` to resolution.

6. **Post-approval invocation.** For each of the two newly submitted servers
   that reaches an approved/active state:
   - `list_available_mcps` — confirm both appear, `enabled_for_your_profile: true`.
   - `list_registered_tools` — confirm their tools are listed (e.g.
     `list_policies`, `search_policies`, `get_policy` for read-only; plus
     `add_policy_line` / `update_policy_line` equivalents for the RW one).
   - `invoke_tool` each read tool with a real argument (e.g. `search_policies`
     with `q=firewall`) and confirm a real payload comes back, not an
     entitlement/auth/"Unknown tool" error.
   - `invoke_tool` a write op against the RW server (e.g. add a policy line)
     and confirm it actually lands — verify by `GET`ting the policy directly
     against `:9292` over SSH/curl on the target and checking the new line is
     present.
   - If a submission is stuck pending human review instead of auto-approving,
     say so explicitly rather than treating it as a dead end — note what
     review step is blocking it.

7. **Negative/boundary checks** (don't skip — these are where the prior check
   found real bugs):
   - Call `invoke_tool` against the RW server's write tool *without* having
     completed credential provisioning for a second, unrelated profile (or
     while unauthenticated) — expect a clean denial, not a crash or silent
     no-auth passthrough.
   - Call a tool name that doesn't exist on either server — expect a clean
     "not found," not a 500 or a hang.
   - Confirm the no-auth server's tools reject any accidental write attempt
     (there shouldn't be write tools generated for it at all — check the
     scaffold from step 4 didn't hallucinate `POST`/`PATCH` tools for the
     read-only listener).

## Output

Write results to a new file
`~/Code/test-api-server/mcp-remote-full-check-<DATE>.md` on **this** host
(mirror the structure of `mcp-gateway-check-2026-07-04.md`: run context header,
Status summary split into Working / Blocked / Broken, then a full
request/response log in order). Be explicit about which prior 2026-07-04
findings are now fixed vs. still reproducible vs. newly broken.
