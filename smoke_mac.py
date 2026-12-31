"""macOS integration test with temporary launchd jobs and no Keychain changes."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
from unittest.mock import patch

import mac


def check(base, security):
    state = base / "Fingerless Claude"
    checkout = base / "checkout"
    checkout.mkdir()
    for name in ("mac.py", "identity.py", "guard.py", "run.py", "smoke.py"):
        shutil.copyfile(mac.HERE / name, checkout / name)
    suffix = f".test{os.getpid()}"
    with patch.multiple(mac, STATE=state, HERE=checkout, AGENTS=base / "LaunchAgents",
                        LABEL=mac.LABEL + suffix, LEGACY=mac.LEGACY + suffix,
                        CERT=state / "fingerless-claude.crt", OLD_CERT=base / "finchless.crt"):
        mac.AGENTS.mkdir()
        mac.OLD_CERT.touch()
        legacy = mac.plist(mac.LEGACY)
        legacy.write_bytes(plistlib.dumps(dict(Label=mac.LEGACY, RunAtLoad=True,
                                               ProgramArguments=["/bin/sleep", "120"])))
        try:
            mac.bootstrap(mac.LEGACY)
            # Never run local capture. Exercise launchd failure and recovery first.
            (checkout / "run.py").write_text("raise SystemExit(1)")
            try:
                mac.install()
            except RuntimeError as error:
                assert "exited during startup" in str(error)
            else:
                raise AssertionError("Dead agent accepted")
            assert mac.loaded(mac.LEGACY) and not mac.loaded(mac.LABEL)
            assert mac.OLD_CERT.exists() and not mac.plist(mac.LABEL).exists()
            security.assert_called_with("remove-trusted-cert", str(mac.CERT))

            (checkout / "run.py").write_text("import time; time.sleep(120)")
            mac.install()
            assert mac.loaded(mac.LABEL) and not mac.loaded(mac.LEGACY)
            assert not legacy.exists() and not mac.OLD_CERT.exists()
            security.assert_called_with("remove-trusted-cert", str(mac.OLD_CERT))

            def installed_python():
                args = plistlib.loads(mac.plist(mac.LABEL).read_bytes())["ProgramArguments"]
                return Path(args[0])

            first = installed_python()
            mac.install()
            python = installed_python()
            assert python != first and not first.exists()
            assert mac.loaded(mac.LABEL) and not mac.loaded(mac.LEGACY)
            assert python.resolve().is_relative_to(state.resolve())
            runtime = python.parent.parent
            shutil.copyfile(Path(__file__).with_name("run.py"), runtime / "run.py")
            shutil.copyfile(checkout / "smoke.py", runtime / "smoke.py")
            shutil.rmtree(checkout)
            subprocess.run([python, "smoke.py"], cwd=runtime, check=True)
            mac.remove()
            assert not mac.loaded(mac.LABEL) and not mac.plist(mac.LABEL).exists()
            security.assert_called_with("remove-trusted-cert", str(mac.CERT))
        finally:
            mac.unload(mac.LABEL)
            mac.unload(mac.LEGACY)


if __name__ == "__main__":
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp, patch.object(mac, "security") as security:
        check(Path(tmp), security)
    print("macOS rollback, migration, checkout removal and uninstall passed")
