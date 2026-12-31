"""Run with the Python interpreter that has mitmproxy installed."""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
STATE = (HOME / "Library/Application Support/Fingerless Claude" if sys.platform == "darwin"
         else HOME / ".fingerless-claude")
# s-cdn.anthropic.com serves Sift's fingerprinting script and receives its beacons.
NAMES = ("claude.ai", "s-cdn.anthropic.com")
HOST = "^(" + "|".join(map(re.escape, NAMES)) + "):443$"


def options(state, mode):
    return ["--mode", mode, "--allow-hosts", HOST,
            *[arg for name in NAMES for arg in ("--certs", f"{name}={state / 'claude.pem'}")],
            "--set", f"confdir={state / 'untrusted'}", "--set", "flow_detail=0",
            "--set", "termlog_verbosity=error", "--set", "connection_strategy=lazy",
            "--set", "upstream_cert=false", "--set", "stream_large_bodies=1m",
            "-s", str(HERE / "guard.py")]


def init():
    from identity import issue
    print(issue(STATE))


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["init"]:
        init()
    elif sys.argv[1:] in (["desktop"], ["proxy"]):
        from mitmproxy.tools.main import mitmdump
        if not (STATE / "claude.pem").exists():
            sys.exit("Run run.py init first.")
        mode = "local:Claude" if sys.argv[1] == "desktop" else "regular@127.0.0.1:28765"
        mitmdump(options(STATE, mode))
    else:
        sys.exit("Usage: run.py init | desktop | proxy")
