<!--
SYNC IMPACT REPORT
==================
Version change: (none / template) → 1.0.0
Bump rationale: Initial ratification of the project constitution (no prior versioned document).

Modified principles (template placeholder → concrete):
  - [PRINCIPLE_1_NAME] → I. Python-First with FastAPI
  - [PRINCIPLE_2_NAME] → II. CAMARA API Specification Compliance
  - [PRINCIPLE_3_NAME] → III. Robust Error Handling
  - [PRINCIPLE_4_NAME] → IV. Clean, Documented Code
  - [PRINCIPLE_5_NAME] → V. Secure Configuration via Environment Variables
  - (added) VI. Railway Deployability
  - (added) VII. Mock / Demonstration Scope Only
  - (added) VIII. Seeded, Deterministic Responses
  - (added) IX. Testing Out of Scope (No Test Files Required)

Added sections:
  - Core Principles expanded from 5 to 9 principles
  - Section 2: Technology & Deployment Constraints (was [SECTION_2_NAME])
  - Section 3: Development Workflow & Quality Gates (was [SECTION_3_NAME])
  - Governance (concrete rules filled in)

Removed sections: none (all template placeholders replaced with concrete content)

Templates requiring updates:
  - ✅ .specify/templates/plan-template.md (Constitution Check gates + Testing default reconciled to Principle IX)
  - ✅ .specify/templates/spec-template.md (clarified "Independent Test" is manual/demonstrable; automated tests out of scope)
  - ✅ .specify/templates/tasks-template.md (test tasks annotated as out-of-scope by default per Principle IX; TDD imperatives made conditional)
  - ✅ .specify/templates/constitution-template.md (source template; left intact as the reusable template)
  - ✅ .github/prompts/*.prompt.md and .github/agents/*.agent.md (generic Spec Kit tooling; read the constitution dynamically — no contradictions, no changes needed)

Follow-up TODOs: none (RATIFICATION_DATE supplied for initial adoption)
-->

# camara-simswap-api Constitution

## Core Principles

### I. Python-First with FastAPI

All application code MUST be written in Python (version 3.11 or newer) using the FastAPI
framework. No other programming language or web framework may be used for application logic,
routing, request handling, validation, or response serialization. Supporting tooling (for
example, shell scripts used purely for deployment) is permitted only when it does not implement
API behavior.

**Rationale**: A single language and framework keeps the mock focused, reviewable, and aligned
with CAMARA reference implementations that target Python and FastAPI.

### II. CAMARA API Specification Compliance

Every endpoint MUST conform to the CAMARA API specification for SIM Swap, including resource
naming, URL structure, request and response schemas, error response structures, and API
versioning conventions. Field names, data types, and HTTP semantics MUST match the published
CAMARA SIM Swap definition. Any deviation is prohibited unless it is explicitly documented as a
mock-only limitation.

**Rationale**: The value of the mock is fidelity to the standard; consumers must be able to
integrate against it as if it were a specification-compliant implementation.

### III. Robust Error Handling

Every endpoint MUST implement explicit error handling and return appropriate HTTP status codes,
including but not limited to 400, 401, 403, 404, 422, and 500. Error response bodies MUST follow
the CAMARA error schema (for example `status`, `code`, and `message`). Unhandled exceptions MUST
NOT leak stack traces or internal implementation details to clients.

**Rationale**: Predictable, standard-compliant errors are essential for realistic integration
testing and a trustworthy demonstration.

### IV. Clean, Documented Code

Code MUST be clean, readable, and consistently formatted. Every module, class, and function MUST
include a docstring describing its purpose, parameters, return values, and raised errors where
applicable. Names MUST be descriptive and self-explanatory; dead code and commented-out blocks
MUST NOT be committed.

**Rationale**: This project is a teaching and demonstration artifact, so clarity and documentation
are first-class deliverables, not afterthoughts.

### V. Secure Configuration via Environment Variables

All secrets, tokens, credentials, and environment-specific settings MUST be supplied through
environment variables and loaded at runtime. Sensitive values MUST NOT be hardcoded in source,
committed to version control, or embedded in seeded data. A documented list of required variables
MUST be maintained (for example, an `.env.example` file).

**Rationale**: Even a mock must model secure configuration practices and remain safe to publish in
a public repository.

### VI. Railway Deployability

The project MUST remain deployable to Railway at all times. It MUST include a valid `Procfile` and
a `requirements.txt` that together start the FastAPI application. Any change affecting startup,
dependencies, or the process command MUST keep these deployment artifacts current and correct.

**Rationale**: One-command cloud deployment is a core demonstration goal; broken deployment
configuration defeats the purpose of the project.

### VII. Mock / Demonstration Scope Only

This service is a mock for demonstration purposes only. It MUST NOT connect to, call, or depend on
real telecom networks, carrier systems, production CAMARA gateways, or any external third-party
service. All behavior MUST be fully self-contained within this repository.

**Rationale**: Restricting scope guarantees safety, repeatability, and zero risk of affecting real
subscribers or production systems.

### VIII. Seeded, Deterministic Responses

All responses MUST be derived from predefined, seeded data. Responses MUST be deterministic:
identical inputs MUST always produce identical outputs. Random, time-variant, or otherwise
nondeterministic generation of business data is prohibited. Timestamps required by the CAMARA
schema MAY reflect the request time but MUST NOT influence decision logic or outcomes.

**Rationale**: Determinism makes the mock reliable for demos, documentation, and automated consumer
verification.

### IX. Testing Out of Scope (No Test Files Required)

Automated test files are explicitly NOT required for this project. No testing discipline, coverage
threshold, or test-first / TDD workflow is mandated. Contributors MAY add tests for their own
convenience, but the absence of tests MUST NOT block changes, reviews, or deployment. All
templates and task lists MUST treat test tasks as optional and disabled by default.

**Rationale**: As a small, deterministic mock, manual verification against seeded data is
sufficient; mandating tests would add overhead without proportional value.

## Technology & Deployment Constraints

- **Language and runtime**: Python 3.11+ only; FastAPI for all HTTP concerns; an ASGI server
  (for example, Uvicorn) for serving the application.
- **Endpoints**: At minimum `/authorize`, `/token`, and `/check`, each CAMARA-compliant per
  Principle II.
- **Configuration**: Twelve-factor style; all configuration via environment variables, with an
  `.env.example` documenting every required variable (Principle V).
- **Deployment artifacts**: `Procfile` and `requirements.txt` MUST exist at the repository root and
  remain valid for Railway deployment (Principle VI).
- **External calls**: None permitted; the service is fully self-contained (Principle VII).
- **Data**: Seeded fixtures stored in-repo; lookups MUST be deterministic (Principle VIII).

## Development Workflow & Quality Gates

- **Compliance review**: Code review MUST verify adherence to every principle, with particular
  attention to CAMARA schema conformance, error handling, docstrings, and the absence of hardcoded
  secrets or external calls.
- **Deployment gate**: Any change touching dependencies or startup MUST be validated to still boot
  locally and on Railway before merge.
- **Determinism gate**: Reviewers MUST confirm that responses are seeded and reproducible for
  identical inputs.
- **Documentation gate**: New modules, classes, and functions MUST ship with docstrings
  (Principle IV).
- **Testing**: Automated tests are out of scope (Principle IX); their absence is never a review or
  merge blocker. If tests are added voluntarily, they remain optional and MUST NOT introduce
  external dependencies or violate Principle VII.

## Governance

This constitution supersedes all other practices and conventions for this repository. Where any
guidance conflicts with this document, the constitution takes precedence.

Amendments MUST be proposed via a pull request that updates this document, states the rationale,
and applies the versioning policy below; at least one maintainer MUST approve before merge.

Versioning policy (semantic versioning):

- **MAJOR**: Backward-incompatible removal or redefinition of a principle or of governance rules.
- **MINOR**: A new principle or section, or materially expanded guidance.
- **PATCH**: Clarifications, wording, or non-semantic refinements.

Compliance review: every pull request MUST be checked against the principles; violations MUST be
fixed or explicitly justified in the pull request description, and unjustifiable violations block
merge. Runtime development guidance lives in `README.md`; contributors SHOULD consult it alongside
this constitution.

**Version**: 1.0.0 | **Ratified**: 2026-06-19 | **Last Amended**: 2026-06-19
