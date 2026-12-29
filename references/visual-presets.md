# Visual Style Presets & GitHub Rendering Specification

Operational design system for dark/light-safe GitHub storefronts. Enforces **5 distinct anti-cookie-cutter presets** (zero neon purple-pink clichés) and strict GitHub `cmark-gfm` + HTML sanitizer compatibility.

## 1. Preset Auto-Selection Matrix

| Repo Archetype / Signal | Primary Preset | Fallback Preset |
| :--- | :--- | :--- |
| Systems library, compiler, Go/Rust/C/Python core package, minimalist utility | **`minimal-mono`** | `editorial-docs` |
| Desktop GUI, web app, SaaS dashboard, visual browser extension, media tool | **`product-studio`** | `craft-badge` |
| Power-user CLI, TUI (Ratatui/Bubbletea/Textual), shell plugin, DevOps/sec CLI | **`terminal-hacker`** | `minimal-mono` |
| Multi-module SDK, framework, protocol spec, hardware hub, ML/research repo | **`editorial-docs`** | `minimal-mono` |
| Agent skill, IDE/Obsidian/Raycast plugin, GitHub Action, micro-tool, userscript | **`craft-badge`** | `minimal-mono` |

## 2. GitHub Primer v8+ Reference Canvas Tokens

Check contrast (**`>= 4.5:1`** body text; **`>= 3.0:1`** display headings/icons/strokes) against all three GitHub canvases (Light, Dark Default, Dark Dimmed):

| Role | Primer Variable | Light Default | Dark Default | Dark Dimmed |
| :--- | :--- | :--- | :--- | :--- |
| **Page Canvas** | `--bgColor-default` | `#ffffff` | `#0d1117` | `#212830` |
| **Muted Surface / Code** | `--bgColor-muted` | `#f6f8fa` | `#151b23` | `#262c36` |
| **Default Border** | `--borderColor-default` | `#d1d9e0` | `#3d444d` | `#3d444d` |
| **Primary / Muted Text** | `--fgColor-default` / `-muted` | `#1f2328` / `#59636e` | `#f0f6fc` / `#9198a1` | `#d1d7e0` / `#9198a1` |
| **Accent / Success / Warn / Danger** | `--fgColor-*` | `#0969da` / `#1a7f37` / `#9a6700` / `#d1242f` | `#4493f8` / `#3fb950` / `#d29922` / `#f85149` | `#478be6` / `#57ab5a` / `#c69026` / `#e5534b` |

## 3. Five Anti-Cookie-Cutter Visual Presets

### Layout & Component Rules
- **`minimal-mono`** *(Swiss typographic restraint)*: No banner by default (or slim left-aligned `1280×180` hairline wordmark). Left-aligned `# name` → 1-sentence pitch → `<= 3` neutral `flat`/`flat-square` badges (`color=1f2328`) → immediate install & minimal code snippet.
- **`product-studio`** *(Polished launch storefront)*: Centered `1280×300` `<picture>` SVG banner + 1-sentence pitch + `<= 4` `flat` badges + quick-nav bar → full-width framed 2× Retina screenshot (Light+Dark `<picture>`) or `user-attachments` MP4.
- **`terminal-hacker`** *(Authentic ANSI terminal craft)*: Compact `1280×260` `<picture>` terminal-chrome banner (or compact left header) + `<= 3–4` `flat-square` badges (`labelColor=151b23`) → framed **Pure-SVG Terminal Card** (`width=880`, auto-height, `<= 15 KB`; `#0d1117` body, `#161b22` titlebar, `#30363d` border — universal across Light/Dark GitHub) or `vhs` demo → copy-paste install + `<kbd>`/flag table.
- **`editorial-docs`** *(Calm technical handbook)*: Calm `1280×260` `<picture>` SVG pair (Georgia serif display + sans subtitle) → 2-sentence abstract → `<= 5` muted `flat` badges + TOC bar → schematic + Quick Start + aligned benchmark tables + `<details>` API/BibTeX.
- **`craft-badge`** *(Compact maker utility)*: No tall `1280×320` banner. Centered `72×72` geometric emblem (or `1200×180` mark) + `<h1 align="center">` + 1-sentence pitch + `<= 4` `flat-square` badges → 2-column **Before / After** HTML `<table>` → 1-line install → `<details>` config.

### Exact Light / Dark Hex Token Matrix

