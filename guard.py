"""Bridge mitmproxy request headers to the native Blood policy."""
import ctypes as c
from pathlib import Path
import sys

from mitmproxy import http

LIBRARY = {"darwin": "policy.dylib", "win32": "policy.dll"}.get(sys.platform, "policy.so")
policy = c.CDLL(str(Path(__file__).resolve().with_name(LIBRARY)))
policy.finchless_block.argtypes = [c.c_char_p, c.c_size_t, c.c_char_p, c.c_size_t]
policy.finchless_block.restype = c.c_uint8
policy.blood_last_trap_code.argtypes = []
policy.blood_last_trap_code.restype = c.c_int32


def requestheaders(flow: http.HTTPFlow) -> None:
    req = flow.request
    if req.scheme != "https" or req.port != 443:
        return
    host = req.pretty_host.encode()
    target = req.path.encode(errors="surrogateescape")
    block = policy.finchless_block(host, len(host), target, len(target))
    if policy.blood_last_trap_code():
        flow.response = http.Response.make(503, b"Finchless policy unavailable")
    elif block:
        flow.response = http.Response.make(
            403, b"Blocked locally by Finchless", {"Cache-Control": "no-store"}
        )


def responseheaders(flow: http.HTTPFlow) -> None:
    # Preserve streaming responses for chats.
    if flow.response and flow.response.raw_content is None:
        flow.response.stream = True
