# LSA – Decisions Log

This document records architectural and governance decisions for the
LLM Strict API (LSA) project.

Its purpose is to preserve intent, prevent accidental scope creep, and provide
a stable reference for contributors, reviewers, and future maintainers.

Normative API behavior is defined exclusively by the specification documents
(e.g. `spec/LSA-Core-v0.1.md`).

This file does not define API requirements and cannot override the specification.

For governance matters, only decisions explicitly recorded here are considered binding.

---

## 2025-01 – Project Initialization

### 1. Purpose of LSA
LSA is defined as a **strict, testable API contract for LLM inference**.

LSA does not aim to standardize all LLM features or provider-specific behaviors.
Its primary goal is to define a **minimal, deterministic, and observable API
surface** suitable for conformance testing.

---

### 2. LSA Core Scope
LSA Core intentionally standardizes **only a strict subset of the OpenAI-style API**.

The required endpoints for LSA Core are limited to:
- `POST /v1/chat/completions`
- `POST /v1/completions`
- `GET /v1/models`
- `GET /v1/capabilities` (LSA-specific)

The presence or absence of any additional endpoints does **not** affect LSA Core
compliance.

---

### 3. Strictness Principle
LSA Core follows a strict interpretation of API behavior:
- Unknown or unsupported fields **must not** be silently ignored.
- All mandatory behaviors must be **objectively testable**.
- Conformance is binary: **compliant or non-compliant**.

If a behavior cannot be tested automatically in a deterministic way, it does not
belong in LSA Core.

---

### 4. Non-Goals as a First-Class Concept
Explicit non-goals are considered essential to the integrity of the standard.

LSA Core explicitly excludes:
- tool calling and function execution
- multimodal inputs or outputs
- embeddings, fine-tuning, moderation
- performance guarantees or SLAs
- content quality or semantic correctness

Non-goals are documented separately and are normative.

---

### 5. Capabilities Declaration
Feature variability across implementations is handled via explicit capability
declaration (`/v1/capabilities`), not implicit inference or heuristics.

LSA does not attempt to normalize divergent behaviors through abstraction layers.

---

### 6. Versioning Philosophy
LSA v0.1 is published as a **Draft / Request for Comments**.

Early versions prioritize:
- clarity over completeness
- strictness over flexibility
- stability of scope over feature growth

Backward compatibility is not guaranteed prior to v1.0.

---

### 7. Repository Strategy
- **GitHub** is the canonical repository for LSA.
- **GitLab** is used as a read-only mirror when applicable.
- There is a single authoritative location for issues, pull requests, and decisions.

---

### 8. Tooling and AI Usage
AI-assisted tooling (Chat, Codex, agents) is used as a **structuring and drafting
aid**, not as an authority.

All changes to normative specifications must be:
- consciously reviewed
- explicitly written
- committed to the repository

No governance decision is considered valid unless it appears in this file.
No API requirement is considered valid unless it appears in the normative specification.

---

### 9. Streaming Semantics (Core v0.1)
LSA Core streaming is defined to be structurally strict without imposing temporal synchronization.

In particular:
- streaming MAY interleave choices when `n > 1`
- each streamed chunk MUST identify the target choice via its index
- reconstruction is deterministic and does not rely on client heuristics

The normative rules are defined in `spec/LSA-Core-v0.1.md`.

---

### 10. Truth over intent (model reporting)
`request.model` expresses a client preference. `response.model` reports the operational truth: the model that actually generated the output.

The specification requires servers to report the model that generated the output (even if it differs from the requested model due to routing, aliases, or fallback).

For streaming responses, this is made testable by including `model` in chunk objects and requiring it to be stable across the stream, as defined normatively in `spec/LSA-Core-v0.1.md`.

---

### 11. Modules strategy
LSA Core is intentionally minimal and text-only.

Significant functionality beyond Core is expected to be standardized through optional, versioned modules that are explicitly discoverable via `/v1/capabilities`.

Module conventions (naming, activation, and compatibility rules) are defined in `MODULES.md`.

The first standard module to be specified is structured outputs (`structured:v0.1`).

## Amendment Policy
This document may be updated only when a new decision is explicitly taken and
recorded.

Silent or implicit changes are not permitted.