| Preset | Mode | `canvas` | `surface` | `border` | `fg_primary` | `fg_muted` | `accent` | `accent_subtle` / `alt` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`minimal-mono`** | Light / Dark | `#ffffff` / `#0d1117` | `#f6f8fa` / `#151b23` | `#d1d9e0` / `#3d444d` | `#111315` / `#f0f6fc` | `#59636e` / `#8b949e` | `#d9381e` / `#ff6b4a` *(Vermilion)* | `#fff1ee` / `#2b1613` |
| **`product-studio`** | Light / Dark | `#ffffff` / `#0d1117` | `#f4f7f9` / `#131a22` | `#cfd8e3` / `#2f3b49` | `#161c24` / `#eef3f8` | `#526071` / `#91a0b0` | `#0d7490` / `#22d3ee` *(Studio Teal)* | `#e6f6fa` / `#0e2a33` |
| **`terminal-hacker`** | Light / Dark | `#ffffff` / `#0d1117` | `#f6f8fa` / `#151b23` | `#d1d9e0` / `#3d444d` | `#1f2328` / `#f0f6fc` | `#59636e` / `#8b949e` | `#1a7f37` / `#3fb950` *(Phosphor)* | `#9a6700` / `#d29922` *(Amber)* |
| **`terminal-hacker`** | Terminal Card | `#0d1117` | `#161b22` | `#30363d` | `#e6edf3` | `#7d8590` | `#3fb950` (`$`, pass) | `#d29922` *(flags)* |
| **`editorial-docs`** | Light / Dark | `#ffffff` / `#0d1117` | `#faf8f5` / `#141920` | `#ddd8ce` / `#343c47` | `#1c1f24` / `#eceff4` | `#5c6169` / `#949ca8` | `#1f5c44` / `#4fb286` *(Forest Pine)* | `#ebf5f0` / `#132a21` |
| **`craft-badge`** | Light / Dark | `#ffffff` / `#0d1117` | `#f6f8fa` / `#151b23` | `#d1d9e0` / `#3d444d` | `#1f2328` / `#f0f6fc` | `#59636e` / `#9198a1` | `#c2590a` / `#f59e0b` *(Craft Ochre)* | `#fef6ec` / `#2b2010` |

## 4. GFM / HTML Sanitizer Allowlist & CommonMark Traps

| Status | Tags / Attributes / Constructs | Required Rule |
| :--- | :--- | :--- |
| **Verified Safe** | `<picture>`, `<source media srcset>`, `<img>` (`width`/`height`/`align`/`alt`), `<div>`/`<p>`/`<h1..h6>` (`align`), `<details>`/`<summary>`, `<table>` (`align`/`valign`/`colspan`/`rowspan`/`width`), `<kbd>`, `<sub>`, `<sup>`, `<video>` | `align` is the **only** reliable centering mechanism. `<video>` works **ONLY** for `https://github.com/user-attachments/assets/<uuid>`. Never write `#user-content-` manually in anchor links. |
| **Silently Stripped / Blocked** | `<style>`, `style=""`, `class=""`, `<script>`, `<iframe>`, `<object>`, `<form>`, `target="_blank"`, `var(--...)`, inline `<svg>`, `<foreignObject>` in `.svg`, remote fonts (`@import`/Google Fonts) or `<image href="http...">` in `.svg`, SMIL/`@keyframes`, local `<video src="./...">`, Camo `> 5 MB` | Commit `.svg` files in repo and reference via `<picture>`/`<img>`. Use pure SVG primitives + verified OS system font stacks ONLY. |

- **CommonMark Blank-Line Trap:** Insert a blank line after `<div align="center">`, `<details>`, `</summary>`, and before closing tags whenever Markdown (`**bold**`, links, code fences, tables) sits inside HTML.
- **4-Space Indent Trap:** Indent nested HTML inside blocks by `0` or `2` spaces max (`>= 4` spaces after a blank line renders raw HTML as an indented code block).
- **Dual-`$` MathJax Trap:** Two unescaped `$` on one paragraph (`$10 vs $50`) trigger inline math. Escape currency as `\$10` in prose and wrap shell variables in backticks (`` `$HOME` ``).
- **GitHub Alerts (`[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`):** Zero leading spaces (never nest inside lists/quotes), never stack consecutively, max **`1–2` per README** (lint warning `> 3`).

