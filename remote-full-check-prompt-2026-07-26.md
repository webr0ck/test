# Remote Full Functional Check — Onboarding + Profile Mutation + Trust-Envelope Protection

Paste this whole file as the task prompt for the **executing agent**. This
prompt is a brief only — it was assembled by reading the platform's current
source and existing tests for verification (exact file paths, tool names,
config flags, and log strings below are all confirmed against the deployed
commit), but no live commands were run to produce it. That host must already
have: MCP client access to the target proxy, a web/HTTP client (curl), and
SSH/podman access to the target machine.

This supersedes `remote-full-check-prompt-2026-07-07.md` for onboarding +
boundary checks (still valid, keep doing those) and ADDS two things run 3
(`mcp-remote-full-check-2026-07-07_3.md`) never exercised:

1. **Profile mutation** (`enable_mcp_server` / `disable_mcp_server`) — prior
   runs only ever called the read-only `get_my_profile` / `list_available_mcps`.
2. **Trust-envelope tamper-detection, with log evidence that the attack was
   stopped** — prior runs never touched this at all.

---

## Context

- **Target machine**: this host (`webr0ck@<TARGET_TAILSCALE_IP>`), reachable
  over Tailscale. Same host runs `mcp-proxy`, `mcp-gateway`, `mcp-labeler-renewal`
  via `podman-compose` (repo root: `~/Code/mcp-security-platform`).
- **Live ingress**: `https://<TARGET_TAILSCALE_IP>:8443` (health, MCP, PKCE —
  same as prior runs). Do not use static bearer tokens for user auth — PKCE only.
- **Before starting**: confirm the lab stack is actually up —
  `podman ps --format "{{.Names}} {{.Status}}" | grep -E "mcp-proxy|mcp-gateway"`.
  If it's down, `cd ~/Code/mcp-security-platform && make -f Makefile.lab lab-up`
  (safe, idempotent — brings the stack up and seeds it) before anything else.
  If you find a `podman-compose ... down -v` in progress from someone else,
  STOP and ask before touching the stack — that wipes the DB volume.

## Part A — Onboarding + boundary checks (repeat of 2026-07-07's prompt)

Re-run `remote-full-check-prompt-2026-07-07.md` steps 1–7 unchanged (SSH
sanity, reachability, PKCE auth, onboard the two test-api-server listeners,
poll to resolution, post-approval invocation, negative/boundary checks). Note
in your output which 2026-07-07/07-08 findings are now fixed vs. still
reproducible — several onboarding-lifecycle bugs (owner self-entitlement 403,
false invocation-probe assurance, discovery listing tools that then deny) were
fixed in the platform on 2026-07-26; this run is partly there to confirm that
live.

## Part B — Profile mutation (NEW)

The self-service tool schema (confirmed still current in
`proxy/app/routers/mcp_server.py`) exposes, among others:

- `enable_mcp_server(server_name)` — implemented at
  `proxy/app/routers/mcp_server.py:254` (tool catalogue entry) and dispatched
  via `_handle_enable_mcp_server` (`proxy/app/routers/mcp_server.py:1506`).
- `disable_mcp_server(server_name)` — same file, mirror handler.
- `get_my_profile()` — already exercised by prior runs; use it before/after
  each mutation below to prove the change actually landed, not just that the
  call returned 200.

Steps:

