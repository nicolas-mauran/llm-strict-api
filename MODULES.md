# LSA Modules

Status: Draft (`v0.1`)

This document is **normative** for LSA modules.
It does not define, modify, or override any behavior of LSA Core.

Normative authority for LSA Core is exclusively defined by:
- `spec/LSA-Core-v0.1.md`
- `spec/Non-Goals.md`

## Normative language

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** in this document are to be interpreted as described in RFC 2119.

## 1. Overview

LSA modules define optional, strictly testable extensions to LSA behavior without expanding LSA Core.

Each module:
- has its own specification document and conformance tests
- is versioned independently
- is explicitly discoverable via `GET /v1/capabilities`

## 2. Terminology

- **Module**: an optional, versioned specification that defines behaviors beyond LSA Core.
- **Module ID**: a string identifier for a module version (e.g., `structured:v0.1`).
- **Module name**: the portion of a Module ID before the version delimiter `:` (e.g., `structured` in `structured:v0.1`).
- **Activated module**: a module listed in `/v1/capabilities.lsa.modules`.
- **Module metadata**: additional, module-specific discovery information published via `/v1/capabilities.extensions`.

## 3. Module identifiers

Modules **MUST** be identified by a Module ID string.

Module IDs **SHOULD** match one of the following formats:
- unnamespaced: `^[a-z0-9]+(-[a-z0-9]+)*:v[0-9]+\.[0-9]+$` (e.g., `structured:v0.1`, `json-mode:v1.0`)
- namespaced: `^[a-z0-9]+(\.[a-z0-9-]+)+:v[0-9]+\.[0-9]+$` (e.g., `com.acme.structured:v0.1`)

## 4. Discovery and activation

A server declares module support via `GET /v1/capabilities`:
- If a server supports at least one module, it **MUST** include `lsa.modules` (array of strings).
- If `lsa.modules` is absent, the server is interpreted as supporting no modules.

A module is **activated** if and only if its Module ID is present in `lsa.modules`.

`lsa.modules` **MUST NOT** contain more than one Module ID with the same Module name.
For example, a server **MUST NOT** declare both `structured:v0.1` and `structured:v0.2` at the same time.

## 5. Strict gating

Clients **MUST NOT** rely on a module unless it is activated.

If a request includes module-specific fields for a module that is not activated, the server **MUST** reject the request with `400 Bad Request` (by the LSA Core unknown fields rule).

When a module is activated, the request/response objects for affected endpoints **MUST** conform to the union of:
- LSA Core requirements, and
- the module specification requirements.

Unknown fields outside that union **MUST** be rejected (no silent drops).

## 6. Compatibility rules

Modules **MUST NOT** change the normative semantics of any LSA Core field.

Modules **MAY**:
- add additional constraints on existing LSA Core behavior when the module is activated
- define additional request fields and behaviors when the module is activated
- define non-Core endpoints
- publish additional, non-normative metadata via the LSA Core `extensions` mechanism

Modules **MUST** remain strictly testable with binary conformance criteria.

## 7. Module metadata in `/v1/capabilities`

Servers **MAY** publish module metadata inside `/v1/capabilities.extensions`.

For modules standardized by the LSA project (unnamespaced IDs), servers **SHOULD** use keys of the form:
- `lsa.<module_name>` (e.g., `lsa.structured`)

The namespace `lsa.*` is **RESERVED** for LSA standard modules and **MUST NOT** be used by vendor extensions.

Vendors **MUST** publish additional metadata using a vendor namespace:
- `com.example.lsa.<module_name>` (e.g., `com.acme.lsa.structured`)

## 8. Conformance

A module is considered compliant if it satisfies:
- all **MUST**/**MUST NOT** requirements in this document, and
- all **MUST**/**MUST NOT** requirements in the module’s own specification.
