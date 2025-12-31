#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse


LSA_CORE_VERSION = "v0.1"
DEFAULT_MODEL_ID = "mock-model"
STRUCTURED_MODULE_ID = "structured:v0.1"


def _json_dumps(payload: Any) -> str:
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=True)


def _contains_non_finite(value: Any) -> bool:
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, dict):
        return any(_contains_non_finite(v) for v in value.values())
    if isinstance(value, list):
        return any(_contains_non_finite(v) for v in value)
    return False


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _error_payload(error_type: str, message: str, param: str | None = None, code: str | None = None) -> dict[str, Any]:
    return {"error": {"type": error_type, "message": message, "param": param, "code": code}}


class MockLSAHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MockLSA/0.1"

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/v1/capabilities":
            self._handle_capabilities()
            return
        if path == "/v1/models":
            self._handle_models()
            return
        self._send_error_json(404, "not_found_error", "Unknown endpoint.")

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path not in ("/v1/chat/completions", "/v1/completions"):
            self._send_error_json(404, "not_found_error", "Unknown endpoint.")
            return

        content_type = self.headers.get("Content-Type", "")
        if not content_type.lower().startswith("application/json"):
            self._discard_body()
            self._send_error_json(415, "invalid_request_error", "Unsupported Content-Type.")
            return

        payload = self._read_json_body()
        if payload is None:
            return

        if path == "/v1/chat/completions":
            self._handle_chat(payload)
        else:
            self._handle_completions(payload)

    def _read_json_body(self) -> dict[str, Any] | None:
        length_raw = self.headers.get("Content-Length", "0")
        try:
            length = int(length_raw)
        except ValueError:
            self._send_error_json(400, "invalid_request_error", "Invalid Content-Length.")
            return None

        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            self._send_error_json(400, "invalid_request_error", "Empty JSON body.")
            return None

        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_error_json(400, "invalid_request_error", "Invalid JSON.")
            return None

        if _contains_non_finite(payload):
            self._send_error_json(400, "invalid_request_error", "Non-finite number in JSON body.")
            return None

        if not isinstance(payload, dict):
            self._send_error_json(400, "invalid_request_error", "Request body must be a JSON object.")
            return None

        return payload

    def _discard_body(self) -> None:
        length_raw = self.headers.get("Content-Length", "0")
        try:
            length = int(length_raw)
        except ValueError:
            length = 0
        if length > 0:
            self.rfile.read(length)

    def _handle_capabilities(self) -> None:
        modules: list[str] = []
        if getattr(self.server, "structured_enabled", False):
            modules.append(STRUCTURED_MODULE_ID)

        payload = {
            "object": "capabilities",
            "lsa": {"core": LSA_CORE_VERSION, "modules": modules},
            "endpoints": {
                "chat_completions": True,
                "completions": True,
                "models": True,
                "capabilities": True,
            },
        }
        if getattr(self.server, "structured_metadata", False):
            payload["extensions"] = {
                "lsa.structured": {
                    "json_schema_drafts": ["draft-07"],
                    "strict_only": True,
                }
            }
        self._send_json(200, payload)

    def _handle_models(self) -> None:
        now = int(time.time())
        payload = {
            "object": "list",
            "data": [
                {
                    "id": self.server.model_id,
                    "object": "model",
                    "created": now,
                    "owned_by": "fake",
                }
            ],
        }
        self._send_json(200, payload)

    def _handle_chat(self, payload: dict[str, Any]) -> None:
        validated = self._validate_chat_request(payload)
        if validated is None:
            return
        model_id, n, max_tokens, stream, structured_schema = validated

        if stream:
            events = self._chat_stream_events(model_id, n, max_tokens, structured_schema)
            self._send_sse(events)
            return

        response = self._chat_non_streaming_response(model_id, n, max_tokens, structured_schema)
        self._send_json(200, response)

    def _handle_completions(self, payload: dict[str, Any]) -> None:
        validated = self._validate_completions_request(payload)
        if validated is None:
            return
        model_id, n, max_tokens, stream, structured_schema = validated

        if stream:
            events = self._completions_stream_events(model_id, n, max_tokens, structured_schema)
            self._send_sse(events)
            return

        response = self._completions_non_streaming_response(model_id, n, max_tokens, structured_schema)
        self._send_json(200, response)

    def _validate_chat_request(self, payload: dict[str, Any]) -> tuple[str, int, int, bool, dict[str, Any] | None] | None:
        structured_enabled = getattr(self.server, "structured_enabled", False)
        allowed = {"model", "messages", "stream", "max_tokens", "n", "temperature", "top_p", "stop"}
        if structured_enabled:
            allowed.add("response_format")
        extra = set(payload.keys()) - allowed
        if extra:
            self._send_error_json(400, "invalid_request_error", f"Unknown fields: {sorted(extra)}")
            return None

        model_id = payload.get("model")
        if not isinstance(model_id, str) or model_id == "":
            self._send_error_json(400, "invalid_request_error", "model must be a non-empty string.")
            return None

        messages = payload.get("messages")
        if not isinstance(messages, list) or len(messages) == 0:
            self._send_error_json(400, "invalid_request_error", "messages must be a non-empty array.")
            return None

        for message in messages:
            if not isinstance(message, dict):
                self._send_error_json(400, "invalid_request_error", "message must be an object.")
                return None
            msg_extra = set(message.keys()) - {"role", "content", "name"}
            if msg_extra:
                self._send_error_json(400, "invalid_request_error", f"Unknown message fields: {sorted(msg_extra)}")
                return None
            role = message.get("role")
            if role not in {"system", "user", "assistant"}:
                self._send_error_json(400, "invalid_request_error", "role must be one of system, user, assistant.")
                return None
            content = message.get("content")
            if not isinstance(content, str):
                self._send_error_json(400, "invalid_request_error", "content must be a string.")
                return None
            if "name" in message:
                name = message.get("name")
                if not isinstance(name, str) or name == "":
                    self._send_error_json(400, "invalid_request_error", "name must be a non-empty string.")
                    return None

        stream = payload.get("stream", False)
        if not isinstance(stream, bool):
            self._send_error_json(400, "invalid_request_error", "stream must be a boolean.")
            return None

        n = payload.get("n", 1)
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            self._send_error_json(400, "invalid_request_error", "n must be an integer >= 1.")
            return None

        max_tokens = payload.get("max_tokens", 1)
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or max_tokens < 0:
            self._send_error_json(400, "invalid_request_error", "max_tokens must be an integer >= 0.")
            return None

        for key in ("temperature", "top_p"):
            if key in payload:
                value = payload[key]
                if not _is_number(value) or not math.isfinite(float(value)):
                    self._send_error_json(400, "invalid_request_error", f"{key} must be a finite number.")
                    return None

        if "stop" in payload:
            stop = payload["stop"]
            if isinstance(stop, str):
                pass
            elif isinstance(stop, list):
                if not all(isinstance(item, str) for item in stop):
                    self._send_error_json(400, "invalid_request_error", "stop array items must be strings.")
                    return None
            else:
                self._send_error_json(400, "invalid_request_error", "stop must be a string or array of strings.")
                return None

        structured_schema = None
        if structured_enabled and "response_format" in payload:
            structured_schema = self._validate_response_format(payload.get("response_format"), max_tokens)
            if structured_schema is None:
                return None

        return model_id, n, max_tokens, stream, structured_schema

    def _validate_completions_request(self, payload: dict[str, Any]) -> tuple[str, int, int, bool, dict[str, Any] | None] | None:
        structured_enabled = getattr(self.server, "structured_enabled", False)
        allowed = {"model", "prompt", "stream", "max_tokens", "n", "temperature", "top_p", "stop"}
        if structured_enabled:
            allowed.add("response_format")
        extra = set(payload.keys()) - allowed
        if extra:
            self._send_error_json(400, "invalid_request_error", f"Unknown fields: {sorted(extra)}")
            return None

        model_id = payload.get("model")
        if not isinstance(model_id, str) or model_id == "":
            self._send_error_json(400, "invalid_request_error", "model must be a non-empty string.")
            return None

        prompt = payload.get("prompt")
        if not isinstance(prompt, str):
            self._send_error_json(400, "invalid_request_error", "prompt must be a string.")
            return None

        stream = payload.get("stream", False)
        if not isinstance(stream, bool):
            self._send_error_json(400, "invalid_request_error", "stream must be a boolean.")
            return None

        n = payload.get("n", 1)
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            self._send_error_json(400, "invalid_request_error", "n must be an integer >= 1.")
            return None

        max_tokens = payload.get("max_tokens", 1)
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or max_tokens < 0:
            self._send_error_json(400, "invalid_request_error", "max_tokens must be an integer >= 0.")
            return None

        for key in ("temperature", "top_p"):
            if key in payload:
                value = payload[key]
                if not _is_number(value) or not math.isfinite(float(value)):
                    self._send_error_json(400, "invalid_request_error", f"{key} must be a finite number.")
                    return None

        if "stop" in payload:
            stop = payload["stop"]
            if isinstance(stop, str):
                pass
            elif isinstance(stop, list):
                if not all(isinstance(item, str) for item in stop):
                    self._send_error_json(400, "invalid_request_error", "stop array items must be strings.")
                    return None
            else:
                self._send_error_json(400, "invalid_request_error", "stop must be a string or array of strings.")
                return None

        structured_schema = None
        if structured_enabled and "response_format" in payload:
            structured_schema = self._validate_response_format(payload.get("response_format"), max_tokens)
            if structured_schema is None:
                return None

        return model_id, n, max_tokens, stream, structured_schema

    def _validate_response_format(self, response_format: Any, max_tokens: int) -> dict[str, Any] | None:
        if not isinstance(response_format, dict):
            self._send_error_json(400, "invalid_request_error", "response_format must be an object.")
            return None

        allowed = {"type", "json_schema"}
        extra = set(response_format.keys()) - allowed
        if extra:
            self._send_error_json(400, "invalid_request_error", f"response_format has unknown fields: {sorted(extra)}")
            return None

        if response_format.get("type") != "json_schema":
            self._send_error_json(400, "invalid_request_error", "response_format.type must be 'json_schema'.")
            return None

        json_schema = response_format.get("json_schema")
        if not isinstance(json_schema, dict):
            self._send_error_json(400, "invalid_request_error", "response_format.json_schema must be an object.")
            return None

        allowed_schema_fields = {"name", "schema", "strict", "description"}
        extra_schema = set(json_schema.keys()) - allowed_schema_fields
        if extra_schema:
            self._send_error_json(400, "invalid_request_error", f"json_schema has unknown fields: {sorted(extra_schema)}")
            return None

        name = json_schema.get("name")
        if not isinstance(name, str) or name == "":
            self._send_error_json(400, "invalid_request_error", "json_schema.name must be a non-empty string.")
            return None

        schema = json_schema.get("schema")
        if not isinstance(schema, dict):
            self._send_error_json(400, "invalid_request_error", "json_schema.schema must be an object.")
            return None

        strict = json_schema.get("strict")
        if strict is not True:
            self._send_error_json(400, "invalid_request_error", "json_schema.strict must be true.")
            return None

        if "description" in json_schema and not isinstance(json_schema["description"], str):
            self._send_error_json(400, "invalid_request_error", "json_schema.description must be a string.")
            return None

        if max_tokens == 0:
            self._send_error_json(400, "invalid_request_error", "max_tokens=0 is not allowed for structured output.")
            return None

        try:
            from jsonschema import Draft7Validator
        except Exception:
            self._send_error_json(500, "server_error", "jsonschema is required for structured output.")
            return None

        try:
            Draft7Validator.check_schema(schema)
        except Exception:
            self._send_error_json(400, "invalid_request_error", "Invalid JSON Schema syntax.")
            return None

        return schema

    def _chat_non_streaming_response(
        self, model_id: str, n: int, max_tokens: int, structured_schema: dict[str, Any] | None
    ) -> dict[str, Any]:
        now = int(time.time())
        response = {
            "id": f"chatcmpl-{uuid.uuid4().hex}",
            "object": "chat.completion",
            "created": now,
            "model": model_id,
            "choices": [],
        }

        structured_content: str | None = None
        if structured_schema is not None:
            structured_content = self._generate_structured_text(structured_schema)
            if structured_content is None:
                self._send_error_json(500, "server_error", "Failed to generate structured output.")
                return {}

        for i in range(n):
            if max_tokens == 0:
                content = ""
                finish_reason = "length"
            else:
                content = structured_content if structured_content is not None else f"fake-response-{i}"
                finish_reason = "stop"
            response["choices"].append(
                {
                    "index": i,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": finish_reason,
                }
            )

        return response

    def _completions_non_streaming_response(
        self, model_id: str, n: int, max_tokens: int, structured_schema: dict[str, Any] | None
    ) -> dict[str, Any]:
        now = int(time.time())
        response = {
            "id": f"cmpl-{uuid.uuid4().hex}",
            "object": "text_completion",
            "created": now,
            "model": model_id,
            "choices": [],
        }

        structured_text: str | None = None
        if structured_schema is not None:
            structured_text = self._generate_structured_text(structured_schema)
            if structured_text is None:
                self._send_error_json(500, "server_error", "Failed to generate structured output.")
                return {}

        for i in range(n):
            if max_tokens == 0:
                text = ""
                finish_reason = "length"
            else:
                text = structured_text if structured_text is not None else f"fake-text-{i}"
                finish_reason = "stop"
            response["choices"].append({"index": i, "text": text, "finish_reason": finish_reason})

        return response

    def _chat_stream_events(
        self, model_id: str, n: int, max_tokens: int, structured_schema: dict[str, Any] | None
    ) -> list[str]:
        stream_id = f"chatcmpl-{uuid.uuid4().hex}"
        chunks: list[dict[str, Any]] = []

        structured_content: str | None = None
        if structured_schema is not None:
            structured_content = self._generate_structured_text(structured_schema)
            if structured_content is None:
                error = _error_payload("server_error", "Failed to generate structured output.")
                return [_json_dumps(error)]

        if max_tokens == 0:
            choices = [{"index": i, "delta": {}, "finish_reason": "length"} for i in range(n)]
            chunks.append(
                {
                    "id": stream_id,
                    "object": "chat.completion.chunk",
                    "model": model_id,
                    "choices": choices,
                }
            )
        else:
            delta_choices = [
                {
                    "index": i,
                    "delta": {
                        "role": "assistant",
                        "content": structured_content if structured_content is not None else f"chunk-{i}",
                    },
                    "finish_reason": None,
                }
                for i in range(n)
            ]
            final_choices = [{"index": i, "delta": {}, "finish_reason": "stop"} for i in range(n)]
            chunks.append(
                {
                    "id": stream_id,
                    "object": "chat.completion.chunk",
                    "model": model_id,
                    "choices": delta_choices,
                }
            )
            chunks.append(
                {
                    "id": stream_id,
                    "object": "chat.completion.chunk",
                    "model": model_id,
                    "choices": final_choices,
                }
            )

        events = [_json_dumps(chunk) for chunk in chunks]
        if not (len(events) == 1 and events[0].startswith("{\"error\"")):
            events.append("[DONE]")
        return events

    def _completions_stream_events(
        self, model_id: str, n: int, max_tokens: int, structured_schema: dict[str, Any] | None
    ) -> list[str]:
        stream_id = f"cmpl-{uuid.uuid4().hex}"
        chunks: list[dict[str, Any]] = []

        structured_text: str | None = None
        if structured_schema is not None:
            structured_text = self._generate_structured_text(structured_schema)
            if structured_text is None:
                error = _error_payload("server_error", "Failed to generate structured output.")
                return [_json_dumps(error)]

        if max_tokens == 0:
            choices = [{"index": i, "text": "", "finish_reason": "length"} for i in range(n)]
            chunks.append(
                {
                    "id": stream_id,
                    "object": "text_completion.chunk",
                    "model": model_id,
                    "choices": choices,
                }
            )
        else:
            delta_choices = [
                {
                    "index": i,
                    "text": structured_text if structured_text is not None else f"chunk-{i}",
                    "finish_reason": None,
                }
                for i in range(n)
            ]
            final_choices = [{"index": i, "text": "", "finish_reason": "stop"} for i in range(n)]
            chunks.append(
                {
                    "id": stream_id,
                    "object": "text_completion.chunk",
                    "model": model_id,
                    "choices": delta_choices,
                }
            )
            chunks.append(
                {
                    "id": stream_id,
                    "object": "text_completion.chunk",
                    "model": model_id,
                    "choices": final_choices,
                }
            )

        events = [_json_dumps(chunk) for chunk in chunks]
        if not (len(events) == 1 and events[0].startswith("{\"error\"")):
            events.append("[DONE]")
        return events

    def _generate_structured_text(self, schema: dict[str, Any]) -> str | None:
        try:
            value = self._generate_value_for_schema(schema)
            text = _json_dumps(value)
        except Exception:
            return None

        try:
            from jsonschema import validate
        except Exception:
            return None

        try:
            validate(value, schema)
        except Exception:
            return None

        return text

    def _generate_value_for_schema(self, schema: dict[str, Any]) -> Any:
        if not isinstance(schema, dict):
            return None

        if "const" in schema:
            return schema["const"]
        if "enum" in schema and isinstance(schema["enum"], list) and schema["enum"]:
            return schema["enum"][0]

        schema_type = schema.get("type")
        if isinstance(schema_type, list) and schema_type:
            schema_type = schema_type[0]

        if schema_type == "object":
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            obj: dict[str, Any] = {}
            for name in required:
                prop_schema = properties.get(name, {})
                obj[name] = self._generate_value_for_schema(prop_schema)
            return obj

        if schema_type == "array":
            items_schema = schema.get("items", {})
            min_items = schema.get("minItems", 0)
            count = min_items if isinstance(min_items, int) and min_items > 0 else 0
            return [self._generate_value_for_schema(items_schema) for _ in range(count)]

        if schema_type == "string":
            return ""
        if schema_type == "integer":
            return 0
        if schema_type == "number":
            return 0
        if schema_type == "boolean":
            return True
        if schema_type == "null":
            return None

        # Fallback for unknown or unspecified types.
        return {}

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = _json_dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_sse(self, events: list[str]) -> None:
        body = "".join(f"data: {event}\n\n" for event in events).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, error_type: str, message: str) -> None:
        payload = _error_payload(error_type, message)
        self._send_json(status, payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="MockLSA server (Core v0.1 test fixture).")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--model", default=DEFAULT_MODEL_ID, help="Model id exposed by /v1/models")
    parser.add_argument(
        "--structured",
        action="store_true",
        help="Enable the structured:v0.1 module (for conformance testing).",
    )
    parser.add_argument(
        "--structured-metadata",
        action="store_true",
        help="Publish structured module metadata in capabilities.extensions.",
    )
    args = parser.parse_args()

    if args.structured:
        try:
            import jsonschema  # noqa: F401
        except Exception as exc:
            raise SystemExit(f"jsonschema is required for --structured: {exc}") from exc
    if args.structured_metadata and not args.structured:
        raise SystemExit("--structured-metadata requires --structured")

    server = ThreadingHTTPServer((args.host, args.port), MockLSAHandler)
    server.model_id = args.model
    server.structured_enabled = bool(args.structured)
    server.structured_metadata = bool(args.structured_metadata)
    print(f"MockLSA server listening on http://{args.host}:{args.port} (model: {args.model})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