1. As alice, call `list_available_mcps` and pick a tool currently
   `enabled_for_your_profile: true` that is NOT one you need for Part A/C
   (e.g. `search-kb` or `netbox-query` from the 2026-07-08 run's list).
2. Call `disable_mcp_server(server_name=<that server's name>)`. Record the
   raw response.
3. Call `get_my_profile()` again — confirm the server now shows disabled (or
   is absent from the enabled set, per whatever shape `get_my_profile`
   actually returns — record it, don't assume the shape from memory).
4. Call `list_registered_tools` or attempt `invoke_tool` against a tool on
   that now-disabled server — confirm it's denied (not silently still
   callable — this is exactly the class of bug F-CX-001 in the 2026-07-26
   fix round covered: listed-but-denied, or in this direction,
   disabled-but-still-callable).
5. Call `enable_mcp_server(server_name=<same server>)` to restore it, then
   `get_my_profile()` once more to confirm restoration. **Always restore
   what you disabled** — this is a shared lab identity (alice), leaving a
   server disabled breaks the next person's run.
6. Negative case: attempt `disable_mcp_server` targeting a `server_name` that
   doesn't exist — expect a clean error, not a 500/hang.
7. Self-service self-lockout guard (fixed 2026-07-26, `mcp-servers/self-service/server.py`):
   as a **non-admin** identity, attempt to disable the `self-service` MCP
   itself (i.e. `disable_mcp_server(server_name="self-service")`, or the
   underlying `disable_mcp`/`disable_function` tools with `mcp_name="self-service"`
   and `function_name` in `get_profile`/`enable_mcp`/`enable_function`) —
   expect a clean `self_lockout_blocked` error, not success. This is a new
   regression guard; if it succeeds, that's a real finding, not expected
   behavior.

## Part C — Trust-envelope tamper-detection, with log proof (NEW)

Read this section fully before running anything — there are two evidence
tiers, cheapest first. Do the cheap one always; only do the live-tamper one
if you have podman/SSH privileges on the target and are comfortable following
the exact restore sequence below (it briefly breaks proxy's signing key).

**What this mechanism actually is** (verified against
`proxy/app/routers/mcp_server.py:920-959` inline comments): the gateway signs
each tool result with a short-lived ES256 leaf cert (`app.services.trust_labeler`)
and, when `TRUST_OBSERVER_ENABLED=true`, immediately re-verifies its own
signature via `app.services.trust_verifier.TrustVerifier` before the response
leaves the process — this proves "the gateway emitted a self-consistent,
verifiable result," NOT "nothing tampered with it in transit after that."
End-to-end wire-tamper detection is a *separate* concern for an independent
downstream consumer (which is what `mcp-envelope-harness` on GitHub models —
note that repo is a **reference/research fixture, not a runnable CLI**: its
own README says it depends on an unpushed SDK branch, so don't spend time
trying to invoke it directly; its documented attack scenarios — tamper,
replay, rogue-cert, metadata-stripping — are exactly what tier 2 below
already covers against the real deployed platform).

Confirmed lab config (`.env.lab`): `TRUST_OBSERVER_ENABLED=true` (the
self-verify-and-log observer is already active in this lab),
`TRUST_ENVELOPE_ENFORCE` not overridden there → defaults to `false`
(`proxy/app/core/config.py:175`) — i.e. advisory/log-only by default; a
rejected verdict is logged but the result is NOT blocked unless you flip
`TRUST_ENVELOPE_ENFORCE=true`.

### Tier 1 — synthetic, zero-risk, always do this

`scripts/demo_trust_envelope.py` (repo root) runs entirely in-process against
a **freshly generated, throwaway PKI** (it builds its own sub-CA + leaf cert
per run — never touches the live labeler key). It demonstrates and prints
pass/fail for three scenarios: D4 tampered content under a valid label →
REJECT, D5 envelope signed by a rogue/non-chain cert → REJECT, D6 valid
envelope → ACCEPT.

```bash
cd ~/Code/mcp-security-platform
python3 scripts/demo_trust_envelope.py
```

Exit code 0 = all three passed. Capture the full stdout — that IS the log
evidence for this tier: it shows the tamper and rogue-cert attacks being
detected and rejected by the same verifier code (`app/services/trust_verifier.py`)
the live platform runs. Note in your report that this proves the crypto logic
in isolation, not the live deployed instance's wiring — that's tier 2.

### Tier 2 — live, real deny on the deployed platform (needs podman/SSH)

This mirrors `lab/tests/acceptance/test_at2_trust_envelope_enforce.py`
exactly — read that file first, it has the full safety rationale and a
"finally" block that restores everything even on failure. Do not improvise a
different sequence; use this one.

1. Pick `DIRECT_DISPATCH_TOOL = "gitea-repos"` (single-tool-per-server
   registry entry, `injection_mode=service`) — same tool the existing test
   uses, confirmed still in the registry via `list_registered_tools`.
2. **Baseline (advisory-only, current default)**: call `invoke_tool` against
   `gitea-repos` as alice. Immediately after, check proxy logs for the
   accept verdict:
   ```bash
   podman logs --since 30s mcp-proxy 2>&1 | grep "TrustObserver"
   ```
   Expect a line like `TrustObserver accepted tool=gitea-repos server=...
   result_id=... rank=N` (source: `proxy/app/services/trust_observer.py:41-44`).
   This is the "working" baseline — a legitimate result is logged as accepted.
3. **Corrupt the signing key** (same steps as the acceptance test — do this
   ON the target host):
   - Locate the shared labeler-data volume's `leaf.key` (same path the
     acceptance test's `podman_exec(LABELER_RENEWAL_CONTAINER, ...)` uses —
     read `test_at2_trust_envelope_enforce.py` for the exact path before
     touching it, it's deliberately not hand-typed here to avoid drift).
   - Swap it for an unrelated ES256 keypair (breaks the "leaf cert's declared
     public key matches what actually signs" invariant — this is what makes
     the *proxy's own* self-verification fail, which is the only reachable
     way to trigger a rejection from outside the process — see the module
     docstring in that test file for why there's no other network seam to
     tamper an envelope in flight for this specific test).
4. **Flip enforce on**: set `TRUST_ENVELOPE_ENFORCE=true` in `.env` (repo
   root `.env`, NOT `.env.lab` — matches the acceptance test), then
   force-recreate proxy and wait for both proxy's own `/health` and the
   gateway's `/health` through `https://<TARGET_TAILSCALE_IP>:8443/health`
   (there's a real propagation delay between the two — see
   `_recreate_proxy_and_wait`'s docstring in the test file for the exact
   gotcha and timeout to use, ~90s).
5. **Trigger and prove the deny**: call `invoke_tool` against `gitea-repos`
   again. Expect the JSON-RPC error body itself:
   ```json
   {"error": {"code": -32603, "message": "Tool result rejected: trust envelope verification failed", "data": {"reason": "<verdict reason, e.g. sig_value_decode_error or chain_validation_failed>"}}}
   ```
   (source: `proxy/app/routers/mcp_server.py:955-959`). Then confirm the log
   evidence:
   ```bash
   podman logs --since 30s mcp-proxy 2>&1 | grep "TrustObserver rejected"
   ```
   Expect `TrustObserver rejected tool=gitea-repos server=... result_id=...
   reason=...` (WARNING level, `trust_observer.py:46-49`). **This pairing —
   the -32603 JSON-RPC deny AND the WARNING log line with a matching
   result_id — is the actual "attack was stopped, and the logs show it"
   evidence the report needs.**
6. **Restore, in this order, even if step 5 didn't behave as expected**:
   swap `leaf.key` back to the original, set `TRUST_ENVELOPE_ENFORCE` back to
   its prior value (remove the line / set false — match what `.env` had
   before step 4), force-recreate proxy one more time, confirm baseline
   accept behavior returns (repeat step 2). Do not skip this — it's a shared
   lab identity/host.

## Output

Write results to a new file
`~/Code/test-api-server/mcp-remote-full-check-2026-07-26.md` (mirror the
structure of `mcp-remote-full-check-2026-07-07_3.md`: run context header,
Status summary split into Working / Blocked / Broken, then a full
request/response log in order, including the tier-1 stdout capture and the
tier-2 request/response/log triplet verbatim). Be explicit about:

- Which 2026-07-07/07-08 findings are now fixed vs. still reproducible.
- Whether Part B's profile mutation actually changed enforcement (not just
  that the API call returned 200).
- Whether Part C tier 2 was attempted at all (it needs podman/SSH
  privileges) — if skipped, say so explicitly rather than presenting tier 1
  alone as proof of live enforcement, since tier 1 only proves the crypto
  logic in isolation, not the deployed platform's wiring.
