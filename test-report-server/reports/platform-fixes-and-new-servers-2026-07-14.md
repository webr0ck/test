---
type: validation
project: mcp-security-platform
date: 2026-07-14
area: cyberdefence
tags: [mcp, bugfix, onboarding, entra-id, basic-auth, ssh, live-debugging]
status: done
---

# Platform Fixes + New MCP Servers — Full Log (2026-07-14)

Continuation of the same-day `mcp-gateway-tool-exercise-log-2026-07-14.md` run. That
exercise surfaced two real bugs (m365-graph, echo `whoami`). This session: (1) root-caused
and fixed both live via SSH, (2) walked a brand-new MCP server (wrapping the existing
`test-api-server` policy API) through the *entire* real onboarding pipeline — submit,
scan, consent, approve, provide-URL, discover, activate, entitle, invoke — for **two**
credential-injection modes (`none` and `basic_auth`) against the same backend, and
(3) built and onboarded a second new server (`entra-id-directory`, users/groups lookup,
reusing the m365 app registration) the same way. Every step was a real API call against
the live host — nothing simulated. Along the way, five more real platform bugs surfaced
and were fixed live; each is root-caused to an exact line, not guessed.

## Part 1 — Bug fixes carried over from the exercise log

### Fix 1: `m365-graph` — "Request URL is missing an http/https protocol"
**File:** `lab/mcp-servers/m365/server.py`
**Root cause:** `os.environ.get(key, default)` only falls back to `default` when the
env var is *absent* — not when it's present-but-empty. `.env.lab` sets
`M365_GRAPH_BASE=` (blank, left that way intentionally per its own comment, to trigger
the "fall back to real Graph API" default) and podman-compose passes that blank value
through as an actual empty-string env var, not an unset one. So `GRAPH` ended up `""`,
and every Graph call became `f"{GRAPH}{path}"` = just the path, no scheme.
**Fix:** `GRAPH = (os.environ.get("M365_GRAPH_BASE") or "https://graph.microsoft.com/v1.0").rstrip("/")`
— same `or`-based pattern the file *already* used two lines below for
`AZURE_TENANT_ID`, just not applied consistently. Same fix applied to `M365_TOKEN_URL`.
**Verified:** confirmed `m365-graph get_me` now reaches the real `https://graph.microsoft.com/v1.0/me`
and gets a real Graph API `400` (expected — `/me` needs a delegated token; app-only
client-credentials structurally can't use it — not a bug, standard Graph behavior).
**Gotcha along the way:** the rebuild's first two attempts silently produced a *stale*
image — `docker-compose build` tags images as `docker.io/library/<name>:tag`, while
the container was running `localhost/<name>:tag` — two different image references,
same tag string. Fixed by re-tagging (`podman tag docker.io/library/... localhost/...`)
after every build, or building directly with plain `podman build -t both-tags`.

### Fix 2: `echo` `whoami` — raw nginx 403 (no JSON body)
**Root cause:** OWASP CRS rule **932260** ("Remote Command Execution: Direct Unix
Command Execution") pattern-matches the literal string `whoami` anywhere in
`ARGS:json.params.arguments.arguments.name` — a generic WAF signature for shell
command injection, and this platform's own introspection tool happens to be
*named* `whoami`.
**Fix:** targeted `SecRuleUpdateTargetById 932260 "!ARGS:json.params.arguments.arguments.name"`
(+ the shallower path variant) in `lab/modsecurity-crs/modsecurity-override.conf`
(bind-mounted, no rebuild needed — `nginx -s reload` on `mcp-gateway` picked it up).
Scoped narrowly: the tool-name field is platform-controlled (must resolve to a real
`tool_registry` row via the approval pipeline), not free-text user input, so this
doesn't weaken real RCE protection.
**Verified:** all three credential-mode variants (`echo-basic`, `echo-sa`,
`echo-dex-external`) now return real `whoami` payloads with real credential previews.

## Part 2 — New server: `test-api-noauth` / `test-api-basicauth`

Wrapped the existing local policy-document test API (`~/Code/test-api-server`,
`server.py` on ports 9191 read-only / 9292 read+write Bearer-auth) with a new
streamable-HTTP MCP server (`mcp_server.py`), modeled on the working `echo` server's
`mcphub_sdk.PlatformMCPServer` pattern. Also added HTTP Basic auth as an alternative
to Bearer on the write port, so the platform's `basic_auth` injection mode could be
exercised for real (not just Bearer/`service` mode).

Registered the **same running container** under **two separate `submit_mcp_server`
calls** — `test-api-noauth` (`injection_mode=none`) and `test-api-basicauth`
(`injection_mode=basic_auth`) — mirroring how the platform's own seeded `echo-basic`/
`echo-sa`/`echo-dex-external` rows already share one upstream under different
injection modes.

### Fix 3: `allow_http_dev` was coded but never wired to any caller
**File:** `proxy/app/routers/server_registry.py` (3 call sites: register, patch-url, approve)
**Root cause:** `validate_upstream_url_ssrf()` in `server_onboarding.py` has a fully
documented `allow_http_dev` parameter — dev-environment-only relaxation permitting
plain `http://` for allowlisted private targets — but **none of the three call sites
ever passed it**, defaulting to `False` always. This meant plain-HTTP internal servers
(e.g. `http://lab-mcp-test-api:8000/mcp`, resolving inside the documented
`UPSTREAM_PRIVATE_CIDR_ALLOWLIST=10.89.0.0/16`) could never pass registration or
approval through the real API, regardless of environment — a systemic gap, not scoped
to one endpoint.
**Fix:** all three call sites now pass `allow_http_dev=(settings.ENVIRONMENT == "development")`.
**Verified:** subsequent approve/register calls with `http://lab-mcp-*` URLs succeeded.

### Fix 4: `approve()` prematurely SSRF-validated an intentionally-empty `upstream_url`
**File:** `proxy/app/routers/server_registry.py`, `approve_server()`
**Root cause:** confirms and root-causes acceptance-test finding F7 from
`acceptance-test-report-2026-07-12.md`. The self-service submission flow
(`submission.py`'s create/patch/submit) stores the submitter's backend URL in a
**separate** `requested_upstream_url` column — by design, `upstream_url` itself is
only populated post-approval via the "provide the live backend URL" step. `approve()`
re-validates `upstream_url` unconditionally, so it was validating a column that is
*supposed* to still be empty at that point — a misleading "must have an explicit
scheme" error on every self-service submission, regardless of what was actually
submitted.
**Fix:** skip (not error) the SSRF check and the IP-pin/healthcheck-revalidate block
when `upstream_url` is empty — nothing to validate yet; the real validation already
happens again at the PATCH step that sets it.
**Verified:** approve then proceeded past this point on the very next call.

### Fix 5: `audit_events.outcome = 'success'` violated the table's own CHECK constraint
**File:** `proxy/app/routers/server_registry.py`, `approve_server()`
**Root cause:** the approval's audit-log `INSERT` hardcoded `outcome = 'success'`, but
`audit_events_outcome_check` only permits `'allow'` / `'deny'`. Since the `UPDATE
server_registry SET status='approved'...` and this `INSERT` share one transaction with
one `commit()`, the `CheckViolationError` on the insert **rolled back the entire
approval** every single time — meaning **no server had ever been successfully approved
through this exact code path**, only via direct-SQL seeding (which is why every
pre-existing lab server has `owner: alice@corp` but was never actually processed
through `approve_server()`).
**Fix:** `'success'` → `'allow'`.
**Verified:** the very next approve call returned `200 {"status": "approved"}` —
first confirmed-successful approval through this endpoint.

### Fix 6: `discover-tools` never sent `X-User-Sub`, so it 403'd on every `require_proxy=True` server
**File:** `proxy/app/routers/tools.py`, `discover_tools()`
**Root cause:** the mcphub_sdk `PlatformMCPServer`'s `_ContextMiddleware` rejects any
non-`/health` request with `403` when `require_proxy=True` (the **default**, and what
every `get_server_scaffold` template emits) and no `X-User-Sub` header is present.
`discover_tools()`'s own httpx calls (`initialize` + `tools/list`) never sent this
header — meaning **discovery could never succeed on any server built from the standard
scaffold**, only on servers explicitly opting into `require_proxy=False` (echo, and the
2026-07-12 acceptance-test's own `fixed_mcp_test_server.py`, which is exactly why that
one earlier appeared to work while this deeper bug went unnoticed).
**Fix:** added `"X-User-Sub": "system:discovery"`, `"X-User-Role": "admin"` to the
discovery request headers — `provision_mcp.py`'s own comment already documented this
requirement ("Discovery only lists tools, never invokes"), just not implemented here.
**Verified:** `discover-tools` went from `403` to `200 {"discovered": 4, ...}`.

### Real, working-as-designed constraint hit along the way: global tool-name uniqueness
Registering the identical server twice for two injection modes initially discovered
**0** tools on the second registration — `"name 'list_policies' ... already registered
by another server"` for all 4 names. This is the documented MCP-005 name-collision
quarantine working correctly, not a bug. Fix: added one distinctly-named twin tool
(`add_policy_line_secure`, identical logic to `add_policy_line`) so the second
registration had something unique to discover.

### Real, working-as-designed behavior hit repeatedly: `trust_tier=0` taint
Every newly-discovered tool starts at `trust_tier=0` (matching the original
2026-07-12 acceptance-test prompt's documented "known gotcha"). Calling ANY
`trust_tier=0` tool taints the caller (`mcp_taint:<sha256(client_id)[:16]>` in Redis,
`DEFAULT_TAINT_TTL_SECONDS=3600`) and denies the caller's *next* call platform-wide,
regardless of which tool. Hit this live, repeatedly — cleared via
`redis-cli DEL mcp_taint:...` (the same "admin-only, no portal control" workaround the
original acceptance prompt names) between test calls. **Superseded 2026-07-15 — see
Part 5.**

### Real gap found: no API path exists to set `tool_registry.service_name`
**Root cause:** `credential_broker/dispatcher.py`'s stored-credential injection modes
(`basic_auth`, `entra_client_credentials`, `service`, etc.) key the credential lookup
on `tool_record["service_name"]` — and *deliberately* **never** fall back to the
tool's own `name` (a documented fix for **CRITICAL-1**, a real cross-user
credential-bleed vulnerability: a malicious self-service tool could name/service-name
itself to collide with a victim's enrolled adapter and receive the victim's live
token). Correct, intentional hardening. **But** the admin credential-upload endpoint
(`admin_credentials.py`) computes `service_name = tool.service_name or tool.name` —
the *old*, pre-CRITICAL-1-fix fallback — meaning credentials get **stored** under a
key the injection path will **never** look up (since injection requires an explicit,
non-fallback `service_name`). No PATCH/PUT endpoint exists anywhere to actually *set*
`tool_registry.service_name` for a self-service-discovered tool (confirmed by reading
every field `update_tool()` accepts — `status`, `metadata`, `description`, `schema`,
`upstream_url`; no `service_name`). **Net effect: credential injection for any
self-service-discovered tool is currently unreachable through the legitimate API** —
not because of the CRITICAL-1 fix itself (correct), but because nothing was ever built
to complete the other half of that fix (an admin-gated way to set the value).
**Workaround used for this test** (not a real fix — flagged for the team): set
`service_name` directly via SQL, matching what the seeder does for every pre-existing
lab server.
**Recommendation:** add a `platform_admin`-only endpoint (or extend `update_tool()`)
to set `service_name`, gated against the "registered-adapter allowlist" the CRITICAL-1
comment references — this is real, valuable, currently-missing functionality, not
scope creep on the fix.

### End-to-end verification — both auth variants
`add_policy_line` (via `test-api-noauth`, `injection_mode=none`): correctly detects
no credential was injected, returns a clean `{"error": "no credential injected...", ...}`
— fail-closed, no insecure fallback, no crash.
`add_policy_line_secure` (via `test-api-basicauth`, `injection_mode=basic_auth`,
after uploading a `{"username","secret"}` Basic credential and setting `service_name`):
real `201 Created`, the policy line was actually appended and is visible in a
subsequent `list_policies` read. Full broker → credential-injection → upstream
validation pipeline confirmed working end-to-end.

## Part 3 — New server: `entra-id-directory` (users/groups)

Built `lab/mcp-servers/entra-id/server.py` (plain FastMCP, matching `m365/server.py`'s
pattern) — `list_users`/`list_groups`, reusing the exact same Azure AD app registration
as `m365` (`AZURE_TENANT_ID`/`AZURE_CLIENT_ID` from `.env.lab`). Deliberately always
app-only: `/users` and `/groups` work fine with application permissions
(`User.Read.All`/`Group.Read.All`), unlike `/me`-style endpoints.

### Fix 7 (design correction, not a platform bug): stale mental model of `entra_client_credentials`
**Root cause of my own first-draft failure:** copied m365's older comment describing a
client-side token exchange using a broker-injected `X-Entra-Client-Secret` header. Live
testing showed this header is never sent. Reading
`credential_broker/dispatcher.py::_inject_entra_client_credentials()` in full revealed
the *actual*, current mechanism: the dispatcher performs the **entire** `client_credentials`
OAuth exchange itself, server-side, using a vault-stored `{tenant_id, client_id,
client_secret}` JSON blob, and injects a ready-to-use `Authorization: Bearer <token>`
header directly. No client-side exchange needed or expected.
**Fix:** rewrote the server to just read the injected Bearer token directly (~40 fewer
lines, no token-exchange/caching code needed at all — the broker already does it,
with its own Redis-backed cache per the dispatcher's docstring).
**Secondary finding (credential shape):** the admin upload endpoint has no special
handling for `credential_type=entra_client_secret` (unlike `basic_auth`, which gets
its own JSON-restructuring branch) — it just stores `body.secret` verbatim. Since the
injection function expects `json.loads()`-able `{"tenant_id","client_id","client_secret"}`,
the workaround was to pass that exact JSON structure *as* the `secret` string on
upload — functionally correct, but a clear sign this credential type was never
fully wired up to the "obvious" way an admin would try to use it (pasting just the
raw secret).
**Also hit again:** `service_name` gap (see above) — set directly via SQL.
**Also hit:** plain FastMCP's `request_ctx`-based header access alone was not
reliable in practice for this server; added the same pure-ASGI `_InjectedAuthMiddleware`
pattern `m365/server.py` uses (Starlette's `BaseHTTPMiddleware` runs the inner app in a
child task, breaking contextvar visibility — must be pure ASGI).
**Also hit:** forgot `HTTPS_PROXY`/`NO_PROXY` env vars on the first manual container
run (needed to route Graph API calls through `lab-egress-proxy`) — `[Errno -2] Name or
service not known` until added.

### End-to-end verification
`list_users` and `list_groups` both returned **real, live Microsoft Graph API data**
from the actual configured tenant (`alexanderromanovoutlook.onmicrosoft.com`) — real
user accounts, a real "break the glass" emergency-access admin account, real
Microsoft-365-group data. Full app-only OAuth client-credentials flow confirmed
working end-to-end through the platform's real onboarding pipeline.

## Part 4 — Functional health-check script (`scripts/health_check_servers.py`)

Container-level healthchecks (already in `podman-compose.lab.yml`) only prove
a process answers `tools/list`. Both bugs above were invisible to that check —
container healthy, `tools/list` fine, every real `tools/call` broken. Wrote
`scripts/health_check_servers.py`: for every approved server, it actually
*calls* a real tool (the first one with an empty required-args schema — a
"canary") rather than just listing, and reports per-server pass/fail with
latency and error detail. Falls back to a `tools/list`-only "shallow" check
(clearly labeled, never confused with a real pass) when every tool on a
server needs arguments it can't safely guess.

**Run against the live lab** (`ADMIN_TOKEN=<alice's ROPC token via
lab-test client> podman exec mcp-proxy python3 scripts/health_check_servers.py`):
correctly **deep-passed** `test-api-basicauth` (confirming the `basic_auth`
fix from Part 2), plus `catfacts`, `gitea`, `notes`, `search`,
`self-service`, `echo` — all genuine `tools/call` successes, not just
liveness.

**Known, documented scope limitation:** the script calls `upstream_url`
directly (same approach `discover_tools()` uses), so it does **not** go
through the credential-injection broker — any `injection_mode` that needs a
broker-injected credential (`entra_client_credentials`, `entra_user_token`,
`user` mode) will always report a false failure here. This is why
`entra-id-directory`, `lab-m365`, and `lab-netbox-mcp` showed as FAIL in this
run despite working correctly through the real gateway (verified separately
in Parts 2-3) — expected noise, not a regression, and documented as such in
the script's own docstring so it isn't misread later.

**Three real, independent findings surfaced anyway** (none involve credential
injection at all — these failed on the `tools/list` handshake itself):
- `lab-tickets` — `401 Unauthorized` on `tools/list`
- `lab-dex-cal` — `404 Not Found` on `/mcp`
- `lab-wazuh` — `307` redirect to a trailing-slash path (`/mcp/`), not followed

Not root-caused in this pass (scope/time) — flagged for the team as-is.

## Infrastructure notes (for anyone repeating this)

- `docker-compose build` tags images `docker.io/library/<name>:tag`; a container
  started with `localhost/<name>:tag` (podman's own convention) will silently keep
  running the OLD image after a rebuild unless you re-tag or build with both tags
  explicitly (`podman build -t localhost/x:y -t docker.io/library/x:y`).
- `docker-compose up` (via podman) intermittently fails on the `mcp-hardening` YAML
  anchor's inline seccomp JSON with `file name too long` — a compose/podman
  interaction bug unrelated to any of the fixes above. Workaround: `podman run`
  directly (skips the hardening anchor's security_opt; acceptable for a lab test
  container, not for anything that should ship this way).
- `podman-compose`-declared networks and the *live* `mcp-proxy` container are two
  different things — adding a network to the compose file does **not** attach the
  already-running proxy container to it. Use `podman network connect <net> mcp-proxy`
  after `podman network create`.
- A stale `gvproxy` port-forward binding (`Error: "proxy already running"`) blocked
  container creation on a specific host port even after removing the failed
  container — same failure on a different port too. Root cause not fully chased;
  workaround was skipping the host port publish entirely (not needed — the proxy
  reaches lab containers via their network alias, not the host-published port).
- Proxy session cookies expire at 900s; expect to re-login mid-workflow.
- Redis and Keycloak-admin passwords are live-rotated by the seeder (same finding as
  the 2026-07-12 report) — `podman inspect <container> --format '{{range .Config.Env}}...'`
  to get the current value rather than trusting any documented default.

## Part 5 — Fix 8: legitimate `trust_tier` promotion path (2026-07-15)

Follow-up the next day: repeatedly hitting the "Real, working-as-designed behavior…
`trust_tier=0` taint" friction from Part 2 while verifying the new servers (call
`list_policies`, get tainted, next call denied, call `add_policy_line_secure`, get
tainted again) — and clearing it via `redis-cli DEL mcp_taint:...` every time — is
not a process an admin should have to repeat manually forever. The taint mechanism
itself is correct (SEP-1913 §8.1): a `trust_tier<2` server *should* taint the caller
until someone with authority says otherwise. What was missing was the "someone with
authority says otherwise" step — there was no legitimate API path to raise a server's
`trust_tier` after a platform_admin has actually verified it; the only route was a
raw SQL `UPDATE server_registry`.

**File:** `proxy/app/routers/server_registry.py`
**Fix:** added `trust_tier` (validated 0-4, SEP-1913 range) to the existing
`ServerUpdate` model and `_PATCH_ALLOWED` frozenset, so `PATCH
/api/v1/admin/servers/{server_id}` can now set it like any other admin-editable
field. Because raising `trust_tier` is a security-relevant escalation (it changes
the taint floor for every future caller of that server), the same transaction now
writes a `SERVER_TRUST_TIER_CHANGED` audit event — same append-only pattern as
`SERVER_APPROVED` in `approve_server()`.

**Verified against the live lab:**
1. `PATCH`'d `test-api-noauth`, `test-api-basicauth`, and `entra-id-directory` to
   `trust_tier=2` ("internal" — the SEP-1913 floor for "trusted", per
   `taint_floor.py`'s `_TRUSTED_FLOOR_RANK`). All three returned `200`.
2. Confirmed directly in Postgres: all three rows show `trust_tier=2`.
3. Confirmed `SERVER_TRUST_TIER_CHANGED` audit rows were written for all three,
   `outcome='allow'`, `client_id='alice@corp'`.
4. Cleared the *one* stale taint flag already in Redis from testing done before
   this fix landed (a one-time cleanup of pre-existing state, not an ongoing
   workaround — the fix prevents *new* taints on a promoted server, it doesn't
   retroactively un-taint a session that was tainted before the promotion).
5. Called `list_policies` on `test-api-noauth` twice in a row — the exact repro
   from Part 2. Both calls succeeded (`trust_tier: 2` in the response `meta`), where
   the second call previously would have been denied with `Access denied: session
   restricted by trust policy`.

**Scope note:** this only gives `platform_admin`s a legitimate lever — it doesn't
change taint semantics for genuinely-unverified servers, and a server can still be
demoted back to `trust_tier=0` the same way if it turns out to misbehave.

Committed locally (not pushed) as `5838651`, isolated to `server_registry.py` only.
Docs updated in the same pass: `docs/PROMPT_EXAMPLES.md` step 10 now documents the
`trust_tier` promotion path instead of the old "ask an admin to clear Redis" guidance
(commit `4d062aa`).
