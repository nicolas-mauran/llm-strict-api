# LSA Module — Structured Outputs v0.1

Status: Draft (`v0.1`)

Depends on: LSA Core `v0.1` (`spec/LSA-Core-v0.1.md`)

## 1. Introduction

LSA-Structured extends LSA Core to allow clients to require that model outputs are valid JSON and conform to a client-provided JSON Schema.

This module is designed for deterministic, programmatic integrations where ambiguous or malformed text outputs are unacceptable.

## 2. Normative language

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** in this document are to be interpreted as described in RFC 2119.

## 3. Discovery and activation

### 3.1 Module ID

The Module ID for this specification is `structured:v0.1`.

### 3.2 Capabilities

If an implementation supports this module, `GET /v1/capabilities` **MUST** list `structured:v0.1` in `lsa.modules`.

Implementations **MAY** publish module metadata in `GET /v1/capabilities.extensions` under the key `lsa.structured`.

If present, `lsa.structured` **MUST** be a JSON object.

## 4. Request extensions

This module extends the request schema of:
- `POST /v1/chat/completions`
- `POST /v1/completions`

If this module is not activated, requests that include any of the fields defined in this section are invalid and **MUST** be rejected with `400 Bad Request` (by the LSA Core unknown fields rule).

When this module is activated, requests that include module-defined fields **MAY** be subject to additional validation constraints defined by this module.

### 4.1 `response_format`

When this module is activated, requests to the endpoints listed in section 4 **MAY** include:
- `response_format` (object, optional)

If present, `response_format` **MUST** be a JSON object with:
- `type` (string, required; **MUST** be `json_schema`)
- `json_schema` (object, required)

`response_format` **MUST NOT** contain any other fields.

### 4.2 `json_schema`

`response_format.json_schema` **MUST** be a JSON object with:
- `name` (string, required; **MUST** be a non-empty string)
- `schema` (object, required)
- `strict` (boolean, required; **MUST** be `true`)

`response_format.json_schema` **MAY** include:
- `description` (string, optional)

`response_format.json_schema` **MUST NOT** contain any other fields.

## 5. Server behavior

All requirements in this section apply only when `response_format` is present.

### 5.1 Pre-validation

The server **MUST** validate `response_format` and reject invalid inputs with `400 Bad Request` (`invalid_request_error`), including at least:

- invalid `response_format` shape or values
- `json_schema` is not a JSON object
- `json_schema.schema` is not a JSON object
- invalid JSON Schema syntax (JSON Schema draft-07)
- any request where `max_tokens` is `0`

Servers **MUST** support at least JSON Schema draft-07 for validating and enforcing `response_format.json_schema.schema`.
Implementations **MAY** support additional JSON Schema dialects, but if a schema cannot be validated/enforced under the implementation’s supported dialect(s), the server **MUST** reject the request with `400 Bad Request` (`invalid_request_error`).

Non-normative note: LSA Core defines `max_tokens=0` as producing an empty output string. An empty string is not valid JSON text (RFC 8259), so it is incompatible with this module’s output guarantee.

### 5.2 Output guarantee (strict)

For each choice in the response:

- The final output string (`message.content` for chat completions, `text` for completions) **MUST** be valid JSON text (RFC 8259).
- The parsed JSON value **MUST** validate against `response_format.json_schema.schema`.
- Servers **MUST NOT** include non-JSON text outside the JSON output (except whitespace permitted by RFC 8259).

### 5.3 Failure semantics

If the server cannot produce an output that satisfies section 5.2 after accepting the request, it **MUST** fail the request:

- for non-streaming responses: return `500` with `server_error`
- for streaming responses: follow the LSA Core streaming error termination rules (send one error object event, then close the connection; do not send `[DONE]`)

The response is atomic: if any choice fails section 5.2, the entire response **MUST** be treated as failed.

## 6. Conformance

An implementation is **LSA-Structured v0.1 compliant** if it satisfies every **MUST** and **MUST NOT** requirement in this document.
