# test-api-server

Dependency-free local API server for quick HTTP tests.

## Run

```sh
python3 server.py
```

The server listens on `http://127.0.0.1:8000` by default.

Custom host or port:

```sh
python3 server.py --host 127.0.0.1 --port 8080
```

## Endpoints

- `GET /` returns available endpoint information.
- `GET /health` returns `{"status": "ok"}`.
- `GET /echo?message=hello` returns the parsed query string.
- `POST /echo` returns the JSON request body.

## Test

```sh
python3 -m unittest
```
