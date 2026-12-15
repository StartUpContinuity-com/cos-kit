# Additional R2.30 release gates
All R2.20 gates remain mandatory. The two new protected capability identities cannot be removed.

| Gate | Current state | Required evidence |
|---|---|---|
| Local memory and research regression | Passed in isolated tests | Re-run on signed exact release |
| Actual upgrade and portable snapshot | Passed in isolated unsigned Linux environment | Signed releases and supported platforms, disabled capability and customised registry tests |
| EverOS provider | Blocked | Pinned source and dependency licence review; reproducible image; scoped authenticated API, local model/provider brokerage, redaction, deletion, index recovery, no automatic transcript capture |
| AutoResearch upstream redistribution | Blocked | Verify explicit licence or secure permission; pin and audit dependencies |
| GPU experiments | Blocked | Isolated worker, fixed evaluator, compute ceilings, actual GPU and adversarial tests |
| Research result governance | Local candidate only | Independent holdout, robust statistics, separated evaluator, formal human review, no automatic promotion |
| Memory privacy | Local candidate only | Retention, consent, correction, lawful deletion, cross-tenant authorisation, encryption at rest where necessary, redacted audits, external model opt-in |
| Harness and service interoperability | Unverified | Live matrix and fault-injection evidence |
