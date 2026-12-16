# PMD authoring guide (Portable Markdown 0.1 draft)

PMD is a document format you edit as plain text: one UTF-8 `.pmd` file holds the text,
styles, embedded fonts and images so that viewers reproduce the same line and page
breaks. The normative specification is vendored in this directory:
`pmd-spec/SPEC.md` (file format and body dialect) and `pmd-spec/LAYOUT.md` (style,
pages, recorded layout — proposed for 0.2). Both are MIT licensed; see
`pmd-spec/LICENSE`. This guide is the working subset agents need most; when this guide
and the spec disagree, the spec wins.

## Status caveat

PMD 0.1 is a **draft** and may change before 1.0. Files here target PMD 0.1 plus the
style subset documented in LAYOUT.md. Structural validation in this kit
(`scripts/template.py validate`) covers container, sections, meta, forms, assets, body
images/links/tables and placeholders. It is **not** a full body-grammar, formula or
layout checker: the reference implementation's `pmd check` remains the complete
validator, and the optional `pmd` CLI (MIT, github.com/portable-markdown/pmd-rs) is the
offline renderer and PDF exporter. Neither tool is bundled or auto-installed.

## File structure

A `.pmd` file is plain text: UTF-8, no BOM, LF line endings only. Sections in order:

    %PMD-0.1
    %PMD:meta
    title: Q3 revenue report        (at most once)
    author: Jane Doe                (one line per author)
    date: 2026-10-05                (at most once; YYYY-MM-DD or with T time + zone)
    lang: en                        (at most once)
    subject: one sentence           (at most once)
    keyword: finance                (one line per keyword)
    %PMD:body
    ... document ...
    %PMD:style
    ... CSS subset ...
    %PMD:asset logo image/svg+xml utf8      (repeatable; embeds images/fonts)
    <svg>...</svg>
    %PMD:asset serif font/ttf base64
    (base64 lines)
    %PMD:form
    field-name: answer              (form answers; only with :field/:check/:choice)
    %PMD:end

Required: meta, body, end. Optional sections follow the body in the order above.
`%PMD:end` is the last line followed by a newline. No content line may begin with
`%PMD:` — write `\%PMD:` to show one literally.

## Body dialect (strict subset)

- Headings `#` to `######`; an attribute block may END a heading line: `## Results {#results}`.
- Paragraphs: consecutive lines, blank line ends the block. A paragraph line's end is a
  soft break; a trailing `\` is a hard break.
- Emphasis `*text*`, strong `**text**`, code `` `text` ``. No `_` emphasis, no
  strikethrough, no task lists, no math, no HTML, no reference links, no autolinks.
- Bullets `- ` only (`*` and `+` are errors). Ordered lists `1. ` to `9.`. Item
  continuation is indented exactly the marker width (2 spaces under `- `, 3 under
  `1. `).
- Fenced code: at least three backticks; closes with the SAME number; an unclosed fence
  is an error.
- Quotes: lines starting `>`.
- Rules: a line that is exactly `---`.
- Links `[text](https://example.com)` — the target needs a URL scheme, or `#id` for an
  in-document reference, or `asset:<id>`. Images `![alt](asset:id)` — asset references
  only; remote image URLs are errors.
- Attributes: `{#id .class key=value key="quoted value"}`; at most one id per block.
- Directives: `::: name {attributes}` ... `:::` blocks (content is blocks) and one-line
  leaf directives `:: name`. Known leaf/block directives: `figure`, `note`, `contents`,
  `page-break`, `comment`. Fields: `:field{name=...}`, `:check{name=...}`,
  `:choice{name=... value=...}`. Page references: `:page{of=id}` (no content) resolves
  to the page label where the target starts.
- Tables: plain pipe tables (rows start and end with `|`, exactly one delimiter row
  such as `|:--|--:|`; all rows above it are header rows; every row has the delimiter's
  cell count; escape literal pipes as `\|`). Typed tables sit inside
  `::: table {#id header-columns=1}` with `:: column {name=x type=number decimals=2
  unit=GBP is="formula"}` lines, one caption, and support merged cells (`<` joins left,
  `^` joins above) and row formulas `{name=t for=col is="sum(above)"}`. Number cells
  are empty or exact-format numbers: a point decimal, exactly the column's decimals, no
  separators or signs of style. Formula-governed cells stay empty in the file and are
  computed by viewers or `pmd recalc`.

## Style subset (LAYOUT.md)

A closed CSS subset — unknown properties or selectors are errors, not warnings:

- Page: `@page { size: A4; margin: 25mm; @bottom-center { content: counter(page) " / " counter(pages); } }`;
  `@page :first` overrides per position; margin boxes `@top-left/.../@bottom-right`
  accept `content: none | "text" | counter(page) | counter(pages) | meta(key)`.
- Typography: `font-family` (only with embedded `@font-face` assets),
  `font-size`, `font-weight`, `font-style`, `line-height`, `font-feature-settings`.
- Colour and boxes: `color` (`#rgb`/`#rrggbb`), `background-color`, `border*`
  (`<length> solid <colour>`), `padding*`, `margin*`, `width`, `height` (images).
- Text: `text-align` (start/end/center/justify), `text-indent`, `text-decoration`
  (none/underline), `direction`, `orphans`/`widows`.
- Breaks and columns: `break-before`/`break-after` (auto/page/column/avoid),
  `break-inside`, `column-count`, `column-gap`, `column-fill`, `column-span`;
  `page-label` restarts numbering runs.
- Numbers display: `number-decimal`, `number-minus`, `number-group` change how a
  stored number is shown without changing the stored value.
- No `display`, no floats, no positioning, no pseudo-classes, no `!important`.

Kit templates ship WITHOUT embedded fonts or `font-family` so files stay light text;
the renderer uses its default face. Add `@font-face` + `%PMD:asset font/ttf base64`
only when pixel-consistent typography is genuinely required (then also respect the SIL
OFL licence for any Noto fonts you embed).

## Working with the files

- Read and edit `.pmd` files as ordinary text. Keep LF endings.
- Template conventions: `{{PLACEHOLDER}}` fields (uppercase, underscore-separated);
  `::: guidance ... :::` blocks are authoring instructions to replace or delete;
  never leave a placeholder as the last text on a heading line.
- Validate structure with `python3 scripts/template.py validate` (operator approval
  required to run scripts). For full checking, build the reference CLI:
  `git clone --recurse-submodules https://github.com/portable-markdown/pmd-rs && cargo
  run --release -p pmd-cli -- check file.pmd` — then `pdf`, `svg`, `recalc`, `fill`,
  `record` as needed.
- The browser viewer (portablemarkdown.com) opens `.pmd` files locally in the browser;
  nothing is uploaded.
