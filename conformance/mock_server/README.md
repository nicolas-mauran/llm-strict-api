# MockLSA Server (Core v0.1 Test Fixture)

This server is a deterministic, non-normative fixture used to validate the
conformance test suite itself. It is **not** a reference implementation.

It implements a minimal subset of LSA Core v0.1:
- Required endpoints (`/v1/capabilities`, `/v1/models`,
  `/v1/chat/completions`, `/v1/completions`)
- Strict request validation (unknown fields rejected)
- Deterministic streaming via SSE

## Run

```sh
python conformance/mock_server/server.py
```

Optional flags:

```sh
python conformance/mock_server/server.py --host 127.0.0.1 --port 8000 --model mock-model
```

Enable the Structured module:

```sh
python conformance/mock_server/server.py --structured
```

Publish structured module metadata in capabilities:

```sh
python conformance/mock_server/server.py --structured --structured-metadata
```

## Run the conformance suite against MockLSA

```sh
pytest --endpoint http://127.0.0.1:8000
```

If you use a different model id:

```sh
pytest --endpoint http://127.0.0.1:8000 --model fake-model
```
