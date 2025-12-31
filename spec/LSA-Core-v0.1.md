# LLM Strict API (LSA) — Core v0.1

Status: Draft (`v0.1`)

The specification version is `v0.1`.

## 1. Introduction

LLM Strict API (LSA) Core defines a strict, testable, deterministic HTTP+JSON contract for LLM inference, using an OpenAI-style shape for maximum ecosystem interoperability.

LSA Core is intentionally small: it standardizes only what can be specified unambiguously and tested automatically.

## 2. Normative language

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** in this document are to be interpreted as described in RFC 2119.

## 3. Goals

An LSA Core compliant server:

- behaves deterministically at the HTTP/JSON boundary (status codes, schemas, streaming framing)
- rejects ambiguous inputs (no silent coercion, no silent field drops)
- provides predictable error shapes and types

LSA Core does not attempt to standardize model behavior or output quality.

## 4. Scope (LSA Core boundary)

### 4.1 Required endpoints

An LSA Core server **MUST** implement all of the following endpoints:

- `POST /v1/chat/completions`
- `POST /v1/completions`
- `GET /v1/models`
- `GET /v1/capabilities`

An implementation **MAY** expose additional endpoints. Additional endpoints are not part of LSA Core.

### 4.2 Text-only conversation model

LSA Core is text-only.

For `POST /v1/chat/completions`, message roles are strictly limited to:

- `system`
- `user`
- `assistant`

Any other role value **MUST** be rejected as an invalid request.

## 5. Strictness rules (applies to all endpoints)

### 5.1 Media types

- Requests with a body **MUST** use `Content-Type: application/json` (optionally with an explicit `charset` parameter, e.g. `application/json; charset=utf-8`).
- Servers **MUST** respond with `Content-Type: application/json` for non-streaming responses (optionally with an explicit `charset` parameter).
- Streaming responses **MUST** use `Content-Type: text/event-stream` (optionally with an explicit `charset` parameter).

If the request `Content-Type` is not supported, the server **MUST** return `415 Unsupported Media Type`.

### 5.2 JSON validity

If a request body is not valid JSON, the server **MUST** return `400 Bad Request`.

### 5.3 Unknown fields

For all LSA Core request objects defined in this specification, any unknown field **MUST** produce a `400 Bad Request`. Request objects **MUST NOT** contain an `extensions` field in v0.1; if present, the server **MUST** return `400 Bad Request`.

For all LSA Core response objects defined in this specification, unknown fields **MUST NOT** be present, except as allowed by the `extensions` field (section 5.6).

### 5.4 Error shape is stable

All non-2xx responses (except empty-body responses such as `204`) **MUST** use the error object defined in section 7.

### 5.5 Parameter constraints

- `n` (when present) **MUST** be an integer greater than or equal to `1`.
- `max_tokens` (when present) **MUST** be an integer greater than or equal to `0`.
- `temperature` (when present) **MUST** be a finite number (NaN and infinities are not permitted).
- `top_p` (when present) **MUST** be a finite number (NaN and infinities are not permitted).
- `stop` (when present) **MUST** be either a string, or an array whose elements are strings; an empty array is permitted. Implementations **MAY** reject inputs whose `stop` array length or contents exceed implementation-defined limits.
- `created` fields (when present) **MUST** be integers greater than or equal to `0`, representing seconds since Unix epoch.

### 5.6 Extensions

- LSA Core response objects **MAY** include an optional `extensions` object to carry non-core, vendor-specific, or experimental fields.
- If present, `extensions` **MUST** be an object.
- Keys inside `extensions` **MUST** be namespaced and match the pattern `^[a-z0-9]+(\.[a-z0-9-]+)+$` (e.g., `com.acme.trace_id`, `org.example.meta`). Servers **MUST NOT** send invalid or non-namespaced keys. Clients **MAY** treat responses that contain invalid `extensions` keys as non compliant.
- Each `extensions` value **MUST** be valid JSON (object, array, string, number, boolean, or null).
- Clients and servers **MAY** ignore `extensions` content. `extensions` **MUST NOT** change the normative semantics of any LSA Core field.
- Adding new top-level fields outside of `extensions` is a breaking change and requires a new LSA Core version. Adding new `extensions` keys is non breaking.

