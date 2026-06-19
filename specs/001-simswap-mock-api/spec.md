# Feature Specification: CAMARA SIM Swap Mock API Server

**Feature Branch**: `001-simswap-mock-api`  
**Created**: 2026-06-19  
**Status**: Draft  
**Input**: User description: "Build a CAMARA SIM Swap mock API server for demonstration purposes using Python and FastAPI. Mock/demo only — no external systems or real telecom networks. All responses come from predefined seeded data and are deterministic. Three endpoints: POST /authorize (phone number to authorization code), POST /token (authorization code + client credentials to Bearer access token, expires_in=3600 with real enforceable expiry), POST /check (phone number + optional maxAge in hours, Bearer auth with expiry validation, returns whether a SIM swap occurred based on seeded data). Proper error handling with CAMARA-compliant error bodies and appropriate HTTP status codes."

## Clarifications

### Session 2026-06-19

- Q: FR-019 requires fully deterministic responses, but FR-008 requires a real, enforceable 3600s token expiry — these conflict for the access token value. How should the token behave? → A: The access token value is an explicit, documented exception to determinism — it is opaque and unique per issuance and carries a genuine wall-clock 3600-second expiry. All other responses (authorization codes, swap results, error bodies) remain fully deterministic.
- Q: What request format should `POST /token` accept? → A: OAuth2 standard `application/x-www-form-urlencoded` body with `grant_type=authorization_code`, `code`, `client_id`, and `client_secret`.
- Q: What schema should CAMARA-compliant error responses use? → A: CAMARA standard error body `{ "status": <int>, "code": "<UPPER_SNAKE>", "message": "<text>" }`, using CAMARA codes such as `NOT_FOUND`, `UNAUTHENTICATED`, and `INVALID_ARGUMENT`, applied uniformly across all endpoints.
- Q: What URL paths should the endpoints use? → A: CAMARA-style versioned base path for the SIM Swap resource (`/sim-swap/v2/check`), with the OAuth endpoints at the root (`/authorize`, `/token`).
- Q: How should the `POST /check` request body be shaped? → A: JSON body `{ "phoneNumber": "<E.164>", "maxAge": <integer> }`, where `maxAge` is an integer number of hours `>= 0`; fractional or non-numeric values are rejected.

## User Scenarios & Testing *(mandatory)*

<!--
  NOTE: Per the project constitution (Principle IX: Testing Out of Scope), "Testing" and
  "Independent Test" below refer to MANUAL, demonstrable verification against seeded data —
  NOT to automated test files, which are out of scope and not required.
-->

### User Story 1 - Verify a SIM swap against seeded data (Priority: P1)

As an API consumer (for example, a fraud-prevention demo application), I want to ask the mock
service whether a given phone number has had a SIM swap within a stated recency window, so that I
can demonstrate the full CAMARA SIM Swap decision flow end to end without touching any real
network.

**Why this priority**: This is the core value of the entire mock - the SIM swap decision. Without
it, the authorization and token steps have no purpose. It represents the smallest slice that
delivers a complete, demonstrable CAMARA SIM Swap experience (obtain access, then check a number).

**Independent Test**: Manually obtain an authorization code (`/authorize`), exchange it for an
access token (`/token`), then call `/check` with each seeded phone number and a range of `maxAge`
values, confirming the returned `swapped` value matches the deterministic seeded rules below.

**Acceptance Scenarios**:

1. **Given** a valid unexpired Bearer token, **When** `/check` is called with `+12345550100` and
   `maxAge = 2` (or greater), **Then** the response indicates `swapped: true`.
2. **Given** a valid unexpired Bearer token, **When** `/check` is called with `+12345550100` and
   `maxAge = 1`, **Then** the response indicates `swapped: false`.
3. **Given** a valid unexpired Bearer token, **When** `/check` is called with `+12345550101` and
   `maxAge = 50` (or greater), **Then** the response indicates `swapped: true`.
4. **Given** a valid unexpired Bearer token, **When** `/check` is called with `+12345550101` and
   `maxAge = 49`, **Then** the response indicates `swapped: false`.
