# Phase 0 Research: CAMARA SIM Swap Mock API Server

**Feature**: `001-simswap-mock-api` | **Date**: 2026-06-19

All Technical Context items are resolved by the user's stated stack (Python, FastAPI, uvicorn,
python-dotenv) and the spec's Clarifications session. No `NEEDS CLARIFICATION` markers remain. This
document records the design decisions, their rationale, and the alternatives considered.

## R1. Web framework & ASGI server

- **Decision**: FastAPI application served by uvicorn; uvicorn target is `main:app`.
- **Rationale**: Mandated by Constitution Principle I and the user's plan input. FastAPI provides
  Pydantic-based validation, automatic OpenAPI generation, and first-class CAMARA-style JSON
  handling with minimal code.
- **Alternatives considered**: Flask/Django (rejected — violate Principle I and add weight);
  Hypercorn/Gunicorn (rejected — uvicorn explicitly requested and sufficient for the demo).

## R2. Dependency minimalism

- **Decision**: `requirements.txt` pins exactly `fastapi`, `uvicorn`, `python-dotenv`. Pydantic is
  consumed transitively via FastAPI and not listed as a separate top-level dependency.
- **Rationale**: User explicitly asked to keep dependencies minimal. Fewer dependencies reduce the
  Railway build surface and supply-chain risk.
- **Alternatives considered**: `pydantic-settings` for config (rejected — python-dotenv +
  `os.environ` is enough and keeps the list to three); `uvicorn[standard]` extras (optional — base
  `uvicorn` is sufficient; may pin `uvicorn[standard]` if websockets/uvloop perf ever needed, not
  required here).

## R3. Token model with real, enforceable expiry

- **Decision**: On `/token` success, generate an opaque random token string (e.g.,
  `secrets.token_urlsafe`) and store it in an in-process registry (module-level dict) mapping token
  → expiry timestamp (`time.monotonic()`-derived wall-clock `expires_at = now + TOKEN_TTL_SECONDS`,
  default 3600). `/check` looks up the presented token; if absent → `401 UNAUTHENTICATED`; if
  `now >= expires_at` → `401 UNAUTHENTICATED` (expired). Response returns `token_type: Bearer` and
  `expires_in: 3600`.
- **Rationale**: Satisfies FR-007/FR-008/FR-011 (real expiry, forged/expired rejection) while
  honoring the determinism exception in FR-019 — only the opaque token string is non-deterministic.
  An in-memory registry is the simplest mechanism that enforces genuine expiry without persistence
  or external dependencies (Principle VII).
- **Alternatives considered**: Self-contained signed JWT (rejected — adds a crypto dependency and
  complexity beyond the minimal-deps goal; an in-memory registry is simpler for a single-process
  mock); deterministic token value (rejected — explicitly excepted by clarification Q1, since a
  fixed token cannot model real expiry across issuances). Note: an in-memory registry resets on
  process restart, which is acceptable for a stateless mock and documented in quickstart.

## R4. Deterministic authorization code

- **Decision**: Derive the authorization code deterministically from the phone number via a stable
  hash (e.g., a hex digest of the normalized E.164 number, optionally prefixed). Identical phone
  numbers always yield the identical code (FR-003). `/token` accepts any code that matches a known
  derivation for a seeded-or-valid phone number per the demo flow.
- **Rationale**: Meets determinism (Principle VIII / FR-003) without storing per-request state and
  keeps `/authorize` idempotent.
- **Alternatives considered**: Random/UUID codes (rejected — violate determinism); server-side
  stateful code store with expiry (rejected — unnecessary for the demo; codes need only round-trip
  through `/token`).

## R5. CAMARA error contract & centralized handling

- **Decision**: A single Pydantic `ErrorResponse` model `{ status: int, code: str, message: str }`.
  Register FastAPI exception handlers for a custom `CamaraError`, for `HTTPException`, and for
  `RequestValidationError` (422) so every error path emits the CAMARA body. CAMARA codes used:
  `INVALID_ARGUMENT` (400/422), `UNAUTHENTICATED` (401), `NOT_FOUND` (404), plus a generic
  `INTERNAL` (500) fallback that never leaks stack traces.