Non-normative note: Request-side extensions are excluded in v0.1 to prevent non-standard behavior knobs. Future versions may standardize request extensions.
## 6. Endpoints

### 6.1 `POST /v1/chat/completions`

#### 6.1.1 Request schema

The request body **MUST** be a JSON object with the following fields:

- `model` (string, **required**)
- `messages` (array, **required**; length >= 1)
- `stream` (boolean, optional; default `false`)
- `temperature` (number, optional)
- `top_p` (number, optional)
- `max_tokens` (integer, optional)
- `stop` (string or array of strings, optional)
- `n` (integer, optional; default `1`)

Each item in `messages` **MUST** be a JSON object with the following fields:

- `role` (string, **required**; one of `system`, `user`, `assistant`)
- `content` (string, **required**)
- `name` (non-empty string, optional; servers **MUST NOT** change LSA Core v0.1 behavior based on `name`)

Message objects **MUST NOT** contain any other fields.

`content` **MUST** be a string; an empty string is permitted.

#### 6.1.2 Response schema (non-streaming)

If `stream` is `false` (or omitted), the server **MUST** return `200 OK` with a JSON object:

- `id` (string, required)
- `object` (string, required; **MUST** be `chat.completion`)
- `created` (integer, required; seconds since Unix epoch)
- `model` (string, required)
  - **MUST** identify the model that generated the output.
  - **MAY** differ from `request.model` due to routing or aliases.
  - If disclosure is restricted, `response.model` **MAY** be opaque, but:
    - It **MUST** deterministically map to the same operational model across requests.
    - The same opaque identifier **MUST NOT** be reused for different operational models.
  - If `/v1/models` is supported, this value **SHOULD** appear in that list unless access control or implementation policy restricts model listing.
- `choices` (array, required; length == `n`)
- `usage` (object, optional)
- `extensions` (object, optional; see section 5.6)

Each item in `choices` **MUST** be a JSON object:

- `index` (integer, required)
- `message` (object, required)
- `finish_reason` (string, required; non-null `finish_reason` **MUST** be a non-empty string; implementations **MUST** support at least `stop` and `length`)

`message` **MUST** be:

- `role` (string, required; **MUST** be `assistant`)
- `content` (string, required)

Additional invariants (non-streaming):

- Every `choices[*].index` **MUST** be in the range `0..(n-1)`.
- All `choices[*].index` values **MUST** be unique.
- The set of `choices[*].index` values **MUST** cover every integer in `0..(n-1)` (order of `choices` is not significant).
- If `max_tokens` is `0`, then for every choice, `message.content` **MUST** be an empty string and `finish_reason` **MUST** be `length`.
- If `max_tokens` is reached, `finish_reason` **MUST** be `length` even if a stop sequence is also detected at that position. `finish_reason` **MUST** be `stop` only when termination occurs before reaching `max_tokens`.

If `usage` is present, it **MUST** be:

- `prompt_tokens` (integer, required)
- `completion_tokens` (integer, required)
- `total_tokens` (integer, required)

If `usage` is present, `total_tokens` **MUST** equal `prompt_tokens + completion_tokens`. Servers **MAY** omit `usage`. When present, `usage` applies to the entire response (not per-choice).

#### 6.1.3 Streaming (SSE)

If `stream` is `true`, the server **MUST** stream a Server-Sent Events (SSE) response.

- Each SSE event **MUST** be a single `data:` line followed by a blank line.
- The JSON payload **MUST** be emitted as a single line (no pretty-print); unescaped newline characters in the JSON payload are not permitted.
- The `data:` payload **MUST** be either a JSON object or the literal string `[DONE]`.

For JSON events, the payload **MUST** be either:

- a chat completion chunk object
- the error object defined in section 7

Client validation:

- If a client receives a `data:` payload that is valid JSON but does not conform to either the chunk object schema or the error object schema, the client **MUST** treat the stream as failed, discard all received data, and close the connection.

A chat completion chunk object **MUST** be a JSON object with:

