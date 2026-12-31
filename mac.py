"""Install the macOS agent independently of the source checkout."""
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from run import HERE, HOME, NAMES, STATE

LABEL = "io.github.dawsbot.fingerless-claude"
LEGACY = "io.github.dawsbot.finchless"
AGENTS = HOME / "Library/LaunchAgents"
DOMAIN = f"gui/{os.getuid()}"
CERT = STATE / "fingerless-claude.crt"
OLD_CERT = STATE.parent / "Finchless/finchless.crt"


def plist(label):
    return AGENTS / (label + ".plist")


def loaded(label):
    return subprocess.run(["launchctl", "print", DOMAIN + "/" + label],
                          capture_output=True).returncode == 0


def unload(label):
    if loaded(label):
        subprocess.run(["launchctl", "bootout", DOMAIN + "/" + label], check=True)


def bootstrap(label):
    subprocess.run(["launchctl", "bootstrap", DOMAIN, str(plist(label))], check=True)


def prepare():
    # Keep the base interpreter here too. A venv alone links to an external Python.
    env = dict(os.environ, UV_PYTHON_INSTALL_DIR=str(STATE / "python"))
    subprocess.run(["uv", "python", "install", "--no-bin", "3.12"], env=env, check=True)
    runtime = Path(tempfile.mkdtemp(prefix="runtime-", dir=STATE))
    python = runtime / "bin/python"
    try:
        subprocess.run(["uv", "venv", "--managed-python", "--python", "3.12", runtime],
                       env=env, check=True)
        subprocess.run(["uv", "pip", "install", "--link-mode", "copy", "--python",
                        str(python), "mitmproxy==12.3.2"], check=True)
        for name in ("guard.py", "run.py", "mac.py", "identity.py"):
            shutil.copyfile(HERE / name, runtime / name)
        subprocess.run([str(python), "-c", "import guard, mitmproxy.tools.main"],
                       cwd=runtime, check=True)
    except BaseException:
        shutil.rmtree(runtime)
        raise
    return python


def activate(python):
    agent = plist(LABEL)
    agent.parent.mkdir(exist_ok=True, parents=True)
    previous = agent.read_bytes() if agent.exists() else None
    active = [label for label in (LEGACY, LABEL) if loaded(label)]
    for label in active:
        if not plist(label).exists():
            raise RuntimeError(f"Cannot restore {label} without its plist")
    config = dict(Label=LABEL, RunAtLoad=True, KeepAlive=True, ThrottleInterval=30,
                  ProgramArguments=[str(python), str(python.parent.parent / "run.py"), "desktop"],
                  StandardOutPath="/dev/null", StandardErrorPath="/dev/null")
    try:
        for label in active:
            unload(label)
        agent.write_bytes(plistlib.dumps(config))
        bootstrap(LABEL)
        time.sleep(2)
        jobs = subprocess.check_output(["launchctl", "list"], text=True).splitlines()
        if not any(row.split()[-1] == LABEL and row.split()[0].isdigit() for row in jobs):
            raise RuntimeError("Agent exited during startup")
    except BaseException:
        unload(LABEL)
        if previous is None:
            agent.unlink(missing_ok=True)
        else:
            agent.write_bytes(previous)
        for label in active:
            if not loaded(label):
                bootstrap(label)
        raise
    if previous:
        old = Path(plistlib.loads(previous)["ProgramArguments"][0]).parent.parent
        if old.parent == STATE and old.name.startswith("runtime-") and old != python.parent.parent:
            shutil.rmtree(old, ignore_errors=True)


def security(*args):
    subprocess.run(["security", *args], check=True)


def retire_legacy():
    if OLD_CERT.exists():
        security("remove-trusted-cert", str(OLD_CERT))
        OLD_CERT.rename(OLD_CERT.with_suffix(".revoked"))
        print("Legacy trust revoked. You can now delete", OLD_CERT.parent)
    plist(LEGACY).unlink(missing_ok=True)


def install():
    from cryptography import x509
    from identity import issue
    fresh = not CERT.exists()
    issue(STATE)
    cert = x509.load_pem_x509_certificate((STATE / "claude.pem").read_bytes())
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    if not set(NAMES).issubset(san.get_values_for_type(x509.DNSName)):
        sys.exit("Old certificate lacks required domains. Run mac.py remove, move the "
                 "printed state directory aside, then install again.")
    python = prepare()
    try:
        security("add-trusted-cert", "-r", "trustRoot", "-p", "ssl",
                 "-k", str(HOME / "Library/Keychains/login.keychain-db"), str(CERT))
        try:
            activate(python)
        except BaseException:
            if fresh:
                security("remove-trusted-cert", str(CERT))
            raise
    except BaseException:
        shutil.rmtree(python.parent.parent, ignore_errors=True)
        raise
    retire_legacy()
    print(f'Remove with: "{python}" "{python.parent.parent / "mac.py"}" remove')


def remove():
    unload(LEGACY)
    retire_legacy()
    unload(LABEL)
    if CERT.exists():
        security("remove-trusted-cert", str(CERT))
        print("Trust revoked. You can now delete", STATE)
    plist(LABEL).unlink(missing_ok=True)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["install"]:
        install()
    elif sys.argv[1:] == ["remove"]:
        remove()
    else:
        sys.exit("Usage: mac.py install | remove")
