# Recovery runbook R1.10

| Failure | Detect | Automatic or guided response | Never do |
|---|---|---|---|
| Host updated/deleted stub | `kit doctor` missing/repairable | `kit repair`; restart and confirm live skill | Delete business files |
| User edited or competing same-ID skill | Conflict in adapter report | Retain; review manually; move aside with user consent | Overwrite/rename silently |
| Host profile/paths changed | Old profile paths reported; actual host discovery test | Configure supported home variables; reattach; inspect stale paths manually | Recursively scan/delete other profiles |
| Interrupted adapter writes | Ledger old/new digest | Repair idempotently | Treat incomplete host registration as successful |
| Invalid/expired signature, old sequence | Installer refuses | Obtain current publisher artifact; verify trust independently | Disable verification in customer deployment |
| Corrupted managed release or built-in | Launch/doctor integrity failure | Repair from exact verified cache or supplied release; quarantine | Execute corrupted files or guess replacement |
| Corrupted customer skill | Doctor/read integrity failure | Disable, preserve bytes, restore verified copy or prior digest | Recreate from LLM guesses |
| Cache damaged | Repair verification fails | Use exact signed package from customer archive | Download arbitrary replacement |
| Bootstrap missing/modified | CLI does not start | Independently verify installer; explicit `repair --recover-bootstrap` saves prior files | Execute unverified repair script |
| Registry malformed/missing | State load fails | Stop hosts; preserve entire root; recover from verified metadata backup and reconcile against releases, skills and DB | Reset active state or overwrite database |
| Update while run active | Exclusive lock times out | Close runs/MCP; retry | Kill unrelated host processes |
| Disk full | Space check/write failure | Free approved space; preserve old release and backup; retry | Automatically prune backups or customer files |
| Database locked/newer schema | CLI/installer refuses | Stop competing clients; use compatible release | Force schema downgrade |
| Database corruption | Quick/integrity check | Stop writes, preserve original DB/WAL/SHM; operator restores tested snapshot into fresh root | In-place DB reset or automatic rollback of customer records |
| PC loss | External snapshot unavailable | Restore from separately retained encrypted backup | Claim on-disk redundancy is disaster recovery |
| Licence expiry | Future entitlement check | Read/export/backup/recovery always available; restrict paid operations only | Delete or encrypt data as leverage |
| Malicious imported skill | Review/trust failures or unexpected actions | Keep disabled, quarantine if required; audit actions and credentials | Run its scripts to inspect it |
| Hosted harness lacks local access | Launcher unavailable | Install in approved actual execution host or authenticated remote COS service | Bypass sandbox or upload customer records |

`doctor` is a health inventory, not proof of live harness use. `repair` is explicit, deterministic and narrowly scoped. Read reported conflicts and missing files; never loop on a policy denial. No unattended self-heal daemon is supplied. A commercial implementation should have bounded recovery attempts (e.g. two), persistent incident IDs, last-known-good status, backoff, explicit escalation, and no model-controlled filesystem restoration. Automatic startup repair should be limited to known managed files from trusted artifacts; database restore, key rotation and security policy changes require an operator.

## Portable backup and restore drill

1. Stop host sessions, run `kit doctor`, then `kit snapshot`; retain the path and inspect the manifest. Customer files under `data`, `files`, `workspaces`, `skills`, `config`, `licenses` are captured. Data outside these roots and host-native integrations are excluded. Concurrent external edits are not transactionally frozen; quiesce file writers. Snapshot contents can include secrets/configuration; use encrypted external storage. Keep at least two independent copies; never use backup directory as the sole copy.
2. Install verified same-schema release in a fresh OS home/root, with correct public key and selected harness. Do not run business commands yet (would create destination DB). `kit restore --source SNAPSHOT --confirm-restore`. Snapshot is copied without overwriting differing files, destination trust/config ledger stays independent, imported skills disabled. Partial copy can resume only if target remains identical; otherwise retain both and review. This is not a fully atomic multi-directory restore. No live merge of conflicting datasets.
3. Check counts, representative objective/strategy relationships, files and skills; review/enable customer skills; reconnect native host integrations through supported consent flows. Test each host invocation. Record RPO/RTO based on observed drill, not assumptions.
4. For catastrophic loss of registry or trust metadata, use a fresh verified install + portable snapshot rather than replacing state in place. If no good backup, consult a qualified recovery engineer. Never promise all data can be recovered.

## Support process

Collect OS, exact host/version, COS release, schema, error code and sanitised diagnostic status. Never collect raw prompts, skill contents, DB, licence identity or secrets automatically. A future opt-in support bundle must redact paths and sensitive content, display what will be sent and require consent. Define retention, escalation and a security disclosure process. Backups/exports remain local unless the customer expressly transfers them.
