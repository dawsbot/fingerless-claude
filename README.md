# Finchless

**You asked Claude to write code. Why did it need to know if your disk was encrypted?**

Anthropic shipped a hidden device check called **Umber Finch** in Claude Desktop. [Critics called it spyware](https://www.axios.com/2026/12/29/anthropic-backlash-claude-secret-tracking-tool). [Anthropic says](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude) it collected hashed hardware identifiers, antivirus status, disk encryption status and VPN use to fight account resale. The test ran on fewer than 10% of personal Desktop accounts from December 15 to 27, 2026. Anthropic turned it off.

**Finchless gives the known device-check request a local 403 if it returns.** [Read the rule](guard.py) · [Try it offline](#try-it-offline) · [See the limits](#limits)

```text
POST  /api/organizations/…/device_check_token    →  403  Blocked locally by Finchless
POST  /api/organizations/…/chat_conversations    →  pass through
```

## What researchers found

[![WildVariable01 reports 153 system queries and 136 report fields in an offline Windows test.](posts/WildVariable01.png)](https://x.com/WildVariable01/status/2137028909870858703)
[![Addy Osmani says the test was switched off and did not read chats.](posts/addyosmani.png)](https://x.com/addyosmani/status/2137276318526148657)

Then researchers found a second check, **Glistening Summit**, using the same route. [A Windows build comparison](https://sysnote.net/news/claude-desktop-20-10192-1-drops-glistening-summit-a-browser-device-signal-check) found it in 20.3155.2 and absent from 20.10192.1. Finding code on disk doesn't establish that it ran.

[![gocacheme found Glistening Summit on a Mac but could not confirm it was sending data.](posts/gocacheme.png)](https://x.com/gocacheme/status/2138095993614954539)

*Click each excerpt for the original post on X.*

## Try it offline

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
