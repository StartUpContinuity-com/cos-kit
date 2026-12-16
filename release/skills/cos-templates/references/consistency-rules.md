# Consistency rules for produced documents

These rules are mandatory for every document produced from the template library. They
exist so that readers get the same discipline regardless of which harness produced the
document.

## Truth discipline

1. Never invent facts, figures, dates, names or approvals to fill a `{{PLACEHOLDER}}`.
   Fill with evidence, or leave the placeholder visible and list the open questions at
   the end of your reply.
2. Numbers state their source: COS Kit record IDs (`context`, `show`, `list` output),
   or a named external source with its as-of date. Restating memory as fact is not
   acceptable.
3. Benefits and goals are SMART: specific, measurable, agreed, realistic, time-bound.
   "Improve efficiency" is not a benefit; "cut invoice cycle time from 12 to 6 working
   days by Q3, measured from the finance system" is.

## Ownership and decisions

4. Every risk, issue, action, dependency, benefit and initiative names exactly one
   owner. Shared ownership is no ownership.
5. Decisions are recorded where they live: significant decisions get a decision record
   (ADR) and, where one exists, a COS Kit `decision` record against the relevant
   finding. Recording a decision never performs an external transaction.
6. Every document names a decision owner or approver and the date the decision is
   sought. A document without an ask is a memo.

## Status vocabulary (fixed)

7. Project status: `planned`, `active`, `blocked`, `complete`, `cancelled` (matches COS
   Kit project records).
8. Decision outcomes: `approve`, `reject`, `more-evidence`.
9. RAG: `green` (on track), `amber` (recoverable deviation with a stated action),
   `red` (objective at risk without intervention). Definitions are stated in the
   document when RAG is used. Stale or missing data is `unknown`, never green.
10. RAID item status: `open`, `in-progress`, `closed`; assumptions additionally
    `validated` or `broken` (a broken assumption becomes an issue or a risk).

## Format discipline

11. Dates are ISO `YYYY-MM-DD`. Currency states its code (GBP by default in this kit).
    Units are stated once per column or sentence.
12. Keep template section order and heading levels. Replace non-applicable sections
    with "Not applicable — <reason>"; never delete headings.
13. Replace every `{{PLACEHOLDER}}` or leave it visibly unfilled; never ship a document
    with silent gaps. Remove `::: guidance` blocks from produced documents.
14. Keep tables' column order and units from the template; add rows, not columns.
15. Update the `%PMD:meta` block: real title, real `author` (the user or team, never
    the agent), real `date`, accurate `subject`; add `keyword` lines as appropriate.
16. The provenance note at the end of each template stays in produced documents (it is
    the document's structural citation), with the template id and version.

## Review discipline

17. Before handing a document back: re-read it against the template's quality rules,
    confirm every placeholder is either filled with evidence or listed as an open
    question, and confirm every table cell count still matches its header.
18. If the user's request conflicts with a template's structure, follow the user, and
    note the deviation in your reply — the library serves the work, not the reverse.
