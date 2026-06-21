# Phase 1 Data Model: CAMARA SIM Swap Mock API Server

**Feature**: `001-simswap-mock-api` | **Date**: 2026-06-19

This mock has no persistent storage. "Entities" are in-memory structures: frozen seeded fixtures,
transient request/response schemas (Pydantic models), and an in-process token registry. All
business data is deterministic; only the opaque token string is unique per issuance.

## Entity: SeededSubscriber (fixture, read-only)

Represents a phone number known to the mock and its SIM swap history. Stored as a frozen in-module
mapping in `services/seed_data.py`.

| Field | Type | Description | Validation / Rule |
|-------|------|-------------|-------------------|
| `phone_number` | str (E.164) | Subscriber identifier | Map key; must match `^\+[1-9]\d{1,14}$` |
| `last_swap_hours_ago` | int \| None | Recency of last SIM swap in hours; `None` = never swapped | Fixed reference data; not time-derived |

**Seeded set (exact, immutable)**:

| `phone_number` | `last_swap_hours_ago` |
|----------------|------------------------|
| `+12345550100` | `2` |
| `+12345550101` | `50` |
| `+12345550102` | `None` (never) |

**Decision rule** (used by `/sim-swap/v2/check`):
- Number not in the map → `404 NOT_FOUND`.
- `last_swap_hours_ago is None` → `swapped = false` (any `maxAge`).
- `maxAge` provided → `swapped = (maxAge >= last_swap_hours_ago)`.
- `maxAge` omitted → unbounded window → `swapped = true` (a swap exists).

## Entity: AuthorizationCode (derived, stateless)

A deterministic code issued by `/authorize` for a phone number and consumed by `/token`.

| Field | Type | Description | Rule |
|-------|------|-------------|------|
| `auth_code` | str | Deterministic code for the phone number | Stable hash digest of normalized E.164; identical input → identical code (FR-003) |

No server-side storage: the code is re-derivable, so `/token` validates it by re-deriving from the
flow rather than looking it up.

## Entity: AccessToken (transient, in-process registry)

A Bearer token issued by `/token`, held in a module-level dict in `services/tokens.py` keyed by the
opaque token string.

| Field | Type | Description | Rule |
|-------|------|-------------|------|
| `token` | str | Opaque, unique-per-issuance bearer value | `secrets.token_urlsafe(...)`; the sole determinism exception (FR-008/FR-019) |
| `expires_at` | float | Wall-clock expiry timestamp | `issued_at + TOKEN_TTL_SECONDS` (default 3600) |

**Lifecycle / state transitions**:
1. **Issued** — created on `/token` success; registered with `expires_at`.
2. **Valid** — present in registry AND `now < expires_at` → accepted at `/check`.
3. **Expired** — `now >= expires_at` → rejected with `401 UNAUTHENTICATED`.
4. **Unknown/forged** — not in registry → rejected with `401 UNAUTHENTICATED`.

(Registry is volatile; it resets on process restart — acceptable for a stateless mock.)

## Entity: ClientCredentials (config, read-only)

Validated at `/token`. Sourced exclusively from environment variables (Principle V), never seeded
or hardcoded.

| Field | Type | Source | Rule |
|-------|------|--------|------|
| `client_id` | str | env `CLIENT_ID` | Must match submitted `client_id` |
| `client_secret` | str | env `CLIENT_SECRET` | Must match submitted `client_secret`; mismatch/missing → `401` |

## Request/Response Schemas (Pydantic)

### `POST /authorize`
- **AuthorizeRequest** (JSON): `{ "phoneNumber": str }` — E.164; required.
- **AuthorizeResponse** (JSON): `{ "authCode": str }`.

### `POST /token`
- **TokenForm** (`application/x-www-form-urlencoded`): `grant_type` (must be `authorization_code`),
  `code` (str, required), `client_id` (str, required), `client_secret` (str, required).
- **TokenResponse** (JSON): `{ "access_token": str, "token_type": "Bearer", "expires_in": 3600 }`.

### `POST /sim-swap/v2/check`
- **Auth**: `Authorization: Bearer <token>` header (required).
- **CheckRequest** (JSON): `{ "phoneNumber": str, "maxAge": int | null }` — `phoneNumber` E.164
  required; `maxAge` optional integer `>= 0` (fractional/non-numeric rejected → `422`).
- **CheckResponse** (JSON): `{ "swapped": bool }`.

### Error (all endpoints)
- **ErrorResponse** (JSON): `{ "status": int, "code": str, "message": str }`.
  Codes: `INVALID_ARGUMENT` (400/422), `UNAUTHENTICATED` (401), `NOT_FOUND` (404), `INTERNAL` (500).

## Validation Rules Summary

| Rule | Source FR | Failure response |
|------|-----------|------------------|
| `phoneNumber` well-formed E.164 | FR-002, FR-009 | `422`/`400` `INVALID_ARGUMENT` |
| `maxAge` integer `>= 0` (no fractional) | FR-017 | `422` `INVALID_ARGUMENT` |
| `grant_type=authorization_code`, `code` present | FR-004, FR-005 | `400` `INVALID_ARGUMENT` |
| Valid `client_id`/`client_secret` | FR-006 | `401` `UNAUTHENTICATED` |
| Bearer header present & well-formed | FR-010 | `401` `UNAUTHENTICATED` |
| Token known and not expired | FR-011 | `401` `UNAUTHENTICATED` |
| Phone number in seeded set | FR-016 | `404` `NOT_FOUND` |

