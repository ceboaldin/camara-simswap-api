# Quickstart: CAMARA SIM Swap Mock API Server

**Feature**: `001-simswap-mock-api` | **Date**: 2026-06-19

This guide shows how to run the mock locally, exercise the full flow against the seeded data, and
deploy to Railway. It doubles as the manual verification script (automated tests are out of scope
per Constitution Principle IX).

## Prerequisites

- Python 3.11+
- `pip`
- A shell with `curl` (or any HTTP client)

## 1. Configure environment

Copy the example env file and set client credentials:

```bash
cp .env.example .env
# edit .env:
# CLIENT_ID=demo-client
# CLIENT_SECRET=demo-secret
# TOKEN_TTL_SECONDS=3600
```

`.env` is gitignored; only `.env.example` is committed (Principle V).

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` contains only `fastapi`, `uvicorn`, and `python-dotenv`.

## 3. Run the server

```bash
uvicorn main:app --reload --port 8000
```

Interactive docs: http://localhost:8000/docs

## 4. Walk the full flow

### Step A — Authorize (get a deterministic auth code)

```bash
curl -s -X POST http://localhost:8000/authorize \
  -H 'Content-Type: application/json' \
  -d '{"phoneNumber": "+12345550100"}'
# -> {"authCode": "<deterministic-code>"}
```

Re-running with the same number returns the **identical** `authCode` (determinism).

### Step B — Token (exchange for a Bearer token, form-encoded)

```bash
curl -s -X POST http://localhost:8000/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=authorization_code' \
  -d 'code=<deterministic-code>' \
  -d 'client_id=demo-client' \
  -d 'client_secret=demo-secret'
# -> {"access_token": "<opaque>", "token_type": "Bearer", "expires_in": 3600}
```

Wrong/missing credentials → `401 UNAUTHENTICATED`.

### Step C — Check (Bearer-protected SIM swap decision)

```bash
TOKEN=<opaque-access-token>

curl -s -X POST http://localhost:8000/sim-swap/v2/check \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"phoneNumber": "+12345550100", "maxAge": 2}'
# -> {"swapped": true}
```

## 5. Verify the seeded rules (manual acceptance)

| phoneNumber | maxAge | Expected |
|-------------|--------|----------|
| `+12345550100` | `2` (or more) | `{"swapped": true}` |
| `+12345550100` | `1` | `{"swapped": false}` |
| `+12345550101` | `50` (or more) | `{"swapped": true}` |
| `+12345550101` | `49` | `{"swapped": false}` |
| `+12345550102` | any | `{"swapped": false}` |
| `+12345550100` | omitted | `{"swapped": true}` (unbounded window) |
| `+19999999999` | any | `404 NOT_FOUND` |

## 6. Verify auth/error behavior

| Scenario | Expected |
|----------|----------|
| No `Authorization` header at `/check` | `401 UNAUTHENTICATED` |
| `Authorization: Bearer not-a-real-token` | `401 UNAUTHENTICATED` |
| Token used after 3600s (set `TOKEN_TTL_SECONDS=2`, wait, retry) | `401 UNAUTHENTICATED` |
| `maxAge: -1` or `maxAge: 1.5` | `422 INVALID_ARGUMENT` |
| Malformed `phoneNumber` | `422 INVALID_ARGUMENT` |
| Invalid `client_secret` at `/token` | `401 UNAUTHENTICATED` |

> Tip: to demonstrate real expiry quickly, set `TOKEN_TTL_SECONDS=2` in `.env`, restart, issue a
> token, wait ~3 seconds, then call `/check` — it must return `401`.

All error bodies use the CAMARA shape: `{ "status": <int>, "code": "<UPPER_SNAKE>", "message": "<text>" }`.

## 7. Deploy to Railway

The repo ships deployment artifacts at the root:

- `Procfile`: `web: uvicorn main:app --host 0.0.0.0 --port $PORT`
- `requirements.txt`: `fastapi`, `uvicorn`, `python-dotenv`

Steps:
1. Push the branch to your Git remote.
2. Create a new Railway project from the repo.
3. Set `CLIENT_ID`, `CLIENT_SECRET`, and (optionally) `TOKEN_TTL_SECONDS` as Railway variables.
4. Railway builds from `requirements.txt` and starts the `web` process; `$PORT` is injected.

## Notes

- The token registry is in-memory and resets on process restart (acceptable for a stateless mock).
- No external network calls occur; the service runs fully offline (Principle VII / SC-007).