5. **Given** a valid unexpired Bearer token, **When** `/check` is called with `+12345550102` and
   any `maxAge`, **Then** the response indicates `swapped: false`.
6. **Given** a valid unexpired Bearer token, **When** `/check` is called with a phone number not in
   the seeded dataset, **Then** the service returns `404 Not Found` with a CAMARA-compliant error body.
7. **Given** the same inputs are submitted repeatedly, **When** `/check` is called multiple times,
   **Then** the result is identical every time (deterministic).

---

### User Story 2 - Obtain a Bearer access token with real expiry (Priority: P2)

As an API consumer, I want to exchange an authorization code plus client credentials for a Bearer
access token that genuinely expires after 3600 seconds, so that the mock realistically models
OAuth-style token lifetime and the downstream `/check` endpoint can reject expired tokens.

**Why this priority**: The token step is required to exercise the authenticated `/check` flow, but
it depends on having an authorization code first. The expiry must be real and enforceable so the
demo can show token-lifetime behavior.

**Independent Test**: Manually call `/token` with a valid authorization code and valid client
credentials, confirm the response contains a Bearer access token with `expires_in = 3600`, and
confirm that using the token immediately succeeds at `/check` while an expired token is rejected.

**Acceptance Scenarios**:

1. **Given** a valid authorization code and valid client credentials, **When** `/token` is called,
   **Then** the response returns a Bearer access token with `token_type: Bearer` and
   `expires_in: 3600`.
2. **Given** an invalid or unknown authorization code, **When** `/token` is called, **Then** the
   service rejects the request with an appropriate CAMARA-compliant error.
3. **Given** missing or invalid client credentials, **When** `/token` is called, **Then** the
   service rejects the request with `401 Unauthorized` (or the CAMARA-appropriate code) and a
   compliant error body.
4. **Given** an issued token, **When** the token's 3600-second lifetime has elapsed, **Then**
   subsequent use of that token at `/check` is rejected as expired.

---

### User Story 3 - Obtain an authorization code for a phone number (Priority: P3)

As an API consumer, I want to submit a phone number to `/authorize` and receive an authorization
code, so that I can begin the CAMARA authorization flow before requesting a token.

**Why this priority**: It is the entry point of the flow, but on its own it produces no business
decision. It is the smallest, first step and is the least independently valuable, hence P3.

**Independent Test**: Manually call `/authorize` with a phone number and confirm a deterministic
authorization code is returned, and that invalid input is rejected with a compliant error.

**Acceptance Scenarios**:

1. **Given** a syntactically valid phone number, **When** `/authorize` is called, **Then** the
   service returns an authorization code.
2. **Given** a missing or malformed phone number, **When** `/authorize` is called, **Then** the
   service returns a validation error (`400`/`422`) with a CAMARA-compliant error body.
3. **Given** the same valid phone number is submitted again, **When** `/authorize` is called,
   **Then** the returned authorization code is produced deterministically (identical input yields
   identical output).

---

### Edge Cases

- **Unknown phone number at `/check`**: Any number outside the seeded set returns `404 Not Found`.
- **Boundary `maxAge` values**: `maxAge` exactly equal to the seeded swap age (2 for
  `+12345550100`, 50 for `+12345550101`) MUST evaluate as `swapped: true` (comparison is `>=`).
- **Missing `maxAge`**: When `maxAge` is omitted, the service MUST apply a defined default behavior
  (see Assumptions) and remain deterministic.
- **Missing Bearer token at `/check`**: Returns `401 Unauthorized` with a compliant error body.
- **Malformed Authorization header at `/check`**: A header that is not a well-formed `Bearer <token>`
  returns `401 Unauthorized`.
- **Expired token at `/check`**: A previously valid token whose lifetime has elapsed returns
  `401 Unauthorized`.
- **Unknown/forged token at `/check`**: A token the service never issued returns `401 Unauthorized`.
- **Invalid authorization code at `/token`**: Rejected with a compliant error.
- **Invalid client credentials at `/token`**: Rejected with `401 Unauthorized`.
- **Malformed/invalid phone number format**: Rejected with `400`/`422` at the relevant endpoint.
- **Negative or non-numeric `maxAge`**: Rejected with `400`/`422` validation error.
- **No external dependency available**: The service MUST function fully offline; no path may depend
  on any external system.

