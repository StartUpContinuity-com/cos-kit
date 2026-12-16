# Template library guide

The COS Kit template library gives every attached harness one reviewed, consistent
starting structure for standard business documents. Templates live in
`assets/templates/` as Portable Markdown (`.pmd`) files with a machine-readable
`index.json`. This guide records the methodology behind each template so an agent can
defend its structure choices, and states the licence discipline that makes the library
redistributable.

## Principles

1. **Consistency over preference.** The section order in a template is the deliverable's
   contract. Readers must find the same sections in the same order across documents and
   teams.
2. **Proportionate depth.** Every template names its escalation path to a heavier one
   (for example, the SME business case escalates to the Five Case Model when a decision
   becomes material, irreversible or public).
3. **Evidence over assertion.** Benefits, goals and risks carry a measure, a baseline
   where applicable, and a named owner. Templates mark unfilled facts as
   `{{PLACEHOLDER}}`; produced documents must either fill them with evidence or leave
   them visible as open questions.
4. **Structure is cited, text is ours.** Every template carries a provenance note
   stating the standard it follows and the licence basis. We author our own text; we
   take factual structure (section lists, field sets, scoring rules) from the cited
   public guidance.

## The templates

| Family | Template | Standard basis (see index.json for URLs) |
|---|---|---|
| strategy | business-case-enterprise | HM Treasury Green Book Five Case Model (OGL v3.0) |
| strategy | business-case-sme | SME business-case practice; Green Book escalation |
| strategy | ogsm-one-pager | OGSM practitioner literature (Lafley/Martin; van Eck/Leenhouts; Ford BPR) |
| strategy | qbr | Quarterly business review practice; decisions-not-status |
| strategy | storyline-deck | Minto Pyramid Principle and storyline practice (concept names cited; see also cos-consulting) |
| delivery | project-charter | PMBOK charter content (structure only); NASA NPR 1152 (public domain) |
| delivery | project-plan | PMBOK plan components (structure only); Green Book management case |
| delivery | raid-log | RAID practitioner convention |
| delivery | risk-register | ISO 31000 method (cited); UK Orange Book appetite (OGL v3.0) |
| delivery | raci-matrix | RACI convention; one-accountable rule |
| commercial | brd | Common BRD practice; MoSCoW (Agile Business Consortium rules) |
| commercial | sow | US federal SOW guidance (FGDC); performance-based wording |
| commercial | budget-summary | Budget-versus-actual practice; ICAEW five-level commentary |
| governance | change-request | ITIL-style change control (terminology; structure only) |
| governance | post-implementation-review | UK Gate 5 benefits realisation (OGL v3.0); NASA lessons (public domain) |
| governance | incident-postmortem | Google SRE postmortem practice (structure only) |
| governance | decision-record | Nygard ADR (CC0); MADR refinements (MIT or CC0) |
| governance | sop | ISO 9001 documented-information practice (clause reference only) |
| engagement | stakeholder-analysis | Mendelow power-interest matrix (1991) |
| engagement | comms-plan | UK GCS OASIS model and GovS 011 (OGL v3.0) |

## Choosing between templates

- Decide by **purpose**, not familiarity. If two fit, pick the narrower scope and say
  why in your reply.
- **Business case**: SME form by default; the Five Case Model when the decision is
  material, irreversible, externally visible, or needs formal assurance.
- **Risk**: RAID log for working project hygiene; the risk register for formal
  appetite-based management and board reporting. A project usually keeps both, with the
  register holding the red-rated risks in depth.
- **Decision record vs change request**: a decision record captures a *choice* and its
  consequences; a change request controls a *change to an approved baseline*. A change
  request may cite a decision record and vice versa.
- **OGSM one-pager vs QBR**: the one-pager sets the quarter's frame; the QBR reviews
  against it. Measures in a QBR must come from the OGSM dashboard, never ad hoc.
- **Storyline first**: for board papers and steering documents, load `cos-consulting`
  and run the dot-dash storyline loop before touching the `storyline-deck` template.

## Brand alignment

When `branding.json` exists in the kit config directory (see the `cos-brand` skill),
produced documents should use the user's palette: work on a copy of the template and
replace the eight documented default colour tokens per `cos-brand`'s
`references/branding-guide.md` (or with its `scripts/brand.py apply`, operator
approval required). Never rebrand library templates in place.

## COS Kit record alignment

Templates deliberately align with the kit's OGSM record model so documents and records
tell one story:

- OGSM one-pager and QBR carry explicit COS Kit ID columns (objective, goal, strategy,
  metric) — pull values with `context`, `list` and `show`, and state the ID used.
- Business cases and charters reference the COS Kit objective or workspace that
  authorised them.
- Decisions taken in reviews or business cases should also exist as `decision` records;
  recording a decision never performs an external transaction.

## Licence discipline

- **OGL v3.0 material** (gov.uk: Green Book, Orange Book, Gate 5, OASIS, GovS 011):
  templates carry the attribution "Contains public sector information licensed under
  the Open Government Licence v3.0". Keep that sentence when redistributing derived
  templates.
- **Public domain** (NASA documents): no attribution required; we credit the source
  anyway for provenance.
- **CC0 / MIT-or-CC0** (Nygard ADR, MADR): free reuse; credited for provenance.
- **Structure-only sources** (PMBOK, PRINCE2, ITIL, ISO, IIBA BABOK, commercial
  galleries): we extracted factual structure — section names, field sets, method rules —
  and wrote our own text. Never quote these works; never redistribute their template
  files. The templates name the source for provenance only.
- **PMD specification**: MIT licence; vendored copies in `references/pmd-spec/` keep
  the licence text. Fonts (Noto) used by PMD samples are SIL OFL 1.1 and are NOT
  redistributed in this kit.

## Maintaining the library

- Templates are reviewed content: changes go through the kit release process, and the
  release manifest hashes every file.
- New templates need: a `.pmd` file that passes `scripts/template.py validate`, an
  `index.json` entry with at least one cited standard basis, a provenance note in the
  document body, and an entry in this guide's table.
- Bump the template `version` when structure changes (not when placeholder text is
  clarified) so produced documents can state which version they came from.
