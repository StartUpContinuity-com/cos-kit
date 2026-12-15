# COS Tool Runtime — R2.20 (private development release)

## Scope and deployment boundary
R2.20 extends the R1.10 code and R2.00 design; includes the protected capability registry, the selected tool catalogue (21 service records: 17 selected service groups, Kroki's three companions, and a trusted probe helper). Rootless **Linux local Podman** only for this candidate. macOS/WSL/Windows, actual Podman and image integration, real harness discovery, browser/OAuth and production Temporal are not qualified. No automatic `latest`, no privileged containers, no public service ports, no host socket passed into workloads. Other processes under the same OS identity may access local data; not a hard multi-user boundary.

## Installation (development only)
Requires Python 3 with reviewed cryptography for signed packages and vault; MCP SDK v1 optional; dependency lock must be supplied by publisher. From extracted package:
```
python3 setup.py --harness all --profile professional --development-unsigned --install-podman
```
The Podman install is explicit and interactive using the distro package manager if absent; no automatic administrator elevation. For a signed distribution, omit the unsigned flag and pass `--public-key /path/to/independently-verified-public.pem`. To update from a signed R1.10 install, obtain a verified new bundle and explicitly pass `--recover-bootstrap`; the old manager cannot load the changed installer. Close all harnesses and take a portable snapshot first. Do not change an existing trust anchor. The setup.py wrapper itself must be distributed through a separately authenticated release channel. No container image is pulled or started until a reviewed lock exists. Never run unsigned instructions on customer data.

```
COS="$HOME/.local/cos-kit/bin/cos-kit.py"
python3 "$COS" tool list
python3 "$COS" tool prerequisites
python3 "$COS" tool plan
python3 "$COS" tool configure professional
```
Profiles: light 4096 MiB container-memory budget, professional 8192 MiB, advanced 16384 MiB. These are limits, not measured minimum requirements, and leave OS/harness memory outside budget. No GPU access by default. The user must assess physical RAM and disk. Qdrant/Ollama named volumes are retained but require separate service-native backup/restore before changing images or computers.

## Image qualification and lock
`release/core/cos_runtime/image-lock-template.json` deliberately contains null references, not invented hashes. The release publisher must select supported upstream versions, check image architecture, licenses (including models and bundled components), vulnerabilities, provenance, entrypoint, UID, writable paths and health. Registry images use exact `repository@sha256:<64 hex>` references; local worker images use exact `sha256:<image ID>`. Set qualification to `operator-approved` only after review. A lock does not attest that live testing passed. The current controller rejects mutable tags, missing locks, mismatched architecture and changed locks. First import is interactive:
```
python3 "$COS" tool lock /path/to/reviewed-image-lock.json
python3 "$COS" tool pull valkey
python3 "$COS" tool pull opa
```
Repeat for required registry images. Build `probe`, `office`, `analytics`, `duckdb`, and optional `jupyter` from reviewed Containerfiles. Supply a digest-pinned Python base, platform-specific hash-locked requirements and offline wheelhouse, using `podman build --network=none --pull=never --build-arg BASE=<approved-image-digest> ...` in a staged build context. `requirements.in` is not a lock. Tag locally only for convenience and record immutable image ID in the lock. Test each image with the exact hardened flags before customer distribution. Do not relax security controls when an upstream image fails.

## Lifecycle
```
python3 "$COS" tool start valkey
python3 "$COS" tool start opa
python3 "$COS" tool status
python3 "$COS" tool login
python3 "$COS" tool tick
python3 "$COS" tool retry valkey
python3 "$COS" tool stop valkey
```
`tool login` creates a user systemd service and timer, refuses to overwrite edited units, starts after login, and reconciles every five minutes. For boot before login, an administrator must explicitly configure user lingering; COS does not change that policy automatically. Boot services: Valkey and OPA after locks are qualified. Demand services stop after an idle interval when no managed consumer depends on them. Per-job services terminate after each job. Two repair attempts, then escalate; no pulls at boot, no automatic volume removal, no global prune, no deletion of foreign containers. Controller uses ownership labels, private per-group internal networks, no port publication, restricted capabilities, no-new-privileges, resource limits and read-only filesystems. Some upstream images may need audited tmpfs or writable path changes; failure is not a reason to disable isolation. `tool status` does not equal readiness. `tool start` checks readiness. Health probes use trusted private network helper or Valkey socket. Live network/SELinux/user namespace compatibility is unverified.

## Tool operations
Call `tool invoke` with JSON on stdin, not secrets or large sensitive documents on command line. Example:
```
printf '%s' '{"type":"mermaid","format":"png","source":"graph TD; A-->B"}' | python3 "$COS" tool invoke diagram.render
printf '%s' '{"format":"docx","title":"Quarterly review","rows":[["Revenue","100"]]}' | python3 "$COS" tool invoke office.create
```
Other typed operations in `generated/tool-contracts.json`. Office workers produce basic editable DOCX/XLSX/PPTX, not full enterprise report templates. Analytics performs a fixed numerical aggregate via DuckDB; no arbitrary SQL. Tika text, Docling multipart extraction, Gotenberg Office-to-PDF, OCRmyPDF stdin/stdout, Qdrant collections listing, Ollama models listing, OPA health. All container integrations are candidates until actual images qualified; the document libraries were tested locally. No arbitrary URL, filesystem path, command, generic HTTP proxy, raw Podman socket or credential retrieval. OPA must return an explicit allow for agent-facing operation metadata; Python schema and capability checks are mandatory even if OPA allows. OPA rule is generated from manifest. Candidate artefacts held in `quarantine/tool-results`, receipt returns ID/digest (not raw data). `tool review ID` and `tool release ID SHA256` are operator-only local approval; content review/independent output AI gate and stronger principal-bound approval are release gates, not implemented by this mechanism.

## Operator jobs
- `tool notebook /path/to/reviewed.ipynb SHA256`: advanced profile only; run a reviewed notebook with explicit user approval in network-none disposable worker, no host file mounts; resource and time limits; result quarantined. Arbitrary code can still attack the container/OS kernel; validate isolation before use. No Jupyter web server exposed.
- `kit snapshot` first; `tool restic ~/.local/cos-kit/backups/portable-... /path/to/dedicated-local-repo --init` initialises only an empty dedicated directory outside COS, then backs up the verified snapshot and runs `restic check`. Omit `--init` for existing repositories. Hidden passphrase passed via stdin to ephemeral container tmpfs, not arguments. Manual restore; never replace live data or prune automatically. Source is immutable snapshot not live SQLite or service volumes. Live Restic container and restore drill outstanding.

## Intentionally unavailable
Playwright MCP/CLI browser interactions and SearXNG external search need a qualified allowlisted egress proxy with DNS/SSRF protections, no access to local metadata/other private networks, scoped browser profiles and exact-action approvals. Never expose raw Playwright MCP or direct shell commands to agents. Temporal requires production persistence, TLS and identity; user did not select PostgreSQL, so external approved database infrastructure is an explicit dependency. A Temporal dev server is not production. Qdrant indexing and Ollama inference/model downloading require approved model/data contracts; current gateway only lists. Docling needs preloaded models and model licences. No host browser sign-in or OAuth capture yet. These capability identities remain in catalogue, unavailable until implemented and qualified.

## Updates and recovery
Immutable release payload and central customer state under `~/.local/cos-kit`. Preserve data, skills, workspaces, documents, vault, capability identities and disabled flags. Do not use `podman system reset`, global pruning, or remove unrelated volumes. Image rotation requires a new reviewed lock and side-by-side qualification, service-native snapshots for persistent data, and explicit reconciliation; automated container/image replacement is deliberately not implemented. Current controller refuses image drift. `kit doctor` and `kit repair` retain existing mechanisms. If active registry is missing/corrupted, new installer refuses fresh install over existing state; use a selected reviewed registry snapshot from `state/committed` and independently trusted signing key with `install.py recover-state --source PATH --confirm-restore` (same home, signed cached version, no older sequence). This controlled recovery is not a completed independent dual-slot kernel; if no valid snapshot or cache exists, stop and recover manually. Customer skill state recovered disabled pending review. No automatic database rollback. Future schema migrations/TUF update pipeline and production signing remain blockers.

## Security and licensing
Core repositories reviewed, but exact images, OS packages, companion libraries, models and transitive licences remain release gates. SearXNG AGPL, OCRmyPDF MPL and its dependencies require particular attention. The build kit is private; do not sell an unsigned candidate or distribute seller tools/keys. All security claims require negative tests on the actual host. The earlier 52-control assurance register remains authoritative; no critical control is marked verified merely by this package.