## Requirements *(mandatory)*

### Functional Requirements

**Authorization (`POST /authorize`)**

- **FR-001**: The system MUST expose `POST /authorize` that accepts a phone number and returns an
  authorization code.
- **FR-002**: The system MUST validate the phone number input and reject missing or malformed
  values with a `400`/`422` CAMARA-compliant error response.
- **FR-003**: The authorization code MUST be produced deterministically: identical valid input MUST
  always yield the same code (no random generation).

**Token (`POST /token`)**

- **FR-004**: The system MUST expose `POST /token` that accepts an `application/x-www-form-urlencoded`
  body containing `grant_type=authorization_code`, an authorization `code`, and client credentials
  (`client_id` and `client_secret`), per the OAuth2 authorization-code token-exchange convention.
- **FR-005**: The system MUST validate the supplied authorization code and reject unknown or invalid
  codes with a CAMARA-compliant error response.
- **FR-006**: The system MUST validate client credentials and reject missing or invalid credentials
  with `401 Unauthorized` and a CAMARA-compliant error body.
- **FR-007**: On success, the system MUST return a Bearer access token, including `token_type:
  Bearer` and `expires_in: 3600`.
- **FR-008**: The issued access token MUST have genuine, enforceable expiry semantics: after 3600
  seconds it MUST be treated as expired and rejected by protected endpoints. The token value itself
  is opaque and unique per issuance (an explicit, documented exception to the determinism rule in
  FR-019); all other response fields remain deterministic.

**Check (`POST /sim-swap/v2/check`)**

- **FR-009**: The system MUST expose `POST /sim-swap/v2/check` (CAMARA-style versioned base path)
  that accepts a JSON body `{ "phoneNumber": "<E.164>", "maxAge": <integer> }`, where `maxAge` is an
  optional integer number of hours `>= 0`.
- **FR-010**: The system MUST require Bearer token authentication on `/check` and reject requests
  with a missing or malformed Authorization header using `401 Unauthorized`.
- **FR-011**: The system MUST validate the Bearer token, rejecting unknown/forged tokens and
  expired tokens with `401 Unauthorized` and a CAMARA-compliant error body.
- **FR-012**: For an authenticated request, the system MUST determine whether a SIM swap occurred
  based solely on the seeded dataset and the supplied `maxAge`, returning a `swapped` boolean.
- **FR-013**: For phone number `+12345550100` (last SIM swap 2 hours ago), the system MUST return
  `swapped: true` when `maxAge >= 2`, otherwise `swapped: false`.
- **FR-014**: For phone number `+12345550101` (last SIM swap 50 hours ago), the system MUST return
  `swapped: true` when `maxAge >= 50`, otherwise `swapped: false`.
- **FR-015**: For phone number `+12345550102` (never swapped), the system MUST always return
  `swapped: false`, regardless of `maxAge`.
- **FR-016**: For any phone number not present in the seeded dataset, the system MUST return
  `404 Not Found` with a CAMARA-compliant error body.
- **FR-017**: The system MUST validate `maxAge` when provided and reject negative, fractional, or
  non-numeric values with a `400`/`422` CAMARA-compliant error.

**Cross-cutting**

- **FR-018**: Every endpoint MUST return CAMARA-compliant request/response and error schemas,
  following the CAMARA SIM Swap specification conventions. All error responses MUST use the CAMARA
  standard error body `{ "status": <int>, "code": "<UPPER_SNAKE>", "message": "<text>" }` with
  CAMARA codes such as `NOT_FOUND`, `UNAUTHENTICATED`, and `INVALID_ARGUMENT`, applied uniformly
  across `/authorize`, `/token`, and `/sim-swap/v2/check`.
- **FR-019**: All responses MUST be deterministic - identical inputs MUST always produce identical
  outputs - and MUST derive exclusively from in-repository seeded data. The sole documented exception
  is the opaque access-token string value (per FR-008), which is unique per issuance to support real
  expiry; all other fields, including the swap decision and error bodies, remain deterministic.