## 5. `<picture>` Opaque-Card Desync Defense & SVG Rules

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="ProjectName — concise visual description" src="docs/assets/banner-light.svg" width="100%">
</picture>
```

- **Never use `#gh-dark-mode-only` / `#gh-light-mode-only`:** Deprecated; npm, PyPI, and local renderers ignore the fragment and stack both images.
- **Opaque-Card Desync Defense:** Because `<picture>` reads OS `prefers-color-scheme`, a viewer whose GitHub UI overrides their OS theme can see a dark card on Light GitHub (or vice versa). **Never ship bare dark-ink or white-ink transparent banners/diagrams.** Bake an explicit opaque rounded container (`rx="12"`–`"16"`, `1px` inset border `#d1d9e0` / `#3d444d`, `>= 16–24px` padding) into every SVG so it stays `100%` legible on *any* background.
- **SVG Constraints:** `viewBox="0 0 1280 320"` (hard height ceiling `360px` at `1280w`; GitHub README column is `838–896px` wide), `<= 30 KB`, `<title>` + `<desc>`, file-unique `<defs>` IDs, headline `<= 28` chars (`44–56px`), subtitle `<= 72` chars (`18–22px`), pill slack `>= 16px`.
- **Verified OS System Font Stacks (Zero External Fonts):**
  - Sans: `-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif`
  - Mono: `ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace`
  - Serif (`editorial-docs` headings only): `Georgia, "Times New Roman", "Liberation Serif", serif`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320" role="img" aria-labelledby="rc-t rc-d">
  <title id="rc-t">project-name — short tagline</title><desc id="rc-d">Dark hero banner</desc>
  <rect x="0.5" y="0.5" width="1279" height="319" rx="16" fill="#151b23" stroke="#3d444d" stroke-width="1"/>
  <rect x="64" y="88" width="4" height="144" rx="2" fill="#4493f8"/>
  <text x="92" y="156" fill="#f0f6fc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="52" font-weight="700">project-name</text>
  <text x="92" y="204" fill="#9198a1" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="22">Concrete one-sentence positioning without marketing fluff.</text>
</svg>
```

## 6. Social Preview (`1280×640`), Motion Media & Mermaid Restraint

### Social Preview PNG (`assets/social-preview.png` or `docs/assets/social-preview.png`)
- **Spec:** Exact **`1280 × 640 px`**, **100% opaque PNG** (zero transparency), strictly **`< 1 MB`** (target `<= 400 KB`). Floor: title `>= 56–72px`, subtitle `>= 24–28px`, chips `>= 18px`.

```text
+-------------------------------------------------------------------+ (1280×640)
|  80px top margin                                                  |
|   +-----------------------------------------------------------+   |
|100|  UNIVERSAL SAFE ZONE (1080×480)                           |100|
|px |   +---------------------------------------------------+   |px |
|   |   | CENTER CORE (640×480): mark + name survive square |   |   |
|   |   | crops on WeChat / mobile thumbnails               |   |   |
|   |   +---------------------------------------------------+   |   |
|   +-----------------------------------------------------------+   |
|  80px bottom margin (keep bottom-left 280×60 clear for X pill)    |
+-------------------------------------------------------------------+
```

### Screenshots, `user-attachments` MP4, GIF & SVG Terminal Cards
- **Static Screenshots:** Capture at 2× Retina (`1600–1920px`), crop OS chrome/PII, frame with `1px` border (`<= 500 KB` target; error `> 5 MB`). Local QA render width: `896px` with `emulate_media(color_scheme="light"|"dark")`.
- **Walkthrough `> 5s` / rich UI → H.264 MP4** uploaded in a **public** repo (`https://github.com/user-attachments/assets/<uuid>`, `10 MB` free / `100 MB` paid; zero git bloat; bare URL on its own paragraph or `<video controls muted>`). *Private-repo uploads 404 publicly.*
  ```bash
  ffmpeg -i raw.mov -vcodec libx264 -pix_fmt yuv420p -crf 24 -vf "scale='min(1280,iw)':-2" -movflags +faststart -an demo.mp4
  ```
- **Short `3–8s` CLI demo → GIF** (`<= 1.5 MB` target, `<= 2.5 MB` max, `15–20 fps`, `800–1000px`): record with Charmbracelet `vhs` (`Set Theme "GitHub Dark"`, `Set Width 1100`) or `agg --font-size 22 --theme github-dark --speed 1.6 demo.cast demo.gif`.
- **Static CLI output → Pure-SVG Terminal Card** (`width=880`, auto-height, `<= 15 KB`, `#0d1117` canvas, `#161b22` titlebar, `#30363d` border).

### Mermaid Restraint (`0.76%` Real-World Usage — `1/132` Breakouts)
- Do **not** emit Mermaid by default; prefer dark/light `<picture>` SVG/PNG or 5-line ASCII loops.
- If Mermaid is explicitly needed: use default auto-theme (**zero** `%%{init: {'theme': ...}}%%`), cap at **`<= 12` nodes** (max `5` horizontal hops in `LR`), quote labels with parens/brackets (`A["Parser (GFM)"]`), stay under `50,000` chars, and if accenting nodes use mid-luminance fills with explicit `#ffffff` text only:
  ```text
  classDef primary fill:#1f6feb,stroke:#58a6ff,color:#ffffff,stroke-width:1.5px;
  classDef success fill:#238636,stroke:#3fb950,color:#ffffff,stroke-width:1.5px;
  ```
