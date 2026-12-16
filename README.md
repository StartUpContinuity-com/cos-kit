# COS Kit 2.42.0 — free open beta

**COS Kit gives your AI coding harnesses a shared, persistent strategy brain.** One local install serves DeepSeek, OpenCode, Claude Code, Codex and Gemini CLI through a single stable launcher: the same business records, the same portable skills, the same capability controls — no matter which harness you are talking to.

> **Status: free open beta, unsigned-account-free and signature-verified.** The code is hash-locked and Ed25519-signed by the publisher key shipped in this repository; the installer refuses anything that does not match. This is *not* an enterprise-certified release — see [Honest status](#honest-status) for exactly what is and is not proven.

## What it does

- **One persistent home** (`~/.local/cos-kit`): SQLite business records, content-addressed portable skills, immutable versioned releases, encrypted credential vault.
- **Five interchangeable hosts, one truth.** Each harness only receives a tiny discovery stub pointing at the stable launcher. Canonical skill content is never copied into host caches, so nothing drifts.
- **Strategy execution loop (OGSM/GOD):** workspaces → objectives → goals/strategies → six-criterion weighted ranking → idempotent cascade → metrics → monitor findings → human decisions. Ranking is a decision aid, never an approval engine.
- **Business document template library:** 20 reviewed templates (business case, project charter, RAID log, risk register, OGSM one-pager, QBR, McKinsey-style storyline deck, decision record and more) ship as Portable Markdown (`.pmd`) files inside the `cos-templates` skill, so every attached harness produces consistent, evidence-backed documents from the same structures. The PMD 0.1 draft specification is vendored (MIT) for offline reference. `cos-consulting` adds the McKinsey-style methodology; `cos-brand` optionally captures your brand from a website link, CSS file or example document (consent-gated, offline after one approved fetch) and restyles documents with WCAG contrast guardrails.
- **Protected capability registry:** 17 append-only capability identities. Disable what you do not want; nothing is ever silently removed, and updates cannot delete protected capabilities.
- **Fail-safe lifecycle:** atomic activation, hash-verified packages, signature checks, snapshot-before-change, anti-rollback sequence numbers, customer data preserved across every update and repair.

## Requirements

- Linux (tested on Python 3.10+; CI evidence generated on 3.13/3.14). Native Windows is not supported by this POSIX installer; macOS/WSL are not qualified.
- Core walkthrough and the read-only plan need only the standard library. **A signed install additionally needs `cryptography`** (Ed25519 verification — the installer reports clearly if it is missing; e.g. `python3 -m pip install --user cryptography`). The full test suite additionally uses `python-docx`, `python-pptx`, `openpyxl`.
- The optional container tool runtime needs rootless Podman and is qualification-gated (see `docs/TOOL-RUNTIME.md`).

## Quickstart

**1. Try it without touching your machine's configuration** (creates a synthetic temporary home; no network, no containers, no host changes):

```bash
git clone https://github.com/StartUpContinuity-com/cos-kit.git
cd cos-kit
python3 tools/test_drive.py
```

**2. See what an install would do** (plan writes nothing):

```bash
python3 install.py plan --harness all
```

**3. Install and self-setup** (replaces `all` with `deepseek`, `opencode`, `claude`, `codex` or `gemini` to attach one host at a time):

```bash
python3 setup.py --harness all --profile light --public-key cos-kit-public.pem
COS="$HOME/.local/cos-kit/bin/cos-kit.py"
python3 "$COS" status
python3 "$COS" kit doctor
python3 "$COS" capability list
```

Setup **checks your machine first** (nothing written yet): it reports CLI harness binaries on your PATH and installed harness desktop apps (OpenCode, ChatGPT, Claude, Codex, DeepSeek, Gemini — desktop apps are reported for awareness and receive no managed stubs). It then installs the signed package, attaches the harnesses, configures the tool runtime, and tells you exactly how to request a consent-gated Podman install (`--install-podman`) if you want the optional container runtime.

Restart your harness afterwards and ask it to load the `cos-start` skill. **Use synthetic/non-sensitive data only in this beta.**

## Verifying the release

The installer enforces integrity itself: it recomputes every payload hash, checks the installer digest, verifies the Ed25519 signature in `release.sig` against `cos-kit-public.pem`, and refuses unsigned packages unless `--development-unsigned` is passed explicitly (never do this with real data). Signature verification is only as trustworthy as how you obtained this repository — clone it over HTTPS from the official GitHub organisation, or verify the release archive checksum through a second channel.

## Honest status

This is a genuinely working local kit: the full automated suite (65 tests) and a synthetic end-to-end walkthrough pass, and every install on your machine is hash- and signature-verified. What is **not** yet proven is deliberately documented rather than claimed:

| Area | Status |
|---|---|
| Business core, skills, lifecycle, signed updates | Working; 73/73 automated tests pass (`docs/FINAL-REVIEW-R2.42.md`, `VALIDATION.txt`) |
| Real harness discovery/invocation | Stub-level adapters only; live five-host qualification is an open release gate |
| Container tool runtime (22 services) | Definitions + typed gateway shipped; **no image is qualified** — the shipped image lock is intentionally empty and nothing starts until you supply a reviewed, digest-pinned lock (`docs/TOOL-RUNTIME.md`) |
| Credentials | Local scrypt/AES-GCM vault + one-use purpose-bound leases work locally; provider OAuth/refresh is not implemented |
| Security boundaries | Single-OS-user local install — not a sandbox against other code run as the same user |
| Enterprise features | No multi-user ACLs, no schedulers, no external connectors |

The complete mandatory production gates are listed in `docs/RELEASE-GATES-R2.20.md` and `docs/RELEASE-GATES-R2.30.md`. Treat this beta as a powerful local prototype for evaluation with synthetic data — not as certified enterprise software.

## Documentation

- `docs/ARCHITECTURE.md` — data-plane layout, update invariants, what production adds
- `release/core/GUIDE.md` — the operator/agent guide: every record type and command
- `docs/SKILLS.md` — portable skill lifecycle and review discipline
- `docs/TOOL-RUNTIME.md` — container runtime, image qualification, recovery
- `docs/CREDENTIALS.md` — vault, leases, threat boundaries
- `docs/MEMORY-RESEARCH-R2.30.md` — local memory registry and bounded forecast experiments
- `docs/FINAL-REVIEW-R2.40.md` — requirement-to-evidence crosswalk for the R2.40 base
- `docs/FINAL-REVIEW-R2.42.md` — release notes and crosswalk for the 2.42.0 template library
- `VALIDATION.txt` — exact evidence for this published build

## Licence

Apache-2.0 — free of charge, no accounts, no telemetry, no network calls from the core. See `LICENSE` and `NOTICE`.
