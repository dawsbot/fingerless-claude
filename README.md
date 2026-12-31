# Finchless

**Ask Claude a question. Give its device check a 403.**

Finchless is a tiny local HTTPS filter for one Claude device-check route. The blocking rule fits on [one screen](guard.py).

```text
POST  /api/organizations/…/device_check_token    →  403  Blocked locally by Finchless
POST  /api/organizations/…/chat_conversations    →  pass through
```

[Researchers found](https://sysnote.net/news/claude-desktop-20-10192-1-drops-glistening-summit-a-browser-device-signal-check) that Claude Desktop 20.3155.2 included a browser check called **Glistening Summit**. Its report function used the route above. The researchers found the module gone in Windows build 20.10192.1. Finchless blocks that route if it comes back.

**Try it without trusting a certificate.** Install [uv](https://docs.astral.sh/uv/), then run these commands on macOS, Linux or Windows.

```sh
git clone https://github.com/dawsbot/finchless.git
cd finchless
uv venv --python 3.12
uv pip install mitmproxy==12.3.2
uv run --no-project python smoke.py
```

The test uses synthetic HTTPS requests and a local stand-in for Claude. No login or system trust changes.

## Before you turn it on

A hosts file can block a whole domain. Seeing a path inside HTTPS requires decrypting traffic. **Finchless can read all proxied claude.ai traffic in memory**, including chats and cookies. Request logging and flow recording are off. Other HTTPS hosts pass through without decryption.

[Setup](identity.py) creates a local CA, signs one certificate for `claude.ai`, then discards the CA signing key. The saved site key can impersonate claude.ai on devices trusting this CA. Keep it private. Trust **only** `finchless.crt`. Never trust mitmproxy's separate fallback CA under `untrusted/`.

## macOS · Claude Desktop

```sh
.venv/bin/python mac.py install
```

Approve the certificate and Mitmproxy Redirector prompts, then fully quit and reopen Claude. The login agent uses [local capture](https://docs.mitmproxy.org/stable/concepts/modes/) for process names containing `Claude`. Keep the checkout and its virtual environment in place. Chrome is separate.

**Remove** with `.venv/bin/python mac.py remove`. This stops the agent and revokes trust. Delete the printed state directory afterwards. Disable Mitmproxy Redirector in System Settings if nothing else uses it.

## Windows · PowerShell

```powershell
.\.venv\Scripts\python.exe run.py init
.\.venv\Scripts\python.exe run.py proxy
```

## Linux · Terminal

```sh
.venv/bin/python run.py init
.venv/bin/python run.py proxy
```

**Finish on Windows or Linux** in a dedicated Firefox profile. Under Settings → Privacy & Security → Certificates → View Certificates → Authorities, import the printed `finchless.crt` and trust it for websites. Under Network Settings, set the manual **HTTPS proxy** to `127.0.0.1`, port `28765`. Open claude.ai in that profile. This covers the configured browser only.

**Remove** by restoring the profile's previous proxy settings, deleting the Finchless authority and pressing Ctrl+C in the terminal. Delete `~/.finchless` when finished.

## What the tests prove

| Environment | Verified December 30, 2026 |
| --- | --- |
| macOS | Six HTTPS cases, Electron proxy request, native process capture with a synthetic helper, live public robots.txt pass-through |
| Windows, physical PC | Six HTTPS cases and a local proxy 403 |
| Linux, Docker with networking disabled | Six HTTPS cases and a local proxy 403 |

No signed-in sessions were used for testing. Browser setup on Windows and Linux was not tested end to end.

## Limits

- The rule covers the exact organization route on `https://claude.ai:443`, including query strings and a trailing slash. It cannot prevent local collection, Sift, a renamed endpoint or connections outside the filter.
- A required device check could fail and interrupt access. Local capture can fail open if the agent stops. An explicit proxy can leave the browser offline if it stops.
- The site certificate lasts **365 days**. Remove the old trust and state, then repeat setup before expiry. Never bypass a certificate warning.

Independent project. No affiliation with Anthropic.
