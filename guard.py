"""Fingerless Claude: answer device checks and Sift locally, before forwarding."""
import re
from urllib.parse import unquote
from mitmproxy import http

ROUTE = re.compile(r"/api/organizations/[^/]+/device_check_token/?")


def requestheaders(flow: http.HTTPFlow) -> None:
    req = flow.request
    path = unquote(req.path.partition("?")[0])
    host = req.pretty_host.lower()
    if req.scheme == "https" and req.port == 443 and (
            host == "s-cdn.anthropic.com"  # Sift script and beacons
            or (host == "claude.ai" and ROUTE.fullmatch(path))):
        flow.response = http.Response.make(
            403, b"Blocked locally by Fingerless Claude", {"Cache-Control": "no-store"}
        )


def responseheaders(flow: http.HTTPFlow) -> None:
    # Preserve streaming responses for chats.
    if flow.response and flow.response.raw_content is None:
        flow.response.stream = True
