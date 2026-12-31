# 🧤 Fingerless Claude

### Claude writes your code. It doesn't need your fingerprints. 🚫🫆

You asked for a bug fix. 🐛 Claude Desktop asked whether your **disk is encrypted**, what **antivirus** you run, and whether you're on a **VPN**. 🕵️

That was **Umber Finch**, a hidden device check Anthropic shipped in Claude Desktop. 😬 [Critics called it spyware](https://www.axios.com/2026/12/29/anthropic-backlash-claude-secret-tracking-tool). [Anthropic says](https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude) it collected hashed hardware IDs, antivirus status, disk encryption status and VPN use to catch account resellers. It ran on fewer than 10% of personal Desktop accounts from **December 15 to 27, 2026**, then they turned it off. 🔌

**Then people found more.** 👀

## 🔥 Fingerless Claude slams the door

If the known device-check request ever comes back, it gets a **local 403** and never leaves your machine. 💥 Your chats pass through untouched.

```text
POST  /api/organizations/…/device_check_token    →  ⛔ 403  Blocked locally by Fingerless Claude
POST  /api/organizations/…/chat_conversations    →  ✅ pass through
```

👉 [Read the rule (22 lines)](guard.py) · 🧪 [Try it offline](#-try-it-in-60-seconds) · ⚠️ [Know the limits](#-limits-no-bs)

## 📣 What people are saying

> **🧑‍💻 [@itsohqay](https://x.com/itsohqay/status/2138144755855065482)** · Dec 30, 2026 · 117K views
>
> ⚠️Please take a moment to have your agents check your mac for Anthropic's spyware.
>
> Umber Finch, Sift, and Glistening Summit.
>
> My agents found evidence of all three. one is even confirmed to have transmitted fingerprints without my authorization, which came AFTER they "removed" and "apologized" for the previous spyware.
>
> I'm appalled by Anthropic's behaviour and they have lost a great deal of my trust.
>
> I'm a 'Verified Ultra user', part of their Cyber Verification Program, and they STILL ran these "tests" on my account.
>
> Do not assume you weren't affected‼️

> **🔬 [@WildVariable01](https://x.com/WildVariable01/status/2137028909870858703)** · Dec 27, 2026 · 5.2M views
>
> Claude Desktop 内置了一个名为 Umber Finch 的设备检查模块。 在 Windows 版离线测试中，该模块执行了 153 次系统查询，生成了包含 136 个字段的报告。
>
> *Translation: Claude Desktop has a built-in device check module called Umber Finch. In an offline test of the Windows build, it ran 153 system queries and produced a report with 136 fields.*

> **🤬 [@gocacheme](https://x.com/gocacheme/status/2138095993614954539)** · Dec 30, 2026
>
> F\*ck. Anthropic just removed Umber Finch, and developers have already found two more device fingerprinting systems in Claude Desktop, Sift and Glistening Summit.
>
> […]
>
> I also found Glistening Summit code on my Mac, but I couldn't confirm whether it's still sending data.
>
> How many device fingerprinting systems has Anthropic crammed into Claude?

> **🏢 [@addyosmani](https://x.com/addyosmani/status/2137276318526148657)** · Dec 27, 2026 · Anthropic's side
>
> This was a test on some Claude Desktop accounts to help us catch account farms and people who resell access to Claude, which is against our policy.
>
> It didn't read your chats and we've turned off the test.

🔎 **Glistening Summit** hits the same device-check route Umber Finch used. [A Windows build comparison](https://sysnote.net/news/claude-desktop-20-10192-1-drops-glistening-summit-a-browser-device-signal-check) found it in 20.3155.2 and gone from 20.10192.1. Code on disk doesn't prove it ran, but if it calls that route, **it eats a 403 too.** 🍽️

## 🧪 Try it in 60 seconds

No login. No certificate trust. No system changes. Just synthetic HTTPS requests against a local stand-in for Claude. Install [uv](https://docs.astral.sh/uv/), then on macOS, Linux or Windows:

```sh
git clone https://github.com/dawsbot/fingerless-claude.git
cd fingerless-claude
uv venv --python 3.12
uv pip install mitmproxy==12.3.2
uv run --no-project python smoke.py
```

## ☢️ Read this before you turn it on

To see a URL path inside HTTPS, you have to decrypt the traffic. 🔓 A hosts file can only block a whole domain. So be clear-eyed:

- 🧠 **Fingerless Claude can read all proxied claude.ai traffic in memory**, chats and cookies included. Request logging and flow recording are **off**. Every other HTTPS host passes through without decryption.
- 🔑 [Setup](identity.py) creates a local CA, signs **one** certificate for `claude.ai`, then **throws away the CA signing key**. The saved site key can impersonate claude.ai on devices that trust this CA. **Keep it private.**
- ✅ Trust **only** `fingerless-claude.crt`. ❌ Never trust mitmproxy's separate fallback CA under `untrusted/`.

## 🍎 macOS · Claude Desktop

```sh
.venv/bin/python mac.py install
```

Approve the certificate and Mitmproxy Redirector prompts, then **fully quit and reopen Claude**. 🔁 A login agent uses [local capture](https://docs.mitmproxy.org/stable/concepts/modes/) for processes named `Claude`. Leave the checkout and its virtual environment where they are. Chrome isn't covered.

🧹 **Remove:** `.venv/bin/python mac.py remove` stops the agent and revokes trust. Then delete the printed state directory, and disable Mitmproxy Redirector in System Settings if nothing else uses it.

## 🪟 Windows · PowerShell

```powershell
.\.venv\Scripts\python.exe run.py init
.\.venv\Scripts\python.exe run.py proxy
```

## 🐧 Linux · Terminal

```sh
.venv/bin/python run.py init
.venv/bin/python run.py proxy
```

🦊 **Finish on Windows or Linux** in a dedicated Firefox profile:

1. Settings → Privacy & Security → Certificates → View Certificates → Authorities → import the printed `fingerless-claude.crt` and trust it for websites.
2. Network Settings → manual **HTTPS proxy** `127.0.0.1`, port `28765`.
3. Open claude.ai in that profile. Only that profile is covered.

🧹 **Remove:** restore the profile's old proxy settings, delete the Fingerless Claude authority, press Ctrl+C in the terminal, and delete `~/.fingerless-claude`.

## ✅ Receipts

| Environment | Verified December 30, 2026 |
| --- | --- |
| 🍎 macOS | Six HTTPS cases, Electron proxy request, native process capture with a synthetic helper, live public robots.txt pass-through |
| 🪟 Windows, physical PC | Six HTTPS cases and a local proxy 403 |
| 🐧 Linux, Docker with networking disabled | Six HTTPS cases and a local proxy 403 |

No signed-in sessions were used for testing. Browser setup on Windows and Linux hasn't been tested end to end.

## ⚠️ Limits (no BS)

- 🎯 It blocks **one exact route**: the organization device-check path on `https://claude.ai:443`, with or without a query string or trailing slash. It **can't** stop local collection, Sift, a renamed endpoint, or connections outside the filter.
- 💔 If Claude ever *requires* the device check, blocking it could lock you out. Local capture fails **open** if the agent stops. An explicit proxy leaves the browser **offline** if it stops.
- 📅 The site certificate lasts **365 days**. Remove the old trust and state, then redo setup before it expires. **Never click through a certificate warning.**

---

🧤 Independent project. Not affiliated with Anthropic.
