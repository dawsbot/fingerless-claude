"""Install a per-user launch agent or remove it and revoke its trust."""
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from run import HERE, HOME, STATE, init

LABEL = "io.github.dawsbot.finchless"
AGENT = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
DOMAIN = f"gui/{os.getuid()}"
CERT = STATE / "finchless.crt"


def stop():
    if AGENT.exists():
        if subprocess.run(["launchctl", "print", DOMAIN + "/" + LABEL],
                          capture_output=True).returncode == 0:
            subprocess.run(["launchctl", "bootout", DOMAIN, str(AGENT)], check=True)
        AGENT.unlink()


def install():
    if not (HERE / "policy.dylib").is_file():
        sys.exit("Build policy.dylib first.")
    init()
    subprocess.run(["security", "add-trusted-cert", "-r", "trustRoot", "-p", "ssl",
                    "-k", str(HOME / "Library/Keychains/login.keychain-db"),
                    str(CERT)], check=True)
    stop()
    for name in ("guard.py", "run.py", "policy.dylib"):
        shutil.copyfile(HERE / name, STATE / name)
    AGENT.parent.mkdir(exist_ok=True, parents=True)
    config = dict(Label=LABEL, RunAtLoad=True, KeepAlive=True, ThrottleInterval=30,
                  ProgramArguments=[sys.executable, str(STATE / "run.py"), "desktop"],
                  StandardOutPath="/dev/null", StandardErrorPath="/dev/null")
    AGENT.write_bytes(plistlib.dumps(config))
    subprocess.run(["launchctl", "bootstrap", DOMAIN, str(AGENT)], check=True)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["install"]:
        install()
    elif sys.argv[1:] == ["remove"]:
        stop()
        subprocess.run(["security", "remove-trusted-cert", str(CERT)], check=True)
        print("Trust revoked. You can now delete", STATE)
    else:
        sys.exit("Usage: mac.py install | remove")
