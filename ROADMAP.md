# LSA Roadmap

This document describes the intended evolution of LLM Strict API (LSA).
It is **non-normative** and does not define or modify any API behavior.

Normative authority is exclusively defined by:
- `spec/LSA-Core-v0.1.md`
- `spec/Non-Goals.md`

This roadmap exists to clarify sequencing and prevent misinterpretation
of intent, especially regarding the absence or timing of implementations.

LSA follows a **spec-first, test-first** methodology.

---

## Phase 0 – Core Specification (current)

**Objective**  
Define a minimal, strict, and testable API contract for LLM inference.

Deliverables:
- `spec/LSA-Core-v0.1.md` (normative)
- `spec/Non-Goals.md` (normative)
- DECISIONS.md (rationale and governance, non-normative)
- README.md (positioning and intent, non-normative)
- OpenAPI definition (non-normative)
  - An OpenAPI 3.1 document for LSA Core v0.1: `openapi/lsa-core-v0.1.openapi.yaml`
  - Intended for tooling and documentation only (not normative)

Status:
- Deterministic request and response schemas
- Explicit rejection of unknown fields
- Fully specified streaming semantics (SSE, termination, fail-fast)
- Atomicity guarantees for multi-choice streaming
- Extensions mechanism scoped to responses only
- Agentic behavior explicitly excluded from Core

At this stage, LSA Core defines **what compliant behavior is**,
not how it must be implemented.

---

## Phase 1 – Conformance Definition (RFC v0.1)

**Objective**  
Make LSA Core behavior objectively verifiable without imposing an implementation.

Deliverables:
- COMPLIANCE.md
  - Exhaustive list of compliance requirements
  - Binary pass/fail criteria
- MODULES.md
  - Module naming/versioning conventions
  - Activation rules via `/v1/capabilities`
  - Rules that keep modules from diluting Core
  - Request-field collision policy (standard modules vs vendor-specific extensions)
  - Module metadata conventions via `/v1/capabilities.extensions` (e.g., `lsa.<module>`)
- Conformance test suite
  - Request validation
  - Response shape validation
  - `/v1/capabilities` and module gating tests
  - Streaming reconstruction and termination
  - Error handling and atomicity
- Test suite location: `conformance/`
- Validation tooling
  - Offline validation of JSON responses
  - Validation of SSE transcripts

Notes:
- No reference server is provided at this stage.
- A MockLSA test fixture may be used to validate the test suite itself
  (non-normative, non-production).
- Tests are considered the first executable expression of the specification.
- This phase corresponds to a public RFC and feedback period.

---

## Phase 2 – Reference Implementation (post-RFC)

**Objective**  
Demonstrate that LSA Core can be implemented without ambiguity.

Deliverables:
- Minimal reference implementation
  - Correctness only
  - No optimization assumptions
  - No compatibility heuristics
- Implementation must pass 100% of conformance tests

Non-goals:
- Performance
- Scalability
- Production readiness

The reference implementation is **non-normative**.
The specification remains the sole authority.

---

## Phase 3 – Optional Modules

**Objective**  
Extend LSA without compromising Core guarantees.

Examples:
- LSA-Structured (structured outputs)
- LSA-Tools (agentic / tool calling)
- LSA-Embeddings
- LSA-Multimodal

Rules:
- Modules MUST NOT alter LSA Core semantics
- Modules are declared via `/v1/capabilities`
- Module metadata MAY be published via `/v1/capabilities.extensions` (e.g., `lsa.structured`)
- Each module has its own specification and conformance tests

---

## Phase 4 – Stabilization (v1.0)

**Objective**  
Declare LSA Core stable.

Criteria:
- Specification frozen
- Conformance tests complete
- At least one independent implementation passes all tests
- Public review period completed

---

## Guiding Principle

If a behavior cannot be tested automatically,
it does not belong in LSA Core.
