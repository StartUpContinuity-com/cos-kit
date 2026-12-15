# Architecture R1.10 — stable COS data plane

## Separation and ownership

```
~/.local/cos-kit/
  bin/                  stable lifecycle manager and launcher
  active.json           atomic version/skill/host registry; local trusted metadata
  lifecycle.lock        cooperative POSIX process lock
  releases/<version>/   immutable verified publisher payload
  cache/packages/       exact reviewed release payloads for offline repair
  skills/store/<id>/<digest>/  canonical portable skills and resources
  data/cos.sqlite3      authoritative business records (schema 1)
  files/                customer documents
  workspaces/           customer context/artefacts
  config/               customer config, trusted public key, adapter journal
  licenses/             local entitlement files (verification prototype only)
  backups/              database, metadata and portable snapshots
  exports/              readable per-table JSON exports
  quarantine/           damaged managed code retained for inspection
```

The host only receives a `SKILL.md` discovery stub, with name, description and a command to the stable launcher. It does not receive the full instructions or resources. This is deliberate: host-specific caches and copies otherwise drift. The canonical skill path is content-addressed; active registry points to the exact version. No symbolic links are required. Host permissions and identity govern actual access. Absolute adapter paths are regenerated on a new machine, so portability means **export/restore + reattachment**, not copying live caches between OSs. Independent native host skills not imported into COS are not managed or backed up.

## Update invariants

1. A release is immutable by version, carries a monotonically increasing sequence, explicit schema/protocol and signed exact manifest. Bootstrap hash must match. Signature checks use a pinned public key. Existing unsigned developer installs cannot be treated as commercial until a new distinct signed release is adopted; do not reuse version numbers.
2. Cooperative shared lock for normal launcher runs; exclusive for lifecycle operations. Close long-lived MCP processes to upgrade. Old R1 or direct Python calls bypass this lock, hence stop them before adoption.
3. Validate DB schema/integrity, snapshot SQLite, preserve previous state, copy package to staging, verify digests, smoke test in a synthetic isolated data directory, and commit `active.json` atomically. Existing business database and client files are never replaced by a code update. Adapter reconciliation follows the commit and is recoverable using an ownership journal. Failure before commit leaves previous active release; failure afterwards is an adapter-repair problem.
4. Stubs are managed by hashes. Journal the old/new hashes before writing; do not silently adopt unknown files. Missing/unchanged managed adapters can be repaired, user-edited files are retained. Host profile changes may leave stale stubs in prior paths; report and require user review, never search/delete broadly.
5. Explicit same-schema rollback switches code and built-ins only, not the business database. Highest accepted sequence remains to reject replay via ordinary upgrade. Do not automatically downgrade to insecure code.
6. Built-ins may be replaced by signed releases; customer skill versions remain separate. Customer customisation of built-ins requires a fork with a new ID. Disabled built-ins remain disabled where possible. Imported skills are disabled until reviewed. No arbitrary script execution, host config rewriting, dependency auto-install, credential reading or policy bypass.

## What must be added for production

Use [python-tuf](https://github.com/theupdateframework/python-tuf) for remote metadata, trusted root rotation, delegated targets, signed timestamp/snapshot, rollback/freeze protections. Current offline signing is not TUF. Publish stable install instructions separately from immutable versioned artifacts. Pin and review dependencies, build SBOMs, provenance, signed manifests, and maintain release channels (candidate/stable/LTS). Sign in controlled CI or HSM-backed service; offline root, separate licence key, least-privilege publishing; never ship private keys. Revocation requires network updates or customer offline trust-bundle delivery.

Future schema changes: additive expand/contract migrations; migration graph and compatibility ranges; snapshot full DB and client assets, verify restore in isolated environment, dry-run against representative copies, transactional migration journal, invariant checks (counts, IDs, links, semantic tests), then atomic release activation. Use read-compatible rollback or forward repair. Destructive migrations require explicit consent and verified recovery; old binaries must not see unsupported schemas. Do not automatically restore pre-upgrade DB after live writes. Schema >1 is intentionally refused today.

For long-term stable bootstrap upgrades use a small independently verified bootstrap protocol with dual slots and explicit user/admin recovery, not automatic self-replacement. External verifier must authenticate bootstrap before code executes. For enterprise: central authenticated GOD API, tenant/workspace scoped service identities, secret broker, independent security envelope, DLP, durable orchestration, audit, backups and tested DR. Single OS user local access is not an isolation boundary against other code run as the same user. No production security claims.
