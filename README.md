# LLM Strict API
**A minimal, strict, and testable API contract for LLM inference.**

---

## Why this exists (RFC context)

OpenAI-style LLM APIs appear compatible but diverge in critical ways:
ignored fields, inconsistent streaming framing, unstable error shapes,
and undocumented behaviors.

These divergences break agents, automated pipelines, and generic tooling.

LLM Strict API (LSA) proposes a minimal, deterministic HTTP+JSON contract
so that any two compliant implementations behave identically at the
network boundary.

This repository hosts the v0.1 RFC.
Critical technical feedback is explicitly encouraged.

This RFC intentionally prioritizes determinism over convenience.
Counter-examples and objections are explicitly welcome.

---

## Status
**Draft – Request for Comments (v0.1)**

This repository contains a draft specification published for public technical
review. Stability is not guaranteed prior to v1.0.

Note: This README reflects the current RFC discussion context.
Normative behavior is defined exclusively by the versioned specification documents.

---

## Purpose
LLM Strict API (LSA) defines a **minimal and strictly testable API contract** for
LLM inference.

The goal is to provide a **deterministic baseline** that can be implemented by
different LLM engines and verified through objective conformance tests.

LSA intentionally focuses on **observable API behavior**, not on model quality,
performance, or provider-specific features.

---

## Scope
LSA Core standardizes a **strict subset of OpenAI-style APIs** required for basic
LLM inference and model discovery.

LSA Core is intentionally small. It defines what **strict compatibility** means,
not a full-featured provider API.

Additional functionality may be defined through **optional modules**, without
affecting LSA Core compliance.

---

## LSA Core
LSA Core requires support for the following endpoints only:

- `POST /v1/chat/completions`
- `POST /v1/completions`
- `GET /v1/models`
- `GET /v1/capabilities` (LSA-specific)

The presence or absence of any additional endpoints does not impact LSA Core
compliance.

---

## Strictness
LSA Core enforces strict behavior:

- Mandatory fields and behaviors are required to be implemented exactly as specified.
- Unsupported or unknown fields must not be silently ignored.
- All Core behaviors must be objectively testable.
- Compliance is binary: compliant or non-compliant.

If a behavior cannot be tested deterministically, it does not belong in LSA Core.

Note: LSA Core responses may include an optional `extensions` object. Clients that require maximal compatibility with strict OpenAI SDK typings may need to ignore or strip `extensions`.

---

## Capabilities
Feature variability across implementations is handled through explicit capability
declaration via `GET /v1/capabilities`.

In `v0.1`, this endpoint exposes only Core-level information (including activated
module identifiers). Future versions may extend it with richer module discovery
and metadata.

LSA does not rely on heuristics or implicit inference.

## Future modules

- LSA Core is intentionally text-only.
- Structured outputs will be standardized in a separate module (e.g., LSA-Structured).
- Agentic/tool calling will be standardized in a separate module (e.g., LSA Tools).
- Discovery of supported modules will rely on `/v1/capabilities`.
- Module conventions are described in `MODULES.md`.

---

## Non-Goals
LSA Core explicitly does **not** standardize:

- tool or function calling
- multimodal inputs or outputs
- embeddings, fine-tuning, or moderation
- performance characteristics or SLAs
- semantic quality or correctness of responses

Non-goals are normative and documented separately.

---

## Specification
The authoritative definition of LSA Core is provided by the following documents:

- `spec/LSA-Core-v0.1.md`
- `spec/Non-Goals.md`

In case of ambiguity, these documents are normative.

LSA modules are specified separately, e.g.:
- `spec/modules/LSA-Structured-v0.1.md`

---

## Conformance
LSA compliance applies only to **LSA Core**, unless explicitly stated otherwise.

Support for optional modules does not affect Core compliance.

Conformance tests live in `conformance/`.

---

## Contributions
Technical feedback is welcome.

- Feedback must reference a specific section of the specification.
- Requests that expand LSA Core scope are considered out of scope.
- This repository is the single authoritative location for issues and pull
  requests.

---

## Repository Policy
- This GitHub repository is canonical.
- Any mirrors are read-only.
- Governance decisions are recorded in `DECISIONS.md`.

---

## License
This specification is licensed under the MIT License.

See the `LICENSE` file for details.
