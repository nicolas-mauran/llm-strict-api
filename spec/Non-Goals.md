# LSA Core v0.1 — Non-Goals

Status: Draft (`v0.1`)

This document is normative for the scope of LSA Core: it states what LSA Core intentionally does **not** standardize.

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are to be interpreted as described in RFC 2119, consistent with `spec/LSA-Core-v0.1.md`.

## Principle

If a behavior cannot be tested automatically in a binary way (compliant / non-compliant), it does not belong in LSA Core.

## Non-goals (LSA Core)

### 1) Output quality or semantics

LSA Core does not define, measure, or compare:

- factual correctness
- style, helpfulness, alignment
- semantic equivalence across models

Conformance is about the API contract, not the generated content.

### 2) Tool calling / function calling

LSA Core does not standardize:

- tool/function calling request fields
- tool call result message formats
- tool execution orchestration

Tool calling is intentionally excluded from LSA Core. It may be standardized in a separate LSA module (e.g., LSA Tools).

Any support for tool calling MUST be implemented outside of LSA Core, through non-Core endpoints or explicit extensions. Tool calling MUST NOT alter the request or response schemas of LSA Core endpoints.
Tool calling is excluded from LSA Core, not from LSA as a whole: it may be addressed via optional modules.

### 3) Multimodality

LSA Core is text-only and does not standardize:

- images, audio, video
- file inputs/outputs

### 4) Embeddings and fine-tuning

LSA Core does not standardize:

- embeddings or vector representations
- embedding endpoints
- fine-tuning, training, or adaptation workflows

Any support for embeddings or fine-tuning MUST be implemented outside of LSA Core, through non-Core endpoints or explicit extensions.

Embeddings or fine-tuning MUST NOT alter the request or response schemas of LSA Core endpoints.

### 5) Long context and memory management

LSA Core does not standardize:

- long-context behavior or windowing strategies
- conversation persistence or “memory”
- automatic summarization or truncation policies

Clients MUST NOT assume any particular memory behavior beyond what is explicitly present in the request.

### 6) Performance, throughput, or SLAs

LSA Core does not define:

- latency targets
- tokens/second expectations
- uptime guarantees

### 7) Safety, moderation, or policy enforcement

LSA Core does not standardize:

- safety filtering behavior
- refusal styles
- moderation endpoints or categories

### 8) Cross-provider equivalence

LSA Core does not guarantee:

- identical outputs across providers
- reproducibility across backends
- consistent tokenization or token accounting
