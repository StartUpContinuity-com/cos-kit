# Portable skill lifecycle

Use the open [Agent Skills specification](https://agentskills.io/specification) as the authoring baseline, with the current COS parser's smaller supported subset. One package directory contains `SKILL.md` plus optional `references/`, `assets/` and `scripts/`. The identifier must be lowercase, hyphenated, at most 64 characters; `name` and `description` must be single-line. No symlinks, special files, hidden/cache files; max 64 MiB/2,000 files. The importer hashes every file and stores an immutable digest-version. It does not run scripts, interpret host-native permission frontmatter, install dependencies or fetch a URL. Agent skills may contain malicious instructions. Review content, resources, dependencies, data destinations and licence before enabling. User-installed skills are untrusted even if signed by a third party; signature only proves publisher identity, not safety.

A user can ask any attached harness: "Use cos-skills to import this downloaded, reviewed skill into COS Kit; show its provenance and requested permissions and ask before enabling it." The agent must use the central CLI rather than vendor-native skill installers. Existing harness-native skills can be manually imported after review; COS does not take over arbitrary pre-existing installations.

```
reviewed-skill/
  SKILL.md
  references/operating-procedure.md
  scripts/analyse.py
```

`kit skill add --source /path/to/reviewed-skill` → disabled; `kit skill enable NAME` → lightweight stubs for all attached hosts; `kit skill read NAME` → exact canonical instructions and resource directory; `kit skill disable NAME` → removes owned stubs but keeps package; `--replace` and `restore-version` provide version history. Existing host-only frontmatter such as hooks or allowed-tools is not granted automatically. The same model may act differently in different harnesses; identical data/skill bytes do not guarantee identical model behaviour.

Future seller marketplace: signed catalogue with publisher identity, description, version, compatibility range, dependency digests, requested scopes, network destinations, licence, risk classification, change notes, revocation status, and isolated test results. The customer explicitly chooses updates to custom skills. Never update all third-party skills blindly. Use standard TUF delegated targets for first-party and verified third-party skill distribution, SBOMs and sandboxed evaluation for executable resources. `cos-skills` is the built-in management entrypoint. Native plugins belong to the host and must be separately reviewed; not every plugin is a portable skill.

## Built-in template library (cos-templates, R2.42)

`cos-templates` ships a reviewed library of business document templates — business cases
(Green Book Five Case Model and SME form), project charter and plan, RAID log, risk
register, RACI, BRD, SOW, change request, post-implementation review, blameless
postmortem, OGSM one-pager, QBR, decision record, SOP, stakeholder analysis,
communications plan and budget summary — as Portable Markdown (`.pmd`) files with a
machine-readable `assets/templates/index.json`. Agents pull a template through the
normal skill path: `kit skill read cos-templates` returns the canonical instructions
and the `resource_directory`; the agent reads the index, selects by purpose, copies the
`.pmd` text, and replaces `{{PLACEHOLDER}}` fields. Templates are text-only (no
embedded fonts or binaries), offline, and validated structurally by a standard-library
script (`scripts/template.py`, never executed by agents without explicit user
approval). The PMD 0.1 draft specification is vendored unmodified (MIT) under
`references/pmd-spec/`; template structures follow cited public guidance with
licence discipline recorded in `references/template-library-guide.md`. Every file is
hashed by the release manifest like the rest of the payload.

Two further built-ins ship alongside it (R2.42): `cos-consulting`, the
McKinsey-style structured problem-solving methodology (seven-step spine, MECE
issue trees, hypothesis-led workplans, dot-dash storylines, action titles,
syndication gates) that ties kit records and templates into consulting-grade
deliverables; and `cos-brand`, consent-gated brand capture — a website link,
CSS file or Office document example is distilled into `config/branding.json`
(offline after one user-approved fetch) and applied to document styling with
WCAG 2.x contrast guardrails. Their reference guides carry the full source and
licence discipline; no third-party skill text is redistributed.
