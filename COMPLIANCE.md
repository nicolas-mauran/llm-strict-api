# LSA Core v0.1 — Compliance Checklist

Status: Draft (`v0.1`)

This document is **non-normative**.
It is a convenience checklist derived from the LSA Core specification:
- `spec/LSA-Core-v0.1.md`
- `spec/Non-Goals.md` (normative exclusions)

If there is any discrepancy between this document and the specification, the specification is authoritative.

This checklist covers **LSA Core v0.1** only.
Module compliance is defined by:
- `MODULES.md`
- each module’s specification (e.g. `spec/modules/LSA-Structured-v0.1.md`)

## How to use this checklist

- Implementers: validate your server against every item.
- Test authors: each item should be expressible as a deterministic pass/fail test.

## 1) Required endpoints (spec 4.1)

- [ ] Implement all required endpoints:
  - [ ] `POST /v1/chat/completions`
  - [ ] `POST /v1/completions`
  - [ ] `GET /v1/models`
  - [ ] `GET /v1/capabilities`

## 2) Global strictness rules (spec 5)

### 2.1 Media types (spec 5.1)

- [ ] Requests with a body reject unsupported `Content-Type` with `415 Unsupported Media Type`.
- [ ] Non-streaming responses use `Content-Type: application/json`.
- [ ] Streaming responses use `Content-Type: text/event-stream`.

### 2.2 JSON validity (spec 5.2)

- [ ] Invalid JSON request bodies return `400 Bad Request`.

### 2.3 Unknown fields (spec 5.3)

- [ ] Unknown fields in LSA Core request objects return `400 Bad Request`.
- [ ] LSA Core request objects reject an `extensions` field with `400 Bad Request`.
- [ ] LSA Core response objects contain no unknown fields, except `extensions` as allowed by spec 5.6.

### 2.4 Error shape (spec 5.4, 7)

- [ ] All non-2xx responses (except empty-body responses such as `204`) use the section 7 error object shape.
- [ ] `error.type` is one of: `invalid_request_error`, `not_found_error`, `service_unavailable`, `server_error`.
- [ ] `error.message` is a non-empty string; clients must not rely on it for programmatic handling.
- [ ] `error.param` is a JSON Pointer (RFC 6901) or null.
- [ ] `error.code` is a string or null.

### 2.5 Parameter constraints (spec 5.5)

- [ ] `n` (when present) is an integer `>= 1`; otherwise `400`.
- [ ] `max_tokens` (when present) is an integer `>= 0`; otherwise `400`.
- [ ] `temperature` (when present) is a finite number (no NaN/Infinity); otherwise `400`.
- [ ] `top_p` (when present) is a finite number (no NaN/Infinity); otherwise `400`.
- [ ] `stop` (when present) is a string OR an array of strings (empty array permitted); otherwise `400`.
- [ ] All `created` fields (when present) are integers `>= 0`.

### 2.6 Extensions (spec 5.6)

- [ ] If present, `extensions` is an object.
- [ ] `extensions` keys are namespaced and match `^[a-z0-9]+(\.[a-z0-9-]+)+$`.
- [ ] Server never sends invalid or non-namespaced `extensions` keys.
- [ ] Every `extensions` value is valid JSON.
- [ ] `extensions` does not change the semantics of any LSA Core field.

## 3) `POST /v1/chat/completions` (spec 6.1)

### 3.1 Request validation (spec 6.1.1)

- [ ] Request body matches the schema exactly (unknown fields rejected).
- [ ] `messages` length is `>= 1`.
- [ ] Each message object contains only `role`, `content`, and optional `name`.
- [ ] `role` is one of: `system`, `user`, `assistant`.
- [ ] `content` is a string (empty string permitted).
- [ ] If present, `name` is a non-empty string; server does not change Core v0.1 behavior based on `name`.

### 3.2 Response validation (non-streaming) (spec 6.1.2)

- [ ] If `stream` is false/omitted:
  - [ ] Response is `200 OK` JSON object with required fields (`id`, `object`, `created`, `model`, `choices`) and only allowed optional fields (`usage`, `extensions`).
  - [ ] `object` is `chat.completion`.
  - [ ] `choices` length equals `n`.
  - [ ] Each choice has `index`, `message`, `finish_reason`.
  - [ ] `message` has `role: assistant` and `content` (string, empty string permitted).
  - [ ] `finish_reason` is a non-empty string; implementation supports at least `stop` and `length`.
  - [ ] If `max_tokens` is reached, `finish_reason` is `length` even if a stop sequence is detected at that position; `finish_reason` is `stop` only when termination occurs before reaching `max_tokens`.
  - [ ] If `response.model` is opaque due to disclosure policy, it consistently maps to the same operational model across requests and is not reused for different models.
  - [ ] `choices[*].index` are all in `0..(n-1)`, unique, and cover every integer in `0..(n-1)`.
  - [ ] If `max_tokens` is `0`, then `message.content` is `""` and `finish_reason` is `length`.
  - [ ] If `usage` is present, it matches the schema and `total_tokens = prompt_tokens + completion_tokens`.
  - [ ] Note (non-testable): token counts are not standardized; only the internal arithmetic invariant is testable.

### 3.3 Response validation (streaming SSE) (spec 6.1.3)

