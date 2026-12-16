# R2.42 consolidated sense check — 16 December 2026

Release 2.42.0 adds one reviewed capability on top of the 2.41.0 base: the built-in
`cos-templates` template library (business document templates in Portable Markdown)
with no other behavioural change. Everything in `docs/FINAL-REVIEW-R2.40.md` and the
release gates still applies; the honest-status table in README.md remains the truth
about what is and is not proven.

## What 2.42.0 changes

- New built-in skill `release/skills/cos-templates/`: SKILL.md pull protocol,
  `assets/templates/` with 20 business document templates as Portable Markdown (PMD)
  `.pmd` text files plus `index.json`, `references/` methodology and licence guide,
  PMD authoring guide, consistency rules, and an unmodified vendored copy of the PMD
  0.1 draft specification (MIT) under `references/pmd-spec/`.
- New standard-library operator script `scripts/template.py` (list, show, validate,
  check-index, instantiate). Agents do not execute it without explicit user approval;
  document production is designed to work purely by reading and editing text.
- `capability-catalogue.json` gains one skill→domain mapping, `cos-templates → skills`.
  No capability identity is added, changed or removed: the protected catalogue remains
  17 append-only identities.
- `tests/test_templates.py`: nine regressions covering skill frontmatter, package
  hygiene (no caches, no symlinks), index consistency, structural validation of every
  template, negative structural cases, instantiation behaviour, licence carriage, and
  ground-truth agreement with the upstream PMD sample corpus when that research tree
  is present (skipped when absent).
- `tests/test_brand_skills.py`: eight regressions covering the frontmatter and
  capability mapping of every built-in skill (15 packages), package hygiene across
  all skills, and the cos-brand tool (CSS/Office-theme extraction, WCAG contrast
  values, branding.json schema validation, low-contrast warnings, palette
  application and overwrite refusal).
- New built-in skills `cos-consulting` (McKinsey-style methodology; original text
  informed by public sources and licensed prior art — see its reference guide for
  the licence posture) and `cos-brand` (consent-gated brand capture from a website
  link, CSS file or Office document example, applied with WCAG contrast
  guardrails). `cos-start` points document work at `cos-templates`; `setup.py`
  prints the optional brand-alignment offer after setup.
- Version constant, PUBLISHING seams and documentation updated for 2.42.0; NOTICE and
  docs updated with PMD/OGL attribution, consulting/branding prior-art credit and
  licence discipline.

## Requirement-to-evidence crosswalk

| Requirement | 2.42.0 implementation | Outstanding qualification |
|---|---|---|
| Agents pull consistent business document structures | One built-in skill; agents use `kit skill read cos-templates` → resource directory → index → template text; stubs reach all attached hosts | Same as base release: stub-level adapters, live five-host qualification still open |
| Consistency across documents and harnesses | Fixed section contracts, fixed status/RAG vocabulary, mandatory provenance note, house rules in `references/consistency-rules.md` | Text discipline is instruction-based, not mechanically enforced; review samples periodically |
| "Docs, PDFs, XLSX templates online" as basis | Structures extracted from cited public guidance (Green Book/Orange Book/OASIS/Gate 5 under OGL v3.0; NASA public domain; Nygard CC0; MADR MIT/CC0) and structure-only reference to copyrighted standards; citations in `index.json` and the library guide | Written by us, not copied; no third-party template file is redistributed |
| Fixed-page-layout output (PMD) | Templates are PMD 0.1 draft text files; PMD viewer (browser) and optional MIT `pmd` CLI render/convert to PDF; spec vendored for offline reference | PMD is a draft (may change before 1.0); the reference implementation's `pmd check`, PDF export and layout recording were NOT run in this release's evidence (no Rust toolchain in the verification environment); structural validation is ours and is documented as partial |
| Default install | Ships inside `release/`, imported as a built-in skill on install and upgrade; enabled by default like other built-ins; per-skill disable respected on update | — |
| Template integrity | Every template file hashed by the release manifest; skill import verifies digests on install, repair and `kit skill read`; content-addressed store keeps immutable digest versions | — |
| Spreadsheet-style variance tables | Budget summary uses a typed PMD table with formula-checked variance columns (empty formula cells computed by viewers or `pmd recalc`) | Formula checking runs in PMD tools, not in this kit; numbers must still be filled by a human or agent with evidence |

## Honest limits

- PMD 0.1 is a draft; files may need regeneration if the format changes before 1.0.
  The vendored spec copy is pinned by fetch date (2026-12-16), not commit hash.
- Templates deliberately omit embedded fonts; text-level layout is consistent, but
  pixel-exact rendering across machines requires adding `@font-face` assets at
  authoring time.
- Structural validation does not check the full PMD body grammar, table formulas or
  recorded layout; the reference `pmd check` remains the complete validator.
- The library's value is consistency, not correctness of content: the templates enforce
  structure and discipline, while facts remain the user's responsibility.

## Recovery rule

Unchanged from R2.40: stop harnesses before update or restore, use a fresh isolated
home first, never delete `active.json`, data, vault, skills or volumes to solve an
error, and never use the development flag on signed installations.
