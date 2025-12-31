# LSA Conformance Tests (Draft)

This directory contains a pytest-based conformance test suite for:
- LSA Core `v0.1` (`spec/LSA-Core-v0.1.md`)
- optional LSA modules (when activated), e.g. `structured:v0.1`

This suite is intentionally strict: unknown fields, invalid SSE framing, or schema mismatches are treated as non-compliance.

## Install

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Run

```sh
pytest --endpoint http://localhost:8000
```

If your server requires a specific model id:

```sh
pytest --endpoint http://localhost:8000 --model mistral
```

If your server requires custom headers (repeatable):

```sh
pytest --endpoint http://localhost:8000 --header "Authorization: Bearer XXX"
```

## MockLSA server (test fixture)

If you want to validate the test suite itself, use the bundled MockLSA server:

```sh
python conformance/mock_server/server.py
pytest --endpoint http://127.0.0.1:8000
```

Or use the helper script (optional port parameter, default 8000):

```sh
conformance/run_mock.sh
conformance/run_mock.sh --port 8001
```

To exercise the Structured module tests:

```sh
python conformance/mock_server/server.py --structured
pytest --endpoint http://127.0.0.1:8000 -m structured
```

With the helper script:

```sh
conformance/run_mock.sh --structured
conformance/run_mock.sh --structured --structured-metadata
```

Optional: publish structured metadata in capabilities:

```sh
python conformance/mock_server/server.py --structured --structured-metadata
```

If you require the metadata to be present:

```sh
pytest --endpoint http://127.0.0.1:8000 -m structured --expect-structured-metadata
```

MockLSA is non-normative and **not** a reference implementation.

## Markers

- `core`: Core-level strictness tests
- `chat`: `POST /v1/chat/completions`
- `completions`: `POST /v1/completions`
- `streaming`: SSE streaming tests
- `modules`: module tests
- `structured`: `structured:v0.1` module tests (skipped unless activated)