- **Rationale**: Implements FR-018/FR-021 and Principle III uniformly across all three endpoints in
  one place, avoiding per-route duplication.
- **Alternatives considered**: Per-route try/except blocks (rejected — duplicative and error-prone);
  FastAPI default validation error shape (rejected — does not match the CAMARA `{status,code,message}`
  schema).

## R6. `/token` request format

- **Decision**: Accept `application/x-www-form-urlencoded` with `grant_type=authorization_code`,
  `code`, `client_id`, `client_secret`, modeled via FastAPI `Form(...)` parameters.
- **Rationale**: Locked by clarification Q2 and matches the OAuth2 token-exchange convention; FastAPI
  `Form` handles parsing and required-field validation natively.
- **Alternatives considered**: JSON body (rejected — clarification chose form-encoded to mirror
  OAuth2); HTTP Basic auth for client credentials (rejected — credentials carried in the form body
  per the clarified contract, though Basic could be a future enhancement).

## R7. Seeded subscriber data & decision rule

- **Decision**: A frozen in-module mapping of the three seeded numbers to their "hours ago" recency
  (`+12345550100 → 2`, `+12345550101 → 50`, `+12345550102 → None`/never). Decision rule:
  unknown number → `404 NOT_FOUND`; never-swapped → `swapped: false`; otherwise
  `swapped = maxAge >= hours_ago`. When `maxAge` is omitted, treat the window as unbounded →
  `swapped: true` for any number with a recorded swap (per spec Assumptions).
- **Rationale**: Directly encodes FR-012–FR-016 and FR-022 with fixed reference data independent of
  request time, preserving determinism.
- **Alternatives considered**: Computing recency from real timestamps (rejected — would make results
  time-variant, violating FR-022/Principle VIII); external/seed file on disk (acceptable but
  unnecessary; an in-module constant is simplest and equally deterministic).

## R8. Configuration & secrets

- **Decision**: `config.py` calls `load_dotenv()` and reads `CLIENT_ID`, `CLIENT_SECRET`, and
  `TOKEN_TTL_SECONDS` (default 3600) from the environment. An `.env.example` documents each variable.
  `/token` validates submitted `client_id`/`client_secret` against these values.
- **Rationale**: Implements Principle V and the spec's client-credentials assumption; nothing
  sensitive is hardcoded or seeded.
- **Alternatives considered**: Hardcoded demo credentials (rejected — violates Principle V);
  committing a real `.env` (rejected — only `.env.example` is committed; `.env` is gitignored).

## R9. Railway deployment artifacts

- **Decision**: Root `Procfile` with `web: uvicorn main:app --host 0.0.0.0 --port $PORT` and a
  `requirements.txt` listing the three dependencies. `$PORT` is provided by Railway.
- **Rationale**: Implements Principle VI; binding `0.0.0.0:$PORT` is required for Railway routing.
- **Alternatives considered**: `railway.toml`/Nixpacks custom config (rejected — Procfile +
  requirements.txt is the simplest supported path and satisfies the constitution).

## Resolved unknowns summary

| Topic | Resolution |
|-------|------------|
| Token expiry mechanism | In-process registry with `expires_at`; opaque token; `expires_in=3600` |
| Auth code generation | Deterministic hash of E.164 phone number |
| Error body schema | CAMARA `{ status, code, message }` via centralized handlers |
| `/token` payload | OAuth2 form-encoded (`grant_type`, `code`, `client_id`, `client_secret`) |
| `/check` payload | JSON `{ phoneNumber, maxAge? }`, `maxAge` integer ≥ 0 |
| Missing `maxAge` | Unbounded window (swap reported if one exists) |
| Secrets | Env vars via python-dotenv; `.env.example` documents them |
| Deployment | Procfile + requirements.txt for Railway |

