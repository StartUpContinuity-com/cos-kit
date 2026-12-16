# Branding guide

How COS Kit captures a user's brand and applies it to document styling, with the
sources behind every rule. The kit's rule: **offline, consent-gated, cited**. The
script never fetches anything; the user or the agent (with explicit approval for that
one fetch) retrieves website material to local files first.

## Extraction ranking (website input)

When a user provides a website link, retrieve the homepage HTML and its main
stylesheets locally, then extract in this order of trust:

1. **CSS custom properties with colour values** — design systems name their own
   tokens (`--brand-primary`, `--color-accent`); surface them verbatim and role-map
   by name. Resolve `var()` indirection inside `:root` before ranking.
2. **`<meta name="theme-color">`** — collect all of them; the attribute carries a
   `media` attribute for variants (WHATWG HTML standard, "Standard metadata names" as
   documented by MDN).
3. **Web app manifest** — `<link rel="manifest">` JSON's `theme_color` and
   `background_color` (W3C App Manifest spec); the HTML meta overrides the manifest.
4. **Favicon / logo dominant colour** — professional brand APIs derive palette from
   logo imagery; prefer the declared `<link rel="icon">` asset over screenshots.
5. **Colour frequency** — count every `#hex`/`rgb()`/`hsl()` across stylesheets and
   filter neutrals (white/black/greys) out of the brand-hue ranking.
6. **Brand name** — `og:site_name`, `application-name`, logo `alt`, `<title>`.

Known limits, stated honestly: client-rendered (SPA/CSS-in-JS) sites expose nothing
to static parsing — ask for a CSS file or document examples instead; real font
extraction needs `@font-face` declarations in shipped CSS; **tone of voice cannot be
scraped** — author it with the user in conversation. Watch light/dark palette
variants, and aggregate across all linked stylesheets (variables may live in any
bundle). Only fetch the URL the user gave; arbitrary-fetch pipelines are an SSRF
hazard, so review redirect targets with the user.

This ranking matches published open-source practice: OpenBrand (MIT,
github.com/tight-studio/OpenBrand) derives identity from theme-color -> manifest ->
logo imagery; the RavenClaude `brand-extraction` skill codifies the same colour
strategy; dembrandt (MIT) shows what the headless-browser path adds (computed styles
for SPA sites) — which this kit deliberately does not do.

## CSS input

`scripts/brand.py css FILE` (stdlib parser) extracts custom properties, colour
frequency (hex/rgb/hsl) and `font-family` lists, and drafts `branding.json`. For
heavy production use, tinycss2 (BSD-3-clause) is the tolerant CSS parser of record in
the wider ecosystem; cssutils (LGPL-3.0) is the DOM-style fallback. The kit ships no
third-party parser dependency — the stdlib subset is enough for brand tokens.

## Office document input

Document themes follow ECMA-376: the theme part lives at `word/theme/theme1.xml` or
`ppt/theme/themeN.xml` and carries the colour scheme slots (dk1/lt1/dk2/lt2/
accent1-6/hlink/folHlink) plus a font scheme with exactly one **major (heading)** and
one **minor (body)** font. `scripts/brand.py theme FILE.docx|.pptx` reads it with the
standard library and drafts `branding.json` from the accent slots and the font pair.
PDFs carry no theme (colours/fonts appear only as content-stream operators); ask for
the source Office file instead of scraping PDFs.

## The palette contract and the tokens it replaces

`branding.json` palette keys map onto the eight default colour tokens of the
`cos-templates` style block:

| Palette key | Role | Default token |
|---|---|---|
| accent | note border, primary identity | `#2e6e5a` |
| accent-soft | note background tint | `#eef5f2` |
| marker | guidance border | `#b8901f` |
| marker-soft | guidance background tint | `#fff8ea` |
| marker-ink | guidance text | `#6a5200` |
| rule | table rules, strong ink | `#333333` |
| muted | captions, quotes | `#555555` |
| chrome | running header/footer | `#666666` |

## Accessibility guardrails (WCAG 2.x)

Contrast ratio = `(L1 + 0.05) / (L2 + 0.05)` where L is relative luminance
`L = 0.2126·R + 0.7152·G + 0.0722·B` with sRGB linearisation (`c/12.92` if
`c <= 0.04045`, else `((c+0.055)/1.055)^2.4`). Thresholds: **4.5:1** normal text
(AA, technique G18), **3:1** large text (>=18pt or >=14pt bold) and non-text
elements (SC 1.4.11). Ratios are not rounded; brand identity does **not** exempt
body text from the rule. When a brand colour fails as text ink, use the passing
variant and tell the user what was substituted — never silently ship sub-threshold
documents. Source: W3C, "Understanding SC 1.4.3 Contrast (Minimum)" (WCAG 2.2) and
technique G18.

## Formats and prior art

The `branding.json` profile is deliberately minimal; richer open formats exist if the
user wants interoperability: AdCP `brand.json` (Apache-2.0, canonical colour roles +
fonts + tone, `/.well-known/brand.json`), brandspec `brand.yaml` (MIT, DTCG tokens),
`brand.md` (MIT). Prior-art skills: Anthropic's `brand-guidelines` skill (apply-side;
anthropics/skills README declares its doc skills Apache-2.0 — verify per-file before
redistributing anything from it), OpenBrand's agent skill (MIT, capture-side),
RavenClaude `brand-extraction` (ranking reference). None of the capture-side tools
fills the offline, stdlib-only, contract-driven niche this kit needs — hence
`scripts/brand.py`.

## Where the profile lives

Save the reviewed profile as `branding.json` in the kit config directory
(`~/.local/cos-kit/config/branding.json`) so later documents and other agents pick it
up. The `apply` command never edits library templates in place — always a working
copy — and the kit's skill-import integrity model means branded copies are user
files, not kit content.
