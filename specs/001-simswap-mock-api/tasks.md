---

description: "Task list for CAMARA SIM Swap Mock API Server"
---

# Tasks: CAMARA SIM Swap Mock API Server

**Input**: Design documents from `/specs/001-simswap-mock-api/`
**Prerequisites**: plan.md (required), spec.md (user stories), research.md, data-model.md, contracts/openapi.yaml

**Tests**: Automated test files are OUT OF SCOPE (Constitution Principle IX) and were not requested.
No test tasks are generated. Acceptance is verified manually per `quickstart.md`.

**Organization**: Tasks are grouped by user story to enable independent implementation and manual
verification of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- All paths are repository-root relative per plan.md (no `src/` prefix)

## Path Conventions

Single FastAPI web-service rooted at the repository root: `main.py`, `config.py`, `errors.py`,
`routers/`, `models/`, `services/` (per plan.md Structure Decision). No `tests/` directory
(Principle IX).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project skeleton, dependencies, and deployment/configuration artifacts.

- [X] T001 Create package structure at repository root: `routers/__init__.py`, `models/__init__.py`, `services/__init__.py` (empty package markers) per plan.md
- [X] T002 Create `requirements.txt` at repo root listing `fastapi`, `uvicorn`, `python-dotenv`, and `python-multipart` (the last is required by FastAPI `Form(...)` for the OAuth2 form-encoded `/token` endpoint)
- [X] T003 [P] Create `Procfile` at repo root: `web: uvicorn main:app --host 0.0.0.0 --port $PORT`
- [X] T004 [P] Create `.env.example` at repo root documenting `CLIENT_ID`, `CLIENT_SECRET`, `TOKEN_TTL_SECONDS` (default 3600)
- [X] T005 [P] Ensure `.env` is gitignored in `.gitignore` (add entry if missing)
- [X] T006 Implement `config.py` at repo root: call `load_dotenv()` and expose `CLIENT_ID`, `CLIENT_SECRET`, `TOKEN_TTL_SECONDS` (int, default 3600) read from environment, with module + function docstrings

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared error handling, app bootstrap, seeded data, and token registry that ALL user
stories depend on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T007 Implement `errors.py` at repo root: Pydantic `ErrorResponse` model `{ status, code, message }`, a `CamaraError` exception class, and `register_exception_handlers(app)` that maps `CamaraError`, `HTTPException`, and `RequestValidationError` (422) to CAMARA bodies with codes `INVALID_ARGUMENT`/`UNAUTHENTICATED`/`NOT_FOUND`/`INTERNAL` and never leaks stack traces (FR-018, FR-021)
- [X] T008 [P] Implement `services/seed_data.py`: frozen subscriber map (`+12345550100→2`, `+12345550101→50`, `+12345550102→None`), an E.164 validation helper, and a deterministic `derive_auth_code(phone_number)` (stable hash digest); full docstrings (FR-003, FR-013–FR-016, FR-022)
- [X] T009 [P] Implement `services/tokens.py`: in-process registry with `issue_token()` (opaque `secrets.token_urlsafe`, `expires_at = now + TOKEN_TTL_SECONDS`) and `validate_token(token)` returning validity with expiry enforcement; docstrings note the determinism exception (FR-007, FR-008, FR-011)
- [X] T010 Implement `main.py` at repo root: `load_dotenv()`, create `FastAPI` app, call `register_exception_handlers(app)`, and include the `auth` and `simswap` routers (imports may be wired as routers land); module docstring. `uvicorn` target is `main:app`

**Checkpoint**: Foundation ready — error handling, config, seeded data, and token registry exist.

---

## Phase 3: User Story 1 - Verify a SIM swap against seeded data (Priority: P1) 🎯 MVP

**Goal**: Authenticated `POST /sim-swap/v2/check` returns the deterministic `swapped` decision from
seeded data, with Bearer validation and `404` for unknown numbers.

**Independent Test**: With a valid unexpired token, call `/check` for each seeded number across
`maxAge` boundaries and confirm `swapped` matches FR-013–FR-015; unknown number → `404`; missing/
expired/forged token → `401` (per `quickstart.md` §5–6).

### Implementation for User Story 1

- [X] T011 [P] [US1] Create `models/simswap.py`: Pydantic `CheckRequest` (`phoneNumber` E.164 required, `maxAge` optional int `>= 0`, reject fractional/non-numeric) and `CheckResponse` (`swapped: bool`); docstrings (FR-009, FR-017)
- [X] T012 [US1] Implement a Bearer auth dependency in `routers/simswap.py` that extracts `Authorization: Bearer <token>`, rejecting missing/malformed headers and invalid/expired tokens via `validate_token` with `401 UNAUTHENTICATED` (FR-010, FR-011)
- [X] T013 [US1] Implement `POST /sim-swap/v2/check` in `routers/simswap.py`: depend on the Bearer dependency, look up `phoneNumber` in seeded data (`404 NOT_FOUND` if absent), apply the decision rule (`maxAge >= hours_ago`; never-swapped → false; omitted `maxAge` → unbounded → true), return `CheckResponse`; docstrings (FR-012–FR-016)
- [X] T014 [US1] Wire the `simswap` router into `main.py` (include_router) and confirm the app boots

**Checkpoint**: `/check` is fully functional and manually verifiable against all seeded rules.

---

## Phase 4: User Story 2 - Obtain a Bearer access token with real expiry (Priority: P2)

**Goal**: `POST /token` exchanges an authorization code + client credentials (form-encoded) for an
opaque Bearer token with a real, enforceable 3600-second expiry.