- **FR-020**: The system MUST NOT connect to, call, or depend on any external system, real telecom
  network, carrier, or production CAMARA gateway.
- **FR-021**: Error responses MUST NOT leak stack traces or internal implementation details, and
  MUST return appropriate HTTP status codes (including `400`, `401`, `404`, `422`).
- **FR-022**: The SIM swap decision logic MUST treat the seeded "hours ago" values as fixed
  reference data; request timestamps MUST NOT influence the swap decision outcome.

### Key Entities *(include if feature involves data)*

- **Seeded Subscriber Record**: Represents a phone number known to the mock and its SIM swap
  history. Attributes: phone number (E.164), last SIM swap recency in hours (`2`, `50`, or "never").
  The seeded set is exactly:
  - `+12345550100` -> last SIM swap 2 hours ago
  - `+12345550101` -> last SIM swap 50 hours ago
  - `+12345550102` -> never swapped
- **Authorization Code**: A short-lived code issued by `/authorize` for a phone number and consumed
  by `/token`. Produced deterministically from seeded logic.
- **Access Token**: A Bearer token issued by `/token`, carrying an enforceable 3600-second lifetime,
  required to call `/sim-swap/v2/check`. The token string is opaque and unique per issuance (the one
  documented determinism exception); validity includes issuance authenticity and non-expiry.
- **Client Credentials**: A `client_id` / `client_secret` pair validated at `/token`. Sourced from
  configuration/environment, never hardcoded or embedded in seeded business data.
- **SIM Swap Check Result**: The outcome returned by `/check`, principally a `swapped` boolean
  derived from the seeded record and the supplied `maxAge`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A demonstrator can complete the full flow (`/authorize` -> `/token` -> `/check`) for a
  seeded phone number and receive a correct `swapped` result in under 2 minutes of manual steps.
- **SC-002**: For all three seeded numbers across representative `maxAge` values, 100% of `/check`
  responses match the deterministic rules in FR-013 through FR-015.
- **SC-003**: Repeating any identical request 10 times yields 10 identical responses (0% variance),
  demonstrating determinism.
- **SC-004**: 100% of error conditions enumerated in Edge Cases return the correct HTTP status code
  (`400`/`422`, `401`, or `404`) with a CAMARA-compliant error body.
- **SC-005**: A token used immediately after issuance succeeds at `/check`, and a token presented
  after its 3600-second lifetime is rejected with `401`, demonstrating real, enforceable expiry.
- **SC-006**: An unknown phone number at `/check` returns `404` in 100% of attempts.
- **SC-007**: The service starts and serves all three endpoints with no external network calls,
  verifiable while offline.

## Assumptions

- **Default `maxAge` behavior**: When `maxAge` is omitted at `/check`, the service applies a default
  that treats the window as unbounded (i.e., reports `swapped: true` for any number with a recorded
  swap, and `false` for the never-swapped number). This default is deterministic and documented;
  if CAMARA conventions dictate a different default, that convention takes precedence.
- **Phone number format**: Phone numbers are expected in E.164 format (for example,
  `+12345550100`); validation enforces a well-formed format before lookup.
- **Authorization code lifetime**: Authorization codes are accepted by `/token` within the demo
  session; precise code-expiry semantics are not a stated requirement and default to the minimum
  needed to complete a demo flow.
- **Client credentials source**: Valid `client_id` / `client_secret` values are supplied via
  environment variables (per the constitution's secure-configuration principle), not hardcoded.
- **CAMARA schema precedence**: Where this spec and the published CAMARA SIM Swap schema differ in
  field naming or error structure, the CAMARA schema is authoritative for response shape. The
  resolved contract decisions (see Clarifications) are: SIM Swap check mounted at
  `/sim-swap/v2/check`, OAuth endpoints (`/authorize`, `/token`) at the root, `/token` accepting a
  form-encoded `grant_type=authorization_code` body, and the CAMARA `{ status, code, message }`
  error body used across all endpoints.
- **Testing scope**: Per the project constitution (Principle IX), automated test files are out of
  scope; acceptance is verified manually against the seeded dataset.
- **Mock-only scope**: No persistence, no real subscribers, and no external integrations exist; all
  data is in-repository seeded fixtures.
