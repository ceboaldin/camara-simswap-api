# Implementation Plan: CAMARA SIM Swap Mock API Server

**Branch**: `001-simswap-mock-api` | **Date**: 2026-06-19 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-simswap-mock-api/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Build a self-contained CAMARA SIM Swap mock API in Python/FastAPI that exposes three endpoints —
`POST /authorize`, `POST /token`, and `POST /sim-swap/v2/check` — backed entirely by in-repository
seeded data. The flow models OAuth2 authorization-code exchange: `/authorize` returns a
deterministic authorization code for a phone number, `/token` exchanges that code plus client
credentials (form-encoded) for an opaque Bearer access token with a real, enforceable 3600-second
expiry, and `/check` validates the Bearer token (rejecting missing/malformed/forged/expired tokens
with `401`) before returning a deterministic `swapped` decision derived from seeded subscriber
records. All responses except the opaque token string are deterministic; all error bodies use the
CAMARA `{ status, code, message }` schema. Dependencies are kept minimal: FastAPI, uvicorn, and
python-dotenv only.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, uvicorn (ASGI server), python-dotenv (env loading),
python-multipart (required by FastAPI `Form(...)` for the OAuth2 form-encoded `/token` endpoint).
Pydantic is used for request/response schemas but ships transitively with FastAPI (not added
separately).
**Storage**: N/A — in-memory seeded fixtures and an in-process token registry (a module-level dict);
no database or persistence layer.
**Testing**: N/A by default — automated tests are out of scope (Constitution Principle IX). Manual
verification against seeded data per the spec's Independent Test sections.
**Target Platform**: Linux server (Railway deployment); runs locally on macOS/Linux via uvicorn.
**Project Type**: Single web-service backend project (no frontend).
**Performance Goals**: Demonstration scale — trivial in-memory lookups; no specific throughput target.
Sub-millisecond decision logic; cold start dominated by FastAPI/uvicorn import.
**Constraints**: Fully offline-capable (no external network calls, Principle VII); deterministic
responses (Principle VIII) except the opaque token value; secrets via environment variables only
(Principle V); deployable to Railway with `Procfile` + `requirements.txt` (Principle VI).
**Scale/Scope**: 3 endpoints, 3 seeded subscriber records, single client-credential pair from env.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verify the plan against the camara-simswap-api Constitution (v1.0.0). Each gate below maps to a principle:

- [x] **I. Python-First / FastAPI**: Python 3.11+ with FastAPI only; uvicorn as ASGI server. No other language or web framework.
- [x] **II. CAMARA Compliance**: SIM Swap check at versioned path `/sim-swap/v2/check`; CAMARA `{ status, code, message }` error bodies; `swapped`/`maxAge`/`phoneNumber` field naming per CAMARA conventions.
- [x] **III. Robust Error Handling**: Centralized exception handlers return `400/401/404/422/500` with CAMARA-compliant bodies; no stack-trace leakage.
- [x] **IV. Clean, Documented Code**: Every module, class, and function carries a docstring; descriptive naming; no dead code.
- [x] **V. Secure Configuration**: `CLIENT_ID`/`CLIENT_SECRET` and settings load from environment via python-dotenv; `.env.example` documents required variables; nothing sensitive hardcoded or seeded.
- [x] **VI. Railway Deployability**: Root-level `Procfile` (`web: uvicorn main:app --host 0.0.0.0 --port $PORT`) and `requirements.txt` kept valid.
- [x] **VII. Mock Scope Only**: All data in-repo; zero external/telecom/network calls.
- [x] **VIII. Seeded & Deterministic**: Swap decisions and auth codes derive from seeded fixtures; identical inputs yield identical outputs. Sole documented exception: opaque access-token string (per FR-008).
- [x] **IX. Testing Out of Scope**: No test files or test tasks mandated; not requested here.

**Result**: PASS — no violations; Complexity Tracking left empty.

Document any justified exception in the Complexity Tracking table below.

## Project Structure

### Documentation (this feature)

```text
specs/001-simswap-mock-api/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   └── openapi.yaml      # OpenAPI 3.0 contract for all three endpoints
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
main.py                  # FastAPI app entry point: app creation, router mounting,
                         #   exception handlers, dotenv load. uvicorn targets `main:app`.
config.py                # Settings loaded from environment (CLIENT_ID, CLIENT_SECRET,
                         #   TOKEN_TTL_SECONDS) via python-dotenv.
errors.py                # CAMARA error model + exception classes + handler registration.
routers/
├── __init__.py
├── auth.py              # POST /authorize and POST /token (OAuth-style endpoints at root).
└── simswap.py           # POST /sim-swap/v2/check (Bearer-protected SIM swap decision).
models/
├── __init__.py
├── auth.py              # Pydantic schemas: AuthorizeRequest/Response, TokenResponse.
└── simswap.py           # Pydantic schemas: CheckRequest, CheckResponse, ErrorResponse.
services/
├── __init__.py
├── seed_data.py         # Seeded subscriber records + deterministic auth-code derivation.
└── tokens.py            # In-process token registry: issue, validate, expiry enforcement.
Procfile                 # web: uvicorn main:app --host 0.0.0.0 --port $PORT
requirements.txt         # fastapi, uvicorn, python-dotenv
.env.example             # CLIENT_ID, CLIENT_SECRET, TOKEN_TTL_SECONDS (documented)
README.md                # Run + deploy instructions
```

**Structure Decision**: A single FastAPI web-service project rooted at the repository root, matching
the user's requested layout: a `main.py` entry point, a `routers/` package split into `auth.py`
(`/authorize`, `/token`) and `simswap.py` (`/sim-swap/v2/check`), and a `models/` package holding
Pydantic request/response schemas. Cross-cutting concerns are factored into `config.py` (env-based
settings), `errors.py` (CAMARA error handling), and a thin `services/` package (`seed_data.py` for
deterministic fixtures and `tokens.py` for the in-process token registry with real expiry). No
`tests/` directory is created (Principle IX). `main:app` is the uvicorn target referenced by the
`Procfile`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — Constitution Check passed on all 9 principles. Table intentionally left empty.

