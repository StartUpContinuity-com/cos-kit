# Non-compensatory commercial release gates

The lifecycle candidate is not production-ready merely because local tests pass. Every applicable critical control from the GOD engineering standard must score >=3 with repeatable evidence for the claimed functionality. Unverified = 0. Do not claim GOD backend capabilities or agent approval/security enforcement from local prompts. In this kit customer release remains BLOCKED.

| Gate | Required before charging | Current state |
|---|---|---|
| Build authenticity | Pinned Python/dependencies, SBOM, reproducible clean build, external bootstrap trust, signed immutable archive, publisher trust anchor, key custody/rotation | Offline test-key signing verified; no real key or signed release |
| Host compatibility | Actual supported host builds, paths, adapter discovery, skill loading/resources, approved execution, repair after host upgrade, host collision and MCP tests | Filesystem tests only; all five live hosts unverified |
| OS support | Linux distro matrix, macOS, WSL, paths with spaces and unicode, permission/symlink handling, platform packaging | Linux container; macOS/WSL unverified; no native Windows |
| Crash/upgrade | Real kill/power-loss and full disk injection; state/ledger recovery; upgrade + rollback across supported releases; schema migration rehearsal; data integrity and restore | Simulated journal, same-schema upgrades and snapshots verified; no schema >1 or real power-loss validation |
| Skills | First-party and imported skill review, provenance/licence, permission scope, adversarial tests, resource resolution in real hosts | Local registry and import tests; no sandbox for arbitrary scripts |
| Security | Threat model, dependency scanning, external penetration test; protected policy, approvals, DLP, no agent bypass; secure local credential handling | Not an enterprise security boundary; no live agents or connectors |
| Updates | Reviewed TUF integration or equivalently audited remote update system; staged rollout, freeze/key rotation/revocation, signed offline path | Manual offline signed package path only |
| Licensing | Customer entitlements signed separately, paid feature enforcement, expiry grace and export/recovery always accessible, no raw signing keys, offline renewal | Separate signing POC, no runtime enforcement or customer portal |
| Commercial compliance | Legal review of third-party licences/redistribution, UK consumer/business terms, privacy, VAT/checkout, accessibility, support and refund policy | Not completed |
| Operations | Tested external encrypted backups, recovery objective, diagnostic redaction, support SLA, vulnerability response, maintenance policy | Local snapshot/restore tests; operational service not established |

Ship a customer-only archive with approved signed install.py, release-manifest.json, release.sig, release/ and approved README. Do not ship `commercial/`, `reference/`, internal specs, tests, signing keys or synthetic test trust anchors. Use the actual release version in marketing. Maintain compatibility matrix with exact versions and tested results. Product scope for first commercial release: local business methodology + portable skill library, not GOD Enterprise.

## Suggested delivery epics
E10 lifecycle hardening (this candidate); E11 upstream live compatibility + native registrations; E12 installer trust and TUF release infrastructure; E13 entitlement + private download portal and seller operations; E14 resilience/security/platform validation; E15 production approval and rollout. Keep reference GOD R2.00 epics for enterprise backend; do not start multiple implementations of the same business logic.
