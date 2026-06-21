# camara-simswap-api

Mock implementation of the [CAMARA](https://camaraproject.org/) SIM Swap API built with Python and
FastAPI. It demonstrates specification-driven development using GitHub Spec Kit and exposes
`/authorize`, `/token`, and `/sim-swap/v2/check` endpoints backed by **deterministic, in-repository
seeded data**. It is a **mock for demonstration only** — no real telecom networks or external
services are contacted.

## Features

- **OAuth-style flow**: `POST /authorize` → `POST /token` → `POST /sim-swap/v2/check`.
- **Real token expiry**: Bearer access tokens carry a genuine, enforceable lifetime (default 3600s);
  expired or forged tokens are rejected with `401`.
- **CAMARA-compliant errors**: every error uses the `{ "status", "code", "message" }` body with
  codes such as `INVALID_ARGUMENT`, `UNAUTHENTICATED`, and `NOT_FOUND`.
- **Deterministic**: identical inputs always yield identical outputs (the opaque token string is the
  sole, documented exception).
- **Secure config**: client credentials are loaded from environment variables, never hardcoded.

## Requirements

- Python 3.11+

## Project structure

```text
main.py                  # FastAPI app: mounts routers + CAMARA exception handlers (uvicorn target)
config.py                # Environment-based settings (CLIENT_ID, CLIENT_SECRET, TOKEN_TTL_SECONDS)
errors.py                # CAMARA error model + centralized exception handlers
routers/
├── auth.py              # POST /authorize and POST /token
└── simswap.py           # POST /sim-swap/v2/check (Bearer-protected)
models/
├── auth.py              # AuthorizeRequest/Response, TokenResponse
└── simswap.py           # CheckRequest, CheckResponse
services/
├── seed_data.py         # Seeded subscribers + deterministic auth-code logic
└── tokens.py            # In-process token registry with real expiry
Procfile                 # Railway/Heroku start command
requirements.txt         # Pinned dependencies
.env.example             # Documented environment variables
```

## Local setup

1. **Create a virtual environment and install dependencies**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables**

   ```bash
   cp .env.example .env
   # then edit .env:
   #   CLIENT_ID=demo-client
   #   CLIENT_SECRET=demo-secret
   #   TOKEN_TTL_SECONDS=3600
   ```

   `.env` is gitignored and must never be committed.

3. **Run the server**

   ```bash
   uvicorn main:app --reload
   ```

   - Interactive API docs: <http://127.0.0.1:8000/docs>
   - Health check: <http://127.0.0.1:8000/health>

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `CLIENT_ID` | Yes | — | Client identifier accepted by `POST /token`. |
| `CLIENT_SECRET` | Yes | — | Client secret accepted by `POST /token`. |
| `TOKEN_TTL_SECONDS` | No | `3600` | Access-token lifetime in seconds. |

## API overview

### `POST /authorize`

Request (JSON): `{ "phoneNumber": "+12345550100" }`
Response: `{ "authCode": "<deterministic-code>" }`

### `POST /token`

Request (`application/x-www-form-urlencoded`): `grant_type=authorization_code`, `code`, `client_id`,
`client_secret`.
Response: `{ "access_token": "<opaque>", "token_type": "Bearer", "expires_in": 3600 }`

### `POST /sim-swap/v2/check`

Headers: `Authorization: Bearer <token>`
Request (JSON): `{ "phoneNumber": "+12345550100", "maxAge": 240 }` (`maxAge` is an optional integer
≥ 0; when omitted the window is unbounded).
Response: `{ "swapped": true }`

### Seeded data

| phoneNumber | Last SIM swap | Rule |
|-------------|---------------|------|
| `+12345550100` | 2 hours ago | `swapped: true` when `maxAge >= 2` |
| `+12345550101` | 50 hours ago | `swapped: true` when `maxAge >= 50` |
| `+12345550102` | never | always `swapped: false` |
| any other number | — | `404 NOT_FOUND` |

## Example walkthrough

```bash
# 1. Authorize
curl -s -X POST http://127.0.0.1:8000/authorize \
  -H 'Content-Type: application/json' \
  -d '{"phoneNumber": "+12345550100"}'

# 2. Token (use the authCode from step 1)
curl -s -X POST http://127.0.0.1:8000/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=authorization_code' \
  -d 'code=<authCode>' \
  -d 'client_id=demo-client' \
  -d 'client_secret=demo-secret'

# 3. Check (use the access_token from step 2)
curl -s -X POST http://127.0.0.1:8000/sim-swap/v2/check \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"phoneNumber": "+12345550100", "maxAge": 2}'
# -> {"swapped": true}
```

## Deploy to Railway

This repository is Railway-ready via the `Procfile` and `requirements.txt`.

1. Push the repository to GitHub (or your Git remote).
2. In [Railway](https://railway.app/), create a **New Project → Deploy from GitHub repo** and select
   this repository.
3. Railway auto-detects Python, installs `requirements.txt`, and starts the process defined in the
   `Procfile`:

   ```text
   web: uvicorn main:app --host 0.0.0.0 --port $PORT
   ```

   Railway injects `$PORT` automatically.
4. Under the service's **Variables**, set:
   - `CLIENT_ID`
   - `CLIENT_SECRET`
   - `TOKEN_TTL_SECONDS` (optional; defaults to `3600`)
5. Deploy. Once live, your API docs are available at `https://<your-app>.up.railway.app/docs`.

> **Note**: The access-token registry is in-memory and resets when the process restarts. This is
> intentional for a stateless mock and has no impact on the deterministic seeded responses.

## Notes

- This is a demonstration mock: it makes **no external network calls** and connects to **no real
  telecom systems**.
- Automated tests are intentionally out of scope; verify behavior manually using the walkthrough
  above or the interactive docs at `/docs`.
