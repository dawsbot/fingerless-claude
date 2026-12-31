"""Offline HTTPS integration test. No OS trust changes or Claude account."""
import http.client
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import time

from run import options

CLAUDE, SIFT = "claude.ai", "s-cdn.anthropic.com"
CASES = [
    (CLAUDE, "/", 204),
    (CLAUDE, "/api/account", 204),
    (CLAUDE, "/api/organizations/test/device_check_token", 403),
    (CLAUDE, "/api/organizations/test/device_check_token?x=1", 403),
    (CLAUDE, "/api/organizations/test/device_check_token/", 403),
    (CLAUDE, "/api/organizations/test/chat_conversations", 204),
    (CLAUDE, "/api/organizations/test/device_check_token_extra", 204),
    (CLAUDE, "/other?url=/api/organizations/test/device_check_token", 204),
    (SIFT, "/js/s-122.js", 403),
    (SIFT, "/images/123456.gif?bk=test&ui=test", 403),
]


def check():
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        state = Path(tmp)
        from identity import issue
        issue(state)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        stub = state / "stub.py"
        stub.write_text("""from mitmproxy import http
def requestheaders(flow):
    if flow.response is None:
        flow.response = http.Response.make(204, b"")
""")
        args = options(state, f"regular@127.0.0.1:{port}") + ["-s", str(stub)]
        proc = subprocess.Popen([sys.executable, "-c",
            "from mitmproxy.tools.main import mitmdump; mitmdump()", *args])
        try:
            for _ in range(200):
                if proc.poll() is not None:
                    raise RuntimeError("Proxy exited during startup")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            ctx = ssl.create_default_context(cafile=str(state / "fingerless-claude.crt"))
            for host, path, expected in CASES:
                conn = http.client.HTTPSConnection("127.0.0.1", port, context=ctx, timeout=5)
                conn.set_tunnel(host, 443)
                if path in ("/", "/api/account"):
                    conn.request("GET", path)
                else:
                    conn.request("POST", path, b"synthetic")
                response = conn.getresponse()
                body = response.read()
                conn.close()
                if response.status != expected or (expected == 403 and b"Fingerless Claude" not in body):
                    raise RuntimeError((host, path, response.status, body[:60]))
            print(sys.platform, len(CASES), "HTTPS cases passed")
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    os.umask(0o077)
    check()
