# test-api-server

Dependency-free local API server for testing security-policy MCP integrations.

## Run

```sh
python3 server.py
```

The server starts two listeners by default:

- `http://127.0.0.1:9191` read-only, no authentication, intended for all-company policy access.
- `http://127.0.0.1:9292` read/write, Bearer token auth, intended for the security department.

Custom host, ports, and credentials:

```sh
python3 server.py --host 127.0.0.1 --read-port 9191 --rw-port 9292 --bearer-token security-token
```

## Endpoints

- `GET /health` returns `{"status": "ok"}`.
- `GET /policies` lists all policy documents.
- `GET /policies?type=network` searches by policy type.
- `GET /policies?department=Security` searches by department.
- `GET /policies?q=firewall` searches titles, types, departments, and policy lines.
- `GET /policies/{policy_id}` returns one policy document.
- `POST /policies/{policy_id}/lines` adds a line to a policy document. RW listener only.
- `PATCH /policies/{policy_id}/lines/{line_number}` updates one line. RW listener only.

## Example Calls

Read from the all-company port:

```sh
curl 'http://127.0.0.1:9191/policies?type=network&q=firewall'
```

Add a policy line from the security-department port:

```sh
curl -H 'authorization: Bearer security-token' \
  -H 'content-type: application/json' \
  -d '{"text":"Security must review emergency firewall exceptions within one business day."}' \
  http://127.0.0.1:9292/policies/network-segmentation/lines
```

Update line 1 from the security-department port:

```sh
curl -H 'authorization: Bearer security-token' \
  -X PATCH \
  -H 'content-type: application/json' \
  -d '{"text":"All internet-facing applications must pass security review before production release."}' \
  http://127.0.0.1:9292/policies/app-sec-review/lines/1
```

## Test

```sh
python3 -m unittest
```

## MCP Design Notes

See `architecture.md` for the server contract and suggested MCP tool mapping.

Additional streamable-HTTP services:

- `test-api-policy-server/` provides read-only policy discovery.
- `test-api-policy-editor/` provides separately authenticated policy-line writes.
