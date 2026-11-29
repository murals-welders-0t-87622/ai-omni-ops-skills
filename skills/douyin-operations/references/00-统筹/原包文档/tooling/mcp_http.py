"""Bounded Streamable HTTP client. No retries, redirects, or credential logging."""
from __future__ import annotations

import json
import urllib.request
from urllib.parse import urlsplit
from typing import Any


class UpstreamError(Exception):
    """Transport/protocol failure; a write may already have happened."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class McpHttp:
    def __init__(self, url: str, headers: dict[str, str], timeout: int = 30):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")
        )) or parsed.username or parsed.password or parsed.fragment:
            raise UpstreamError("INVALID_ENDPOINT")
        self.url = url
        self.headers = dict(headers)
        self.timeout = timeout
        self.session = None
        self.version = "2025-03-26"
        self.sequence = 0
        self.opener = urllib.request.build_opener(NoRedirect)

    def rpc(self, method: str, params: dict, *, notification=False) -> Any:
        self.sequence += 1
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            message["id"] = self.sequence
        headers = {
            **self.headers, "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": self.version,
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(
            self.url, data=json.dumps(message, ensure_ascii=False).encode("utf-8"),
            headers=headers, method="POST",
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                self.session = response.headers.get("Mcp-Session-Id", self.session)
                if notification:
                    return None
                content_type = response.headers.get("Content-Type", "")
                if "text/event-stream" in content_type:
                    size, lines = 0, []
                    while True:
                        raw = response.readline(2_000_001)
                        size += len(raw)
                        if size > 2_000_000:
                            raise UpstreamError("RESPONSE_TOO_LARGE")
                        if not raw:
                            break
                        line = raw.decode("utf-8").rstrip("\r\n")
                        if line.startswith("data:"):
                            lines.append(line[5:].lstrip())
                        elif not line and lines:
                            value = json.loads("\n".join(lines))
                            lines = []
                            if isinstance(value, dict) and value.get("id") == self.sequence:
                                return self._result(value)
                    raise UpstreamError("MISSING_RESPONSE")
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise UpstreamError("RESPONSE_TOO_LARGE")
                value = json.loads(raw)
                if not isinstance(value, dict) or value.get("id") != self.sequence:
                    raise UpstreamError("RESPONSE_ID_MISMATCH")
                return self._result(value)
        except UpstreamError:
            raise
        except Exception:
            # URLs, response bodies and auth headers must never enter the ledger.
            raise UpstreamError("UPSTREAM_TRANSPORT_OR_PROTOCOL") from None

    @staticmethod
    def _result(value):
        if "error" in value or "result" not in value:
            raise UpstreamError("UPSTREAM_RPC_ERROR")
        return value["result"]

    def initialize(self):
        result = self.rpc("initialize", {
            "protocolVersion": self.version,
            "capabilities": {},
            "clientInfo": {"name": "douyin-topic-guard", "version": "0.1.0"},
        })
        version = result.get("protocolVersion") if isinstance(result, dict) else None
        if version not in ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"):
            raise UpstreamError("UNSUPPORTED_PROTOCOL")
        self.version = version
        self.rpc("notifications/initialized", {}, notification=True)

    def call(self, name: str, arguments: dict) -> dict:
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        if not isinstance(result, dict) or result.get("isError"):
            raise UpstreamError("UPSTREAM_TOOL_ERROR")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        texts = [part.get("text") for part in result.get("content", [])
                 if isinstance(part, dict) and part.get("type") == "text"]
        if len(texts) != 1 or not isinstance(texts[0], str):
            raise UpstreamError("UNSUPPORTED_TOOL_RESULT")
        try:
            body = json.loads(texts[0])
        except (ValueError, TypeError):
            raise UpstreamError("UNSUPPORTED_TOOL_RESULT") from None
        if not isinstance(body, dict):
            raise UpstreamError("UNSUPPORTED_TOOL_RESULT")
        return body
