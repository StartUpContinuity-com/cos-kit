# R2.40 consolidated sense check — 15 December 2026

This is the final **private laptop test candidate for this review**, not commercial approval. R2.30 was reopened from the actual delivered ZIP. Its full source, manifest, tests, service and capability contracts, documentation and retained reference archives are the review basis. Earlier conversation diagrams define intended architecture, not implemented functionality. R2.40 preserves the original design and prior reference archives; it does not merge every upstream framework into the runtime.

## Requirement-to-evidence crosswalk
| Requirement from conversation | R2.40 implementation | Outstanding qualification |
|---|---|---|
| One persistent `~/.local/cos-kit` and five interchangeable hosts | Shared SQLite, central content-addressed skills, discovery stubs, attach/detach | Actual host discovery/invocation and OS compatibility |
| Nested departments and workspaces | Parent workspace and linked business records | Shared identities, membership/ACLs and enterprise graph |
| OGSM goals, discussions, six-factor comparison, recursive cascade | Record CRUD subset, relative ranks, idempotent child objective | Formal score rounds, approval, combined portfolio optimisation and benefit tracking |
| GOD Agent and continuous CRM/ERP/PM/MAP rollups | Local recorded metrics, stale data, deduplicated findings, decisions | Event ingestion, real connectors, schedule, forecasting integration and value-stream agents |
| DeepSeek-style visual UI | Original interactive HTML reference in `reference/ui` | Live UI binding, actual multi-user backend and native DeepSeek plugin |
| OpenHarness, ICM, DeepSeek | Reference architectures, local context, stable skill adapter | Actual upstream adapter execution and context projection |
| Six loops | Local business/monitor/repair/research primitives; prior 52-control register | L1/L2 runtime, independent input/output gates, full L3 promotion, L4 monitoring and L5 independent recovery kernel |
| Protected business catalogue | 17 IDs; disable/reactivate, dependency propagation, reject supported downgrade removing IDs | Same-UID tampering cannot be prevented; stronger identity needed |
| Metaprogramming | Services manifest generates four artefacts; R2.00 compiler retained | Full contract compiler and registration lifecycle are not integrated |
| Container services | 22 definitions incl. companions, probe, EverOS; typed gateway, profile, ownership checks | No live images or verified lock; browser/search/Temporal/EverOS blocked |
| Auth once, secure tokens | Scrypt/AES-GCM vault; encrypted Valkey lease references; terminal entry | Provider OAuth, refresh, browser capture, OS keychain, real Valkey and strong operator identity |
| EverOS memory | Approved local memory, scoped keyword retrieval, reviewed interchange | Native EverOS blocked, consent/retention and external models |
| AutoResearch | Original bounded forecast experiments, validation and holdout | No upstream source, GPU or autonomous code execution; explicit upstream licence review |
| Self healing & upgrades | Managed repair, state snapshots, explicit upgrade, no destructive restore | Independent bootstrap, verified migrations, TUF, power-loss and disk-full tests |
| Commercial links and licensing | Unpublished templates, separate seller signing tools | Real portal, signed distribution, entitlement enforcement, legal and commercial reviews |

## R2.40 code changes
- Restore capability registry conservatively: merge known identities from target catalogue and union disabled sets. Preserve source built-in disabled flags, restore customer skills disabled. Verify snapshot schema before any file copy; reject conflicts. Do not copy target runtime identity, image lock or trust key.
- `list`, `show`, `context`, `rank`, `backup`, `export` use read-only SQLite connection; explicit `status` or `add` initialises a new DB. Read-only does not mean side-effect-free for backup/export artefacts.
- Credential issue/consumption now check credential capability; CLI lease also checks tools. Revocation and metadata remain accessible. In-process checks not a same-UID boundary.
- Presentation worker paginates all rows rather than dropping after row 20; rejects oversized rows and titles. Visual QA on actual container still required.
- Doctor returns recovery-required plus unverified registry/cache candidates when active metadata is unreadable. No automatic guessing or overwriting. Signed controlled recovery still required. No independent dual-slot kernel yet.
- Isolated setup supports `--user-home`, forbids package-manager/login changes in that mode, and retains existing configured profile. Explicit unsigned-to-unsigned bootstrap replacement allowed only for prior development install with `--recover-bootstrap --development-unsigned`; signed install cannot be downgraded. New release 2.4.0, sequence 240.
- Added synthetic test drive, current release checklist and reference UI. Prior results remain historical, not fresh test evidence.

## Critical risks still open
See RELEASE-GATES-R2.20.md and RELEASE-GATES-R2.30.md. No user-facing commercial release until all applicable gates pass. For this test candidate use synthetic data only. Do not use external accounts, real secrets, unreviewed images, privileged Podman, raw model-driven browser tools or sensitive workspaces. Never use global Podman reset/prune. Snapshot and independently back up external service volumes before changing images. A successful local signature test uses synthetic keys only; this ZIP is unsigned. The checksum verifies transfer integrity only.

## Recovery rule
Stop all harnesses before an update or restore. Use a fresh isolated home first. Do not delete `active.json`, data, vault, skills or volumes to solve an error. If Doctor reports recovery required, retain diagnostics and verified backups. Do not run a previous incompatible runtime. Direct installer doctor works even if registry is unreadable, but cannot replace trust anchors or restore records automatically. For signed installations use a separately authenticated publisher bundle; never use the developer flag.