- `id` (string, required; **MUST** be identical across all chunks for the stream)
- `object` (string, required; **MUST** be `chat.completion.chunk`)
- `model` (string, required)
  - **MUST** be identical across all chunks for the stream.
  - **MUST** identify the model that generated the output.
  - **MAY** differ from `request.model` due to routing or aliases.
  - If disclosure is restricted, `response.model` **MAY** be opaque, but:
    - It **MUST** deterministically map to the same operational model across requests.
    - The same opaque identifier **MUST NOT** be reused for different operational models.
  - If `/v1/models` is supported, this value **SHOULD** appear in that list unless access control or implementation policy restricts model listing.
- `choices` (array, required; `1 <= length <= n`)
- `extensions` (object, optional; see section 5.6)

`extensions` behavior in streaming:

- `extensions` **MAY** appear on any chunk object.
- `extensions` keys and values **MAY** vary between chunks.
- Clients **MUST NOT** assume consistency of `extensions` across chunks.

Each streamed `choices[i]` object **MUST** contain:

- `index` (integer, required)
- `delta` (object, required)
- `finish_reason` (string or null, required)

`delta` **MAY** contain:

- `role` (string; when present, **MUST** be `assistant`)
- `content` (string)

`delta` objects **MUST NOT** contain any other fields.

Streaming semantics:

- Let `n` be the request `n` value (default `1`).
- In all chunk objects, every `choices[i].index` **MUST** be in the range `0..(n-1)`.
- In a single chunk object, `choices[*].index` values **MUST** be unique.
- A choice update with `finish_reason: null` is a delta update.
- For delta updates (`finish_reason: null`), `delta` **MUST** contain at least one of `role` or `content`.
- For delta updates, if `delta.content` is present, it **MUST** be a non-empty string.
- A choice update with `finish_reason != null` is a final update for that `index`.
- In streaming, `finish_reason` **MUST** be `null` for delta updates. For final updates, `finish_reason` **MUST** be a non-empty string. Implementations **MUST** support at least the values `stop` and `length`.
- After a final update is sent for a given `index`, the server **MUST NOT** send any further chunk updates for that `index`.
- Unless the stream ends with an error object, the server **MUST** send exactly one final update for each `index` in `0..(n-1)`.
- If `max_tokens` is `0`, the first chunk for each `index` **MUST** be a final update (no delta updates are permitted), `finish_reason` **MUST** be `length`, and `delta` **MUST NOT** contain `content`.
- Every chunk object in the stream **MUST** contain at least one choice update (`choices` length `>= 1`).

Reconstruction:

- For each `index`, the full assistant `content` is the concatenation (in received order) of all `delta.content` values for that `index` (treat missing `delta.content` as an empty string).

Termination:

- On successful completion, the stream **MUST** terminate by sending `data: [DONE]` followed by a blank line, and `[DONE]` **MUST** be sent only after all choices have received a final update.
- If an error occurs after streaming begins, the server **MUST** send exactly one SSE event whose `data:` payload is the section 7 error object, then close the connection; the server **MUST NOT** send `[DONE]` after an error object.
- If the server detects an invalid chunk state (e.g., duplicate index in a chunk, index out of range, malformed JSON), it **MUST** fail fast by sending a single error object event and closing the connection; the server **MUST NOT** attempt to continue streaming after such an error.
- If any error occurs after streaming begins, the entire streamed response is invalid: all choices previously streamed **MUST** be considered non-delivered.
- If the connection closes before all final updates are received or before `[DONE]`, the stream **MUST** be treated as failed.

Note (non-normative): This requirement ensures that all streamed chunks can be unambiguously associated with the same logical response and prevents implementations from generating per-chunk identifiers.

### 6.2 `POST /v1/completions`

#### 6.2.1 Request schema

The request body **MUST** be a JSON object with the following fields:

- `model` (string, **required**)
- `prompt` (string, **required**)
- `stream` (boolean, optional; default `false`)
- `temperature` (number, optional)
- `top_p` (number, optional)
- `max_tokens` (integer, optional)
- `stop` (string or array of strings, optional)
- `n` (integer, optional; default `1`)

#### 6.2.2 Response schema (non-streaming)

If `stream` is `false` (or omitted), the server **MUST** return `200 OK` with a JSON object:

