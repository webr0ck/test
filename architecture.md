# Policy API Server Architecture

## Purpose

This repository provides a small dependency-free HTTP API for MCP server testing. It exposes mock company security policies through two local ports:

- `9191`: all-company read-only access, no authentication.
- `9292`: security-department read/write access, protected by Bearer token auth.

The data is intentionally simple and in memory. Restarting the server resets policy documents to the generated seed set.

## Runtime

Run:

```sh
python3 server.py
```

Default bind address:

```text
127.0.0.1
```

Default bearer token for port `9292`:

```text
security-token
```

The token can be changed with:

```sh
python3 server.py --bearer-token secret-token
```

## Policy Data Model

Each policy document has this JSON shape:

```json
{
  "id": "network-segmentation",
  "title": "Network Segmentation",
  "type": "network",
  "department": "IT Operations",
  "lines": [
    "Production, corporate, and guest networks must be segmented with explicit firewall rules."
  ]
}
```

Seeded policy areas:

- Application security review
- Secure code review
- Network segmentation
- Remote access
- Windows endpoint hardening
- Linux server hardening
- Compliance evidence
- Data retention
- Incident response
- Security monitoring

## HTTP Contract

### Health

```text
GET /health
```

Response:

```json
{
  "status": "ok"
}
```

### List And Search Policies

```text
GET /policies
GET /policies?type=network
GET /policies?department=Security
GET /policies?q=firewall
GET /policies?search=firewall
GET /policies?type=network&department=IT%20Operations&q=firewall
```

Search fields:

- `type`: exact case-insensitive match against policy type.
- `department`: exact case-insensitive match against department.
- `q` or `search`: case-insensitive substring search across title, type, department, and policy lines.

Response:

```json
{
  "policies": [
    {
      "id": "network-segmentation",
      "title": "Network Segmentation",
      "type": "network",
      "department": "IT Operations",
      "lines": []
    }
  ]
}
```

### Get One Policy

```text
GET /policies/{policy_id}
```

Response:

```json
{
  "policy": {
    "id": "incident-response",
    "title": "Incident Response",
    "type": "incident-response",
    "department": "Security",
    "lines": []
  }
}
```

### Add A Policy Line

Only available on port `9292` with Bearer token auth.

```text
POST /policies/{policy_id}/lines
content-type: application/json
authorization: Bearer security-token
```

Request:

```json
{
  "text": "Security must review emergency firewall exceptions within one business day."
}
```

Response status:

```text
201 Created
```

Response:

```json
{
  "policy": {
    "id": "network-segmentation",
    "lines": [
      "Security must review emergency firewall exceptions within one business day."
    ]
  }
}
```

### Update A Policy Line

Only available on port `9292` with Bearer token auth. Line numbers are one-based.

```text
PATCH /policies/{policy_id}/lines/{line_number}
content-type: application/json
authorization: Bearer security-token
```

Request:

```json
{
  "text": "All firewall exceptions must be reviewed by Security."
}
```

Response:

```json
{
  "policy": {
    "id": "network-segmentation",
    "lines": [
      "All firewall exceptions must be reviewed by Security."
    ]
  }
}
```

## Access Rules

Port `9191`:

- Allows `GET /`, `GET /health`, `GET /policies`, and `GET /policies/{policy_id}`.
- Rejects write routes with `403 Forbidden`.
- Does not require authentication.

Port `9292`:

- Allows the same read routes.
- Allows `POST` and `PATCH` write routes only when the Bearer token is valid.
- Returns `401 Unauthorized` and a `WWW-Authenticate` header when the Bearer token is missing or invalid.

## Suggested MCP Tool Mapping

An MCP server can expose these tools over the HTTP API:

- `list_policies`: call `GET http://127.0.0.1:9191/policies`.
- `search_policies`: call `GET http://127.0.0.1:9191/policies` with `type`, `department`, and `q`.
- `get_policy`: call `GET http://127.0.0.1:9191/policies/{policy_id}`.
- `add_policy_line`: call `POST http://127.0.0.1:9292/policies/{policy_id}/lines` with `Authorization: Bearer security-token`.
- `update_policy_line`: call `PATCH http://127.0.0.1:9292/policies/{policy_id}/lines/{line_number}` with `Authorization: Bearer security-token`.

Use port `9191` for broad read-only company tools. Use port `9292` only for MCP tools intended for the security department.

## Error Shape

Errors use this JSON shape:

```json
{
  "error": "Route not found",
  "status": 404
}
```

Common status codes:

- `400`: invalid JSON or missing `text`.
- `401`: missing or invalid Bearer token on port `9292`.
- `403`: attempted write on read-only port `9191`.
- `404`: route, policy, or policy line not found.

## Limitations

- The store is in memory and resets on restart.
- There is no user directory or role lookup beyond separate ports and Bearer token auth.
- There is no TLS because this is intended for local MCP testing.
- Policy line updates use one-based indexes for readability.
