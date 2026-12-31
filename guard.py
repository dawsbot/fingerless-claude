"""Fingerless Claude: short-circuit the known device-check route before forwarding."""
import re
from urllib.parse import unquote
from mitmproxy import http

ROUTE = re.compile(r"/api/organizations/[^/]+/device_check_token/?")


def requestheaders(flow: http.HTTPFlow) -> None:
    req = flow.request
    path = unquote(req.path.partition("?")[0])
    if (req.scheme == "https" and req.pretty_host.lower() == "claude.ai"
            and req.port == 443 and ROUTE.fullmatch(path)):
        flow.response = http.Response.make(
            403, b"Blocked locally by Fingerless Claude", {"Cache-Control": "no-store"}
        )


def responseheaders(flow: http.HTTPFlow) -> None:
    # Preserve streaming responses for chats.
    if flow.response and flow.response.raw_content is None:
        flow.response.stream = True