- `id` (string, required)
- `object` (string, required; **MUST** be `text_completion`)
- `created` (integer, required; seconds since Unix epoch)
- `model` (string, required)
  - **MUST** identify the model that generated the output.
  - **MAY** differ from `request.model` due to routing or aliases.
  - If disclosure is restricted, `response.model` **MAY** be opaque, but:
    - It **MUST** deterministically map to the same operational model across requests.
    - The same opaque identifier **MUST NOT** be reused for different operational models.
  - If `/v1/models` is supported, this value **SHOULD** appear in that list unless access control or implementation policy restricts model listing.
- `choices` (array, required; length == `n`)
- `usage` (object, optional; same schema as section 6.1.2)
- `extensions` (object, optional; see section 5.6)

Each item in `choices` **MUST** be a JSON object:

- `index` (integer, required)
- `text` (string, required)
- `finish_reason` (string, required; non-null `finish_reason` **MUST** be a non-empty string; implementations **MUST** support at least `stop` and `length`)

Additional invariants (non-streaming):

- Every `choices[*].index` **MUST** be in the range `0..(n-1)`.
- All `choices[*].index` values **MUST** be unique.
- The set of `choices[*].index` values **MUST** cover every integer in `0..(n-1)` (order of `choices` is not significant).
- If `max_tokens` is `0`, then for every choice, `text` **MUST** be an empty string and `finish_reason` **MUST** be `length`.
- If `max_tokens` is reached, `finish_reason` **MUST** be `length` even if a stop sequence is also detected at that position. `finish_reason` **MUST** be `stop` only when termination occurs before reaching `max_tokens`.

#### 6.2.3 Streaming (SSE)

If `stream` is `true`, the server **MUST** stream a Server-Sent Events (SSE) response following the framing rules in section 6.1.3.

For JSON events, the payload **MUST** be either:

- a completion chunk object
- the error object defined in section 7

Client validation:

- If a client receives a `data:` payload that is valid JSON but does not conform to either the chunk object schema or the error object schema, the client **MUST** treat the stream as failed, discard all received data, and close the connection.

A completion chunk object **MUST** be a JSON object with:

- `id` (string, required; **MUST** be identical across all chunks for the stream)
- `object` (string, required; **MUST** be `text_completion.chunk`)
- `model` (string, required)
  - **MUST** be identical across all chunks for the stream.
  - **MUST** identify the model that generated the output.
  - **MAY** differ from `request.model` due to routing or aliases.
  - If disclosure is restricted, `response.model` **MAY** be opaque, but:
    - It **MUST** deterministically map to the same operational model across requests.
    - The same opaque identifier **MUST NOT** be reused for different operational models.
  - If `/v1/models` is supported, this value **SHOULD** appear in that list unless access control or implementation policy restricts model listing.
- `choices` (array, required; `1 <= length <= n`)
- `extensions` (object, optional; see section 5.6)

`extensions` behavior in streaming:

- `extensions` **MAY** appear on any chunk object.
- `extensions` keys and values **MAY** vary between chunks.
- Clients **MUST NOT** assume consistency of `extensions` across chunks.

Each streamed `choices[i]` object **MUST** contain:

- `index` (integer, required)
- `text` (string, required)
- `finish_reason` (string or null, required)

Streaming semantics:

- Let `n` be the request `n` value (default `1`).
- In all chunk objects, every `choices[i].index` **MUST** be in the range `0..(n-1)`.
- In a single chunk object, `choices[*].index` values **MUST** be unique.
- A choice update with `finish_reason: null` is a delta update.
- A choice update with `finish_reason != null` is a final update for that `index`.
- After a final update is sent for a given `index`, the server **MUST NOT** send any further chunk updates for that `index`.
- Unless the stream ends with an error object, the server **MUST** send exactly one final update for each `index` in `0..(n-1)`.
- If `max_tokens` is `0`, the first chunk for each `index` **MUST** be a final update (no delta updates are permitted), `finish_reason` **MUST** be `length`, and `text` **MUST** be an empty string.
- For delta updates (`finish_reason: null`), `text` **MUST** be a non-empty string.
- Every chunk object in the stream **MUST** contain at least one choice update (`choices` length `>= 1`).

