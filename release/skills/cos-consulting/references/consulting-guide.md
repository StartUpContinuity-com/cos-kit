# Consulting methodology guide

The concept set behind the `cos-consulting` skill: what each concept means, the
quality bar, and where it comes from. We author our own text; structure and concept
names are cited. Two kinds of sources: **public methodology sources** ( McKinsey's own
published process, university and practitioner material) and **open-source prior-art
skills** (with licences, listed honestly).

## The concept set

| Concept | Working definition and quality bar |
|---|---|
| Seven-step problem solving | Define -> structure (MECE) -> prioritise (80/20) -> plan -> analyse -> synthesise -> communicate. McKinsey's own public articulation is the canon; every stage has an output. |
| Issue tree | MECE decomposition of one question into testable sub-questions; every leaf investigable; 2+ levels; branches do not overlap; "MECE at each level" does not flex. |
| MECE check | Mutually exclusive, collectively exhaustive. Quick test: can two items be true without the third? Can anything not be placed? Overlaps kill scoring; gaps kill completeness. |
| Hypothesis-led workplanning / day-one answer | State the likely answer on day one as a sentence; design analyses to prove or disprove it; update it as evidence lands. The workplan maps issues to analyses, owners, timing, outputs. |
| 80/20 / Pareto | Concentrate on the few branches that drive the answer; park the rest explicitly (never silently). |
| So-what test | Every analysis, page and meeting output ends with "therefore...". If there is no implication, the analysis is decoration. |
| Pyramid principle / SCQA | Answer first, supported by 3-ish MECE arguments, each supported by evidence. Intro by Situation-Complication-Question-Answer. Groupings must be MECE and in logical order (deductive or inductive). |
| Dot-dash / dot-dump storyline | The storyline written as one line per message; iterated to agreement ("dots") before any page is built; each dot becomes a ghost page. Nothing exists in licensed skills form that implements the loop — the kit's own contribution. |
| Ghost deck | Title-only skeleton of the deck used to align before production; titles are action titles so reading them = hearing the argument. |
| Dummy pages | Formatted placeholder pages (title + intended content + data needs) shown in review rounds; contrast with polishing early pages. Label dependencies (independent / depends-on-earlier / depends-on-later). |
| Action titles / kickers | One sentence, subject + verb + claim, 10-15 words, specific, stand-alone, no questions, no labels; titles read in sequence form the "elevator speech". Kicker = the one-line takeaway line on the page. |
| One message per page | A page proves exactly its title; density serves the message; no unsourced numbers; every exhibit has a source line and a so-what. |
| Chart choice by claim | Match the exhibit family to the claim's verb: grows -> line; composed-of -> stacked share; compares -> bar; drives/explains -> waterfall; distribution -> histogram. A bare chart without commentary is an anti-pattern. |
| Citation / source discipline | Every numeric claim carries a source line; prefer primary and current sources; footnote vs source distinction; never invent a number to fill a gap. |
| Challenge review / syndication | Structured senior review before the audience sees the work: severities (blocker / important / optional), each challenge answered in writing; repeat rounds until no blockers. The kit's version: a second agent pass or the user playing the sceptic. |
| Steering-meeting discipline | Dry-run page by page; pre-mortem the likely questions; minuted decisions become decision records; follow-ups become RAID items. |
| Framework slicers | 2x2s, 3Cs, 7S, SWOT/PEST are MECE starting points for trees, not answers; use to seed branch hypotheses, then verify with evidence. |

## Sources (public methodology)

- McKinsey, "How to master the seven-step problem-solving process" — the canonical
  public articulation: https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/how-to-master-the-seven-step-problem-solving-process
- Storylining, action titles, dummy pages, SteerCo co-creation (ex-consultant essay):
  https://www.distinctive.plus/p/how-to-create-great-documents
- Dot/dash -> ghost deck workflow (practitioner explainer):
  https://www.linkedin.com/posts/cristianleata_heres-the-first-step-all-top-consultants-activity-7201813330028584961-qRtp
- Pyramid principle formalisation with SCQA, citing Minto (WHO strategy tool, public
  document): https://iris.who.int/bitstream/handle/10665/366976/WPR-2023-DHP-001-eng.pdf
- Action titles as standalone script (university consulting training material):
  http://dspace.bits-pilani.ac.in:8080/xmlui/bitstream/handle/123456789/1784/ConsultathonTrainingMaterial_2-1%202.pdf
- Analyst Academy, "5 Consulting Frameworks to Solve Any Problem" (public course the
  framework sequence traces to): https://www.youtube.com/watch?v=uCmTk06aM70
- Ghost-deck method explainer: https://prezi.com/p/q-nd1dkbr7db/storyboarding-techniques-for-consultants/

Canonical books (Minto, *The Pyramid Principle*; *The McKinsey Way*; *The McKinsey
Engagement*) are proprietary: concept names are cited, no text is reproduced.

## Open-source prior-art skills (licences verified 2026-12-16)

| Project | Licence | What it shows | Our use |
|---|---|---|---|
| aapersh/consulting-strategy-problem-solving | **None — all rights reserved** | Gated 8-stage engagement lifecycle, challenge-review brief, traceability | Structural inspiration only; no text reused |
| floflo11/mbb-decks | MIT | Action-title rules, MECE bullets, chart-by-claim, source discipline, ghost-deck-first workflow | Cited prior art for page standards |
| fleurytian/awesome-claude-skills (mckinsey-consultant) | MIT | Dummy-page dependency model, per-page generation loop, density standards | Cited prior art |
| ConrayGambit/Strategy-Consultant-5-Consulting-Frameworks | MIT | Per-concept skills (issue trees, MECE, Pareto, so-what, pyramid) | Cited prior art |
| digital-stoic-org/agent-skills (build-storyline) | MIT | Minimal storyline mechanics | Cited prior art |
| anthropics/skills (docx/pptx/xlsx/pdf) | Apache-2.0 (per-skill LICENSE.txt) | Document toolchain precedent | Toolchain reference only |
| obra/superpowers | MIT | Methodology-as-skill-pack with verification gates | Pattern reference |

Nothing in this kit reproduces text from these projects. Why we authored rather than
vendored: the deepest methodology repo is unlicensed; the MIT ones are thin
per-concept scaffolds or renderer-dependent deck tooling; and the kit's constitution
requires reviewed, self-contained skill content whose scripts are never executed
without explicit approval. The gaps nothing covers — dot-dash loop, syndication gates,
workplan matrix, SteerCo discipline — are authored fresh here.

## Kit tie-ins

- Strategy records: the governing thought maps to the objective; hypotheses become
  strategies; metrics/measures carry the evidence (OGSM one-pager template).
- Documents: `storyline-deck` (board papers), business cases, QBR — all via
  `cos-templates`; branding via `cos-brand` when configured.
- Decisions: every gate outcome and steering decision is a candidate `decision`
  record; recording never performs external transactions.