**Independent Test**: Call `/token` with a valid code and valid env credentials → receive
`token_type: Bearer`, `expires_in: 3600`; invalid credentials → `401`; token rejected at `/check`
after its lifetime elapses (per `quickstart.md` §4B, §6).

### Implementation for User Story 2

- [X] T015 [P] [US2] Create `models/auth.py` with `TokenResponse` (`access_token`, `token_type="Bearer"`, `expires_in=3600`); docstrings (FR-007)
- [X] T016 [US2] Implement `POST /token` in `routers/auth.py`: accept `application/x-www-form-urlencoded` `Form` fields `grant_type` (must be `authorization_code`), `code`, `client_id`, `client_secret`; validate `grant_type`/`code` (`400 INVALID_ARGUMENT`) and credentials against `config` (`401 UNAUTHENTICATED`); on success call `issue_token` and return `TokenResponse`; docstrings (FR-004–FR-008)
- [X] T017 [US2] Wire the `auth` router into `main.py` (include_router) if not already included; confirm `/token` boots

**Checkpoint**: `/token` issues real-expiry tokens; combined with US1, the token→check flow works.

---

## Phase 5: User Story 3 - Obtain an authorization code for a phone number (Priority: P3)

**Goal**: `POST /authorize` returns a deterministic authorization code for a phone number.

**Independent Test**: Call `/authorize` with a valid number → deterministic `authCode` (identical on
repeat); malformed/missing number → `422`/`400` (per `quickstart.md` §4A).

### Implementation for User Story 3

- [X] T018 [US3] Add `AuthorizeRequest` (`phoneNumber` E.164 required) and `AuthorizeResponse` (`authCode`) to `models/auth.py`; docstrings (FR-001, FR-002)
- [X] T019 [US3] Implement `POST /authorize` in `routers/auth.py`: validate `phoneNumber` (reject malformed → `422`/`400 INVALID_ARGUMENT`), return `derive_auth_code(...)` as `AuthorizeResponse`; docstrings (FR-001–FR-003)
- [X] T020 [US3] Confirm the `auth` router (now hosting `/authorize` and `/token`) is included in `main.py` and the full app boots

**Checkpoint**: All three endpoints are independently functional; full `/authorize → /token → /check` flow works.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation and final validation.

- [X] T021 [P] Create `README.md` at repo root: project overview, local run (`pip install -r requirements.txt`, `uvicorn main:app`), env-var setup from `.env.example`, endpoint summary, and Railway deployment instructions (Procfile, set `CLIENT_ID`/`CLIENT_SECRET`/`TOKEN_TTL_SECONDS` vars) per plan.md + quickstart.md (Principle VI)
- [X] T022 [P] Review all modules for docstrings, descriptive naming, and no dead code (Principle IV)
- [X] T023 Run `quickstart.md` end-to-end manually: verify the seeded-rule table (§5), error/auth behaviors (§6), and real token expiry; confirm no external network calls (SC-007)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **User Stories (Phase 3–5)**: All depend on Foundational completion.
- **Polish (Phase 6)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (P1, check)**: Depends only on Foundational. Independently verifiable using a token issued
  directly via the `tokens` service (or, end-to-end, after US2).
- **US2 (P2, token)**: Depends only on Foundational. Independently verifiable on its own response.
- **US3 (P3, authorize)**: Depends only on Foundational. Independently verifiable on its own response.
- **Shared-file note**: US2 (T016) creates `routers/auth.py`; US3 (T019) adds `/authorize` to it.
  Likewise both extend `models/auth.py` (T015 then T018). Run T016 before T019 and T015 before T018
  to avoid edit conflicts — they are NOT parallel with each other.

### Build-order note (user-requested sequence)

The requested implementation order is structure → models → authorize → token → check. The phases
above are organized by spec **priority** (P1 check first as MVP). To follow the literal requested
order instead, implement US3 → US2 → US1 after Foundational; all three remain independently
verifiable, so either order is valid.

### Within Each User Story

- Models before endpoints; endpoint before router wiring.
- Story complete before moving to the next priority (unless parallelized by file).

### Parallel Opportunities

- Setup: T003, T004, T005 can run in parallel (different files).
- Foundational: T008 and T009 can run in parallel (different files); T007 and T010 touch shared
  bootstrap and are sequential with the wiring.
- US1 model (T011) is [P] relative to US2 model (T015) — different files.
- Polish: T021 and T022 can run in parallel.

---

## Parallel Example: Foundational Phase

```bash
# After T007 (errors) lands, build seeded data and token registry together:
Task: "Implement services/seed_data.py (seeded subscribers + deterministic auth code)"
Task: "Implement services/tokens.py (token registry with real expiry)"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1, `/check`) — issue a token via the `tokens` service to verify.
3. **STOP and VALIDATE**: confirm all seeded-rule and auth behaviors.
4. Demo the core SIM Swap decision.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 (`/check`) → validate → demo (MVP).
3. US2 (`/token`) → validate → now the authenticated flow is end-to-end.
4. US3 (`/authorize`) → validate → full `/authorize → /token → /check` flow.
5. Polish: README + manual quickstart run.

---

## Notes

- [P] = different files, no incomplete dependencies.
- `routers/auth.py` and `models/auth.py` are shared by US2 and US3 — sequence those edits (token
  before authorize) to avoid conflicts.
- No automated tests (Constitution Principle IX); verify manually via `quickstart.md`.
- No external network calls anywhere (Principle VII).
- Commit after each task or logical group.