- In streaming, `finish_reason` **MUST** be `null` for delta updates. For final updates, `finish_reason` **MUST** be a non-empty string. Implementations **MUST** support at least the values `stop` and `length`.

Reconstruction:

- For each `index`, the full completion `text` is the concatenation (in received order) of all streamed `choices[i].text` values for that `index`.

Termination:

- On successful completion, the stream **MUST** terminate by sending `data: [DONE]` followed by a blank line, and `[DONE]` **MUST** be sent only after all choices have received a final update.
- If an error occurs after streaming begins, the server **MUST** send exactly one SSE event whose `data:` payload is the section 7 error object, then close the connection; the server **MUST NOT** send `[DONE]` after an error object.
- If the server detects an invalid chunk state (e.g., duplicate index in a chunk, index out of range, malformed JSON), it **MUST** fail fast by sending a single error object event and closing the connection; the server **MUST NOT** attempt to continue streaming after such an error.
- If any error occurs after streaming begins, the entire streamed response is invalid: all choices previously streamed **MUST** be considered non-delivered.
- If the connection closes before all final updates are received or before `[DONE]`, the stream **MUST** be treated as failed.

Note (non-normative): This requirement ensures that all streamed chunks can be unambiguously associated with the same logical response and prevents implementations from generating per-chunk identifiers.

### 6.3 `GET /v1/models`

The server **MUST** return `200 OK` with a JSON object:

- `object` (string, required; **MUST** be `list`)
- `data` (array, required)

Each item in `data` **MUST** be a JSON object:

- `id` (string, required)
- `object` (string, required; **MUST** be `model`)
- `created` (integer, optional)
- `owned_by` (string, optional)
- `extensions` (object, optional; see section 5.6)

### 6.4 `GET /v1/capabilities`

In `v0.1`, `/v1/capabilities` exposes only Core-level information, including activated module identifiers. Future versions may extend this structure with richer module discovery and metadata.

The server **MUST** return `200 OK` with a JSON object:

- `object` (string, required; **MUST** be `capabilities`)
- `lsa` (object, required)
- `endpoints` (object, required)
- `extensions` (object, optional; see section 5.6)

`lsa` **MUST** be:

- `core` (string, required; **MUST** be `v0.1`)
- `modules` (array of strings, optional; e.g., `["tools:v0.1"]`). By convention, `core` is not repeated in `modules`.

`endpoints` **MUST** be:

- `chat_completions` (boolean, required; **MUST** be `true`)
- `completions` (boolean, required; **MUST** be `true`)
- `models` (boolean, required; **MUST** be `true`)
- `capabilities` (boolean, required; **MUST** be `true`)

Non-normative note: In v0.1, all LSA Core endpoints are required and these booleans are always `true`. This structure exists for forward compatibility with optional modules in future versions.

## 7. Error model

Error responses **MUST** return a JSON object of the form:

```json
{
  "error": {
    "type": "invalid_request_error",
    "message": "Human-readable message",
    "param": "/json/pointer/or/null",
    "code": "machine_readable_code_or_null"
  }
}
```

- `error.type` (string, required) **MUST** be one of:
  - `invalid_request_error`
  - `not_found_error`
  - `service_unavailable`
  - `server_error`
- `error.message` (string, required) **MUST** be a non-empty human-readable string. It **MAY** be localized. Clients **MUST NOT** rely on `error.message` for programmatic handling.
- `error.param` (string or null, required) **MUST** be a JSON Pointer (RFC 6901) to the failing field when applicable. Examples: `/messages/0/role`, `/stop/1`.
- `error.code` (string or null, required) is an implementation-defined machine-readable code.

Minimum required status/type mapping:

- Schema/validation errors **MUST** return `400` with `invalid_request_error`.
- Unknown model **MUST** return `404` with `not_found_error`.
- Backend unavailable **MUST** return `503` with `service_unavailable`.
- Unexpected server failures **MUST** return `500` with `server_error`.

## 8. Conformance

An implementation is **LSA Core v0.1 compliant** if it satisfies every **MUST** and **MUST NOT** requirement in this document.

## 9. Non-goals

LSA Core has explicit non-goals to prevent scope creep. See `spec/Non-Goals.md`.