- [ ] If `stream` is true:
  - [ ] SSE framing:
    - [ ] Each event is a single `data:` line + blank line.
    - [ ] JSON is emitted as a single line (no pretty-print; no unescaped newlines).
    - [ ] `data:` is either a JSON object or `[DONE]`.
  - [ ] Chunk object schema:
    - [ ] `object` is `chat.completion.chunk`.
    - [ ] `id` is stable across all chunks for the stream.
    - [ ] `model` is present and stable across all chunks for the stream.
    - [ ] `choices` length is `1..n` and each chunk contains at least one choice update.
  - [ ] Choice update invariants:
    - [ ] `choices[*].index` are in `0..(n-1)` and unique within a chunk.
    - [ ] Delta update: `finish_reason` is `null`; `delta` contains at least one of `role`/`content`; if `delta.content` present it is non-empty.
    - [ ] Final update: `finish_reason` is a non-empty string; implementation supports at least `stop` and `length`.
    - [ ] No updates are sent after a final update for a given `index`.
    - [ ] Unless an error occurs, exactly one final update is sent per `index` in `0..(n-1)`.
    - [ ] If `max_tokens` is `0`, the first update per `index` is final, `finish_reason` is `length`, and no `delta.content` is sent.
  - [ ] Reconstruction:
    - [ ] For each `index`, assistant `content` is the concatenation (received order) of all `delta.content` values for that `index` (missing `delta.content` treated as `""`).
  - [ ] Termination:
    - [ ] On success, send `[DONE]` only after all finals, then close.
    - [ ] On error after streaming begins, send exactly one error object event, then close; do not send `[DONE]`.
    - [ ] Fail fast on invalid chunk state (single error object event + close; do not continue).
    - [ ] Atomicity: if any error occurs after streaming begins, all choices previously streamed are considered non-delivered.
    - [ ] If the connection closes before all finals or before `[DONE]`, the stream is treated as failed.

## 4) `POST /v1/completions` (spec 6.2)

### 4.1 Request validation (spec 6.2.1)

- [ ] Request body matches the schema exactly (unknown fields rejected).
- [ ] `prompt` is a string.

### 4.2 Response validation (non-streaming) (spec 6.2.2)

- [ ] If `stream` is false/omitted:
  - [ ] Response is `200 OK` JSON object with required fields (`id`, `object`, `created`, `model`, `choices`) and only allowed optional fields (`usage`, `extensions`).
  - [ ] `object` is `text_completion`.
  - [ ] `choices` length equals `n`.
  - [ ] Each choice has `index`, `text`, `finish_reason`.
  - [ ] `text` is a string (empty string permitted).
  - [ ] `finish_reason` is a non-empty string; implementation supports at least `stop` and `length`.
  - [ ] If `max_tokens` is reached, `finish_reason` is `length` even if a stop sequence is detected at that position; `finish_reason` is `stop` only when termination occurs before reaching `max_tokens`.
  - [ ] If `response.model` is opaque due to disclosure policy, it consistently maps to the same operational model across requests and is not reused for different models.
  - [ ] `choices[*].index` are all in `0..(n-1)`, unique, and cover every integer in `0..(n-1)`.
  - [ ] If `max_tokens` is `0`, then `text` is `""` and `finish_reason` is `length`.
  - [ ] If `usage` is present, `total_tokens = prompt_tokens + completion_tokens`.

### 4.3 Response validation (streaming SSE) (spec 6.2.3)

- [ ] If `stream` is true:
  - [ ] SSE framing follows spec 6.1.3 framing rules.
  - [ ] Chunk object schema:
    - [ ] `object` is `text_completion.chunk`.
    - [ ] `id` is stable across all chunks for the stream.
    - [ ] `model` is present and stable across all chunks for the stream.
    - [ ] `choices` length is `1..n` and each chunk contains at least one choice update.
  - [ ] Choice update invariants:
    - [ ] Delta update: `finish_reason` is `null` and `text` is a non-empty string.
    - [ ] Final update: `finish_reason` is a non-empty string; implementation supports at least `stop` and `length`.
    - [ ] No updates after final per `index`.
    - [ ] Unless an error occurs, exactly one final per `index`.
    - [ ] If `max_tokens` is `0`, the first update per `index` is final, `finish_reason` is `length`, and `text` is `""`.
  - [ ] Reconstruction: for each `index`, full `text` is concatenation (received order) of all streamed `choices[i].text` values for that `index`.
  - [ ] Termination/atomicity/connection-close semantics match the requirements in spec 6.2.3.

## 5) `GET /v1/models` (spec 6.3)

- [ ] Response is `200 OK` JSON object:
  - [ ] `object` is `list`
  - [ ] `data` is an array
- [ ] Each item in `data` is a JSON object:
  - [ ] `id` (string) and `object: model` are present
  - [ ] only allowed optional fields (`created`, `owned_by`, `extensions`) are present

## 6) `GET /v1/capabilities` (spec 6.4)

- [ ] Response is `200 OK` JSON object:
  - [ ] `object` is `capabilities`
  - [ ] `lsa` object is present
  - [ ] `endpoints` object is present
- [ ] `lsa.core` is exactly `v0.1`.
- [ ] If present, `lsa.modules` is an array of strings.
- [ ] `endpoints.chat_completions`, `endpoints.completions`, `endpoints.models`, `endpoints.capabilities` are all present and `true`.

## 7) Error status/type mapping (spec 7)

- [ ] Schema/validation errors: `400` + `invalid_request_error`.
- [ ] Unknown model: `404` + `not_found_error`.
- [ ] Backend unavailable: `503` + `service_unavailable`.
- [ ] Unexpected server failures: `500` + `server_error`.

## 8) Conformance definition (spec 8)

- [ ] The implementation satisfies every **MUST** and **MUST NOT** requirement in `spec/LSA-Core-v0.1.md`.
