# GitHub Rendering & Visual Systems Technical Specification

- **Document ID**: `repo-craft/research/03-github-rendering-and-visual-spec`
- **Role**: Authoritative rendering, dark/light safety, visual asset engineering, preset design, and automated lint specification for `repo-craft`
- **Target Consumers**: AI coding agents generating READMEs & SVGs, automated SVG/PNG generators, `audit_readme.py` static/visual linter, and the local GitHub preview renderer
- **Verification Basis**: GitHub Docs (`docs.github.com`), `cmark-gfm`, GitHub `html-pipeline` / Selma sanitization rules, `@primer/primitives` (v8+ current and v7 classic tokens), GitHub Camo proxy constraints, and Mermaid GitHub integration

---

## 1. GitHub Flavored Markdown (GFM) & HTML Sanitizer Spec

GitHub does **not** render raw HTML directly from Markdown. Every `README.md` passes through a strict pipeline:

```text
README.md
  → cmark-gfm (CommonMark + GFM extensions: tables, task lists, strikethrough, autolinks, alerts, math)
  → HTML Sanitization Allowlist (html-pipeline / Selma)
  → DOM ID Prefixing (id/name → user-content-*)
  → Asset Proxy Rewriting (external images → camo.githubusercontent.com)
  → Primer .markdown-body CSS Scope
```

Any markup outside the allowlist is **silently stripped or neutralized**—often leaving broken layouts or naked text with zero error feedback to the author.

### 1.1 Verified Safe HTML Allowlist for READMEs

Only rely on tags and attributes proven stable across GitHub desktop, mobile web, and iOS/Android clients:

| Category | Allowed Tags | Reliable Attributes | Practical README Usage & Notes |
| :--- | :--- | :--- | :--- |
| **Theme-Aware Media** | `<picture>`, `<source>` | `media`, `srcset` | Official light/dark image switcher (`prefers-color-scheme`). Must end with a fallback `<img>`. |
| **Images** | `<img>` | `src`, `alt`, `width`, `height`, `align`, `loading` | Use numeric `width="800"` or `width="100%"` for crisp Retina scaling. Always include meaningful `alt`. |
| **Layout & Alignment** | `<div>`, `<p>`, `<span>`, `<br>`, `<hr>` | `align="center\|left\|right"` (on `div`, `p`, `h1`–`h6`) | `align` is the **only** reliable centering mechanism because `style` and `class` are stripped. |
| **Disclosure / Folding** | `<details>`, `<summary>` | `open` (on `<details>`) | Collapsible FAQs, long CLI flags, benchmark tables, or changelogs. Leave a blank line after `</summary>`. |
| **Tables** | `<table>`, `<thead>`, `<tbody>`, `<tfoot>`, `<tr>`, `<th>`, `<td>`, `<caption>` | `align`, `valign`, `colspan`, `rowspan`, `width` | Use HTML tables for multi-column screenshot grids, side-by-side comparisons, or cells requiring `<br>` / lists. |
| **Inline Semantics** | `<a>`, `<kbd>`, `<sub>`, `<sup>`, `<code>`, `<pre>`, `<strong>`, `<em>`, `<del>`, `<ins>`, `<mark>`, `<abbr>`, `<samp>`, `<b>`, `<i>`, `<small>` | `href` (safe schemes: `http`, `https`, `mailto`, relative), `id`, `name`, `title` | `<kbd>Ctrl</kbd>+<kbd>K</kbd>` for keybindings; `<sub>` for image captions under centered screenshots. |
| **Headings & Lists** | `<h1>`–`<h6>`, `<ul>`, `<ol>`, `<li>`, `<dl>`, `<dt>`, `<dd>` | `align` (headings), `start`, `type` (`ol`) | Use `<h1 align="center">` only in centered hero presets; prefer standard Markdown `##` for all body sections. |
| **Video (Restricted)** | `<video>` | `src`, `width`, `controls`, `muted`, `autoplay`, `loop` | **ONLY works for `https://github.com/user-attachments/assets/<uuid>` URLs.** Relative repo paths are blocked. |

> **Anchor Prefixing Quirk (`user-content-`)**: GitHub prefixes every generated heading `id` and every custom `<a id="foo">` / `<a name="foo">` in the rendered DOM with `user-content-` (e.g., `id="user-content-foo"`). Same-document Markdown links `[Jump](#foo)` work seamlessly because GitHub's frontend router resolves `#foo` → `#user-content-foo`. Do **not** manually write `#user-content-foo` in Markdown links (that breaks local viewers and non-GitHub renderers).

### 1.2 What GitHub Silently Strips, Blocks, or Breaks

Agents and generators **MUST NEVER** emit the following constructs in `README.md` or referenced SVGs:

| Construct | Context | Exact GitHub Failure Mode | Required Alternative |
| :--- | :--- | :--- | :--- |
| `<style>...</style>` | Markdown | Entire tag and contents stripped. | Use Primer-compatible HTML (`align`, `<table>`, `<sub>`) or self-contained SVGs via `<img>`. |
| `style="..."` | Markdown | Attribute silently stripped from every tag. | Use `width="..."`, `height="..."`, `align="..."`, or bake styling inside SVG graphics. |
| `class="..."` | Markdown | Stripped from user HTML to protect Primer UI integrity. | Never depend on CSS classes in Markdown. |
| `<script>`, `<iframe>`, `<object>`, `<embed>`, `<form>` | Markdown | Completely stripped for XSS defense. | Static visual + link to hosted live demo / playground. |
| `target="_blank"` on `<a>` | Markdown | Intentionally stripped by sanitizer (UX consistency + anti-tabnabbing). | Omit `target`; never waste bytes emitting it. |
| CSS variables (`var(--...)`) | Markdown | Stripped along with `style`. | Use explicit Primer hex tokens inside separate light/dark SVGs. |
| Inline `<svg>...</svg>` | Markdown | **Completely stripped** (leaving empty space or raw `<text>` leakage). | Commit `.svg` file in repo (e.g., `docs/assets/banner-light.svg`) and embed via `<picture>` / `<img>`. |
| `<foreignObject>` inside `.svg` | SVG via `<img>` | Blocked/stripped by browser `<img>` isolation & sanitization pipelines; breaks rendering across Safari/Chrome/GitHub. | Use pure SVG primitives (`<rect>`, `<path>`, `<text>`, `<tspan>`, `<g>`). |
| External Fonts (`@import`, `<link>`, remote `@font-face`) | SVG via `<img>` | **Hard-blocked** by browser single-file `<img>` security boundary, CSP, and Camo proxy. Silently falls back to Arial/Times New Roman, causing text clipping. | Use verified OS system font stacks (Section 3.1) or convert bespoke logos to `<path>` outlines. |
| External `<image href="https://...">` inside `.svg` | SVG via `<img>` | Blocked inside `<img>` context (subresources cannot be fetched). | Inline vector geometry only; never chain external URLs inside an SVG. |
| CSS `@keyframes` / SMIL `<animate>` / `:hover` | SVG via `<img>` | `:hover` and JS cannot cross the `<img>` isolation boundary; animations are stripped by static renderers and violate `prefers-reduced-motion`. | Keep README SVGs static and crisp; use `user-attachments` MP4 or small GIFs for motion demos. |
| External image hosts `> 5 MB` or slow APIs | Camo proxy | `camo.githubusercontent.com` enforces a default **5 MB `CAMO_LENGTH_LIMIT`**, aggressive caching, and short upstream timeouts (`504 Gateway Timeout` on slow Shields.io / dynamic stats cards). | Commit static visuals inside the repository; limit external dynamic badges to fast, reliable endpoints. |
| Local `<video src="./demo.mp4">` | Markdown | Blocked/ignored by GitHub sanitizer (renders blank or broken tag). | Upload MP4 via GitHub web UI to obtain `https://github.com/user-attachments/assets/<uuid>`. |

### 1.3 CommonMark HTML Block Parsing Traps

Three recurring Markdown bugs corrupt agent-generated READMEs:

1. **The Blank-Line Rule inside HTML Blocks (CommonMark Type 6)**:
   If Markdown syntax (`**bold**`, `[link](url)`, `` `code` ``, fenced blocks, tables) appears inside `<div align="center">`, `<details>`, or `<td>` **without an intervening blank line**, the parser treats it as literal plain text.
   ```markdown
   <!-- WRONG: renders literal "**Quick Start**" -->
   <details>
   <summary>Quick Start</summary>
   **Install** with `npm i foo`.
   </details>

   <!-- RIGHT: blank line after </summary> switches parser back to Markdown -->
   <details>
   <summary>Quick Start</summary>

   **Install** with `npm i foo`.

   </details>
   ```
2. **4-Space Indentation inside HTML Blocks**:
   Indenting nested HTML tags by 4+ spaces after a blank line triggers CommonMark's *indented code block* rule, rendering raw `<img ...>` source text instead of an image. Keep nested HTML inside `<div align="center">` indented by **0 or 2 spaces max**.
3. **MathJax Dollar Sign (`$`) Collision**:
   GitHub renders `$...$` as inline MathJax. Two unescaped currency symbols in the same paragraph (e.g., `Costs $10/mo vs $50/mo`) turn everything between them into broken italic math!
   - Escape currency as `\$10` in prose, or wrap shell variables in backticks (`` `$HOME` ``).
   - For real inline math, never put interior spaces (`$x^2$`, not `$ x^2 $`); use `` $`a_1 + b_2`$ `` when LaTeX underscores conflict with Markdown italics.

### 1.4 GitHub Alerts Syntax & Usage Rules

GitHub natively renders five semantic blockquote alerts with Primer icons and themed left-border stripes:

```markdown
> [!NOTE]
> Useful context that users should know, even when skimming.

> [!TIP]
> Optional advice or workflow shortcut for better results.

> [!IMPORTANT]
> Key requirement necessary for users to succeed.

> [!WARNING]
> Urgent caveat requiring immediate attention to avoid failure.

> [!CAUTION]
> Advises about irreversible or destructive risks.
```

| Alert Type | Semantic Role | Light Accent | Dark Accent |
| :--- | :--- | :--- | :--- |
| `[!NOTE]` | Neutral informational context | `#0969da` | `#4493f8` |
| `[!TIP]` | Best practice / productivity shortcut | `#1a7f37` | `#3fb950` |
| `[!IMPORTANT]` | Prerequisite / critical compatibility note | `#8250df` | `#ab7df8` |
| `[!WARNING]` | Breaking change / deprecation / non-obvious trap | `#9a6700` | `#d29922` |
| `[!CAUTION]` | Data loss / security / destructive command warning | `#cf222e` | `#f85149` |

**Hard Structural Rules (Verified on `docs.github.com`)**:
- **Never nest alerts** inside bulleted lists, numbered lists, or other blockquotes (indentation breaks detection and renders raw `[!NOTE]` text).
- **Zero leading whitespace** before `> [!TYPE]`.
- **Never stack alerts consecutively** without body prose or a heading between them.
- **Scarcity budget**: Max **1–2 alerts per README** (hard lint warning at `> 3`). Overusing alerts destroys scannability and looks like AI-generated filler.
  - **Use for**: OS/runtime prerequisites (`[!IMPORTANT]`), destructive migration/reset warnings (`[!CAUTION]`), major API breaking changes (`[!WARNING]`), non-obvious one-liner shortcuts (`[!TIP]`).
  - **Avoid for**: Marketing slogans, feature lists, welcome messages, or replacing regular headings.

---

## 2. Dark Mode & Light Mode Safety Rules

Over half of GitHub's developer audience browses in Dark Default or Dark Dimmed. Treating dark mode as an afterthought is the single fastest way to make a repository look broken.

### 2.1 `<picture>` Theme Switching vs. Legacy `#gh-dark-mode-only`

**Canonical Standard (MANDATORY)**:
Always use the HTML5 `<picture>` element with both `dark` and `light` `<source>` media queries plus a fallback `<img>`:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="Project Name — concise visual description" src="docs/assets/hero-light.svg" width="100%">
</picture>
```

| Aspect | `<picture>` + `prefers-color-scheme` | Legacy `#gh-dark-mode-only` / `#gh-light-mode-only` |
| :--- | :--- | :--- |
| **GitHub Status** | **Officially recommended standard** | **Officially deprecated** |
| **Cross-Platform Portability** | Works cleanly on GitHub, GitLab, npm, PyPI, RSS, IDE previews (always displays **1** image via fallback `<img>`). | **Broken outside GitHub**: npm, PyPI, local Markdown previews, and aggregators ignore the hash and render **both images stacked**. |
| **Fallback Behavior** | Deterministic via `<img src="...-light.svg">` (light canvas is default on npm/PyPI/docs sites). | No clean fallback. |
| **Known Edge Case** | Evaluates browser/OS `prefers-color-scheme`; if a user manually sets GitHub Appearance to *Light* while their OS is *Dark* (or vice versa), the opposite `<source>` can match. | Historically coupled to GitHub's `data-color-mode` CSS, but deprecated and non-portable. |

#### Defense-in-Depth Rule (Eliminating the OS-vs-GitHub Theme Desync)
Because `<picture>` can occasionally serve a dark asset on a light GitHub page (or light on dark) when a viewer's GitHub Appearance override disagrees with their OS theme:

1. **Never rely on transparent backgrounds with bare black or bare white ink** for banners, architecture diagrams, or hero cards.
2. **Give every generated SVG banner/card an explicit opaque rounded container** (`rx="12"`, subtle `1px` border, deliberate inner padding).
   - Light asset: `#f6f8fa` or `#ffffff` card with `#d1d9e0` border and dark ink `#1f2328`.
   - Dark asset: `#151b23` or `#0d1117` card with `#3d444d` border and bright ink `#f0f6fc`.
   - **Result**: On matching themes, the card integrates seamlessly with GitHub Primer. Even on a mismatched OS/GitHub theme, the framed card remains **100% legible and intentional**—zero invisible text!
3. **Never rely on `@media (prefers-color-scheme: dark)` inside a *single* SVG** instead of a `<picture>` pair: it suffers the exact same OS-vs-UI desync, fails in static rasterizers/PyPI/npm, and prevents deterministic single-theme snapshot testing.

### 2.2 Preventing the #1 Visual Disaster on GitHub

> **The Disaster**: Black-line diagrams, Matplotlib charts, Excalidraw exports, or dark-wordmark logos exported as transparent PNG/SVG become **completely invisible** against GitHub Dark Default (`#0d1117`) and Dark Dimmed (`#212830`). Equally, white-text transparent logos vanish on GitHub Light (`#ffffff`).

Enforce these **4 non-negotiable visual safety laws**:

1. **Zero Bare-Ink Transparent Diagrams**:
   Every diagram or chart must EITHER:
   - Be emitted as an explicit Light + Dark `<picture>` pair, **OR**
   - Bake an opaque rounded card surface (`#ffffff` / `#f6f8fa`, `16–24px` padding, `1px solid #d1d9e0`, `rx="12"`) into a single universal asset.
2. **Framed Screenshots Prevent Edge Bleed**:
   - A light-mode app screenshot on GitHub Light (`#ffffff`) looks like floating unaligned widgets unless bordered.
   - A dark-mode terminal screenshot on GitHub Dark (`#0d1117`) dissolves invisibly into the page canvas unless bordered.
   - Always frame screenshots with a crisp `1px` edge border (`#d1d9e0` / `#3d444d`) or a subtle studio backdrop pad.
3. **WCAG Contrast Floor Across All 3 GitHub Canvases**:
   - Body labels, captions, code snippets, axis ticks: **`>= 4.5:1`** contrast ratio.
   - Display headings (`>= 24px bold`), icons, diagram strokes, borders: **`>= 3.0:1`** contrast ratio.
4. **Dual-Safe Single-File Icons/Badges (When `<picture>` Is Impractical)**:
   If an icon/logo must ship as a single transparent file (e.g., inside an inline table cell), place the mark inside a solid rounded squircle badge (`rx="12"`, brand fill + white glyph) or keep stroke/fill luminance in the dual-safe mid-band (`0.22 <= L <= 0.55`) with a subtle contrasting keyline.

### 2.3 Authoritative GitHub Primer Color Reference

GitHub updated its `@primer/primitives` neutral palette in Primer v8+ (currently deployed on `github.com`), slightly shifting several classic v7 hex values. Both our SVG generator and local preview renderer should target **Primer v8+ (Current)** while our linter checks contrast against **both** v8+ and classic v7 canvases (`#0d1117`, `#212830`, `#22272e`, `#ffffff`).

| Semantic Role | Primer CSS Variable | Light Default | Dark Default | Dark Dimmed | Classic v7 Reference (Light / Dark / Dimmed) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Page Canvas** | `--bgColor-default` | `#ffffff` | `#0d1117` | `#212830` | `#ffffff` / `#0d1117` / `#22272e` |
| **Muted Surface / Code Block** | `--bgColor-muted` | `#f6f8fa` | `#151b23` | `#262c36` | `#f6f8fa` / `#161b22` / `#2d333b` |
| **Inset Surface** | `--bgColor-inset` | `#f6f8fa` | `#010409` | `#151b23` | `#f6f8fa` / `#010409` / `#1c2128` |
| **Default Border** | `--borderColor-default` | `#d1d9e0` | `#3d444d` | `#3d444d` | `#d0d7de` / `#30363d` / `#444c56` |
| **Muted Border (70% α)** | `--borderColor-muted` | `#d1d9e0b3` | `#3d444db3` | `#3d444db3` | `#d8dee4` / `#21262d` / `#373e47` |
| **Primary Text** | `--fgColor-default` | `#1f2328` | `#f0f6fc` | `#d1d7e0` | `#1f2328` / `#e6edf3` / `#adbac7` |
| **Muted / Secondary Text** | `--fgColor-muted` | `#59636e` | `#9198a1` | `#9198a1` | `#656d76` / `#8d96a0` / `#768390` |
| **Link / Accent** | `--fgColor-accent` | `#0969da` | `#4493f8` | `#478be6` | `#0969da` / `#58a6ff` / `#539bf5` |
| **Success** | `--fgColor-success` | `#1a7f37` | `#3fb950` | `#57ab5a` | `#1a7f37` / `#3fb950` / `#57ab5a` |
| **Attention / Warning** | `--fgColor-attention` | `#9a6700` | `#d29922` | `#c69026` | `#9a6700` / `#d29922` / `#c69026` |
| **Danger** | `--fgColor-danger` | `#d1242f` | `#f85149` | `#e5534b` | `#cf222e` / `#f85149` / `#e5534b` |
| **Done / Purple** | `--fgColor-done` | `#8250df` | `#ab7df8` | `#986ee2` | `#8250df` / `#a371f7` / `#986ee2` |

---

## 3. Visual Asset Engineering Playbook (Zero-Figma, Agent-Executable)

Every asset specified below can be generated programmatically by an AI coding agent using pure SVG generation, Python (`Pillow`), headless browser rendering (Playwright/Chromium), or CLI recording tools (`vhs`, `agg`, `ffmpeg`)—requiring **zero manual Figma work**.

### 3.1 SVG Hero Banners (Light + Dark Pair)

#### Geometry & Aspect Ratio
- **Primary Banner Standard**: `viewBox="0 0 1280 320"` (exact **4:1** aspect ratio).
  - Inside GitHub's `~838–896px` README column, `1280×320` renders at `~210–224px` tall—crisp, authoritative, and preserves >65% of the initial desktop viewport for pitch, badges, and Quick Start.
- **Compact Header Variant** (for `minimal-mono` or `craft-badge`): `viewBox="0 0 1200 200"` or `1280×220` (**~6:1** ratio, renders `~145px` tall).
- **Hard Height Ceiling**: Never exceed **`360px`** height at `1280px` width (aspect ratio must stay `>= 3.5:1`). Tall banners push the actual repository pitch below the fold.

#### Verified System Font Stacks (Zero External Font Dependencies)
Because GitHub blocks remote fonts inside `<img>`-loaded SVGs, **NEVER** emit Google Fonts (`Inter`, `Space Grotesk`, `JetBrains Mono`, `Fira Code`) as the primary unbacked font or via `@import`. Always use cross-OS system stacks:

```text
Sans-Serif (UI / Headlines):
  -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif

Monospace (CLI / Code / Terminal):
  ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace

Editorial Serif (editorial-docs display headings only):
  Georgia, "Times New Roman", "Liberation Serif", serif
```

#### Cross-OS Typography Width Safety
Because `San Francisco` (macOS), `Segoe UI` (Windows), and `DejaVu/Liberation Sans` (Linux) differ in glyph width by **6–12%**:
- Keep banner headline `<= 28 characters` (`font-size: 44–56px`, `font-weight: 700`).
- Keep subtitle `<= 72 characters` (`font-size: 18–22px`, `font-weight: 400`).
- Never draw tight `<rect>` pill boxes around dynamic `<text>` with `< 16px` horizontal slack; estimate pill width conservatively (`len(text) * font_size * 0.65 + 28`) and center text with `text-anchor="middle"`.
- Maintain generous outer padding (`>= 48px` horizontal, `>= 36px` vertical inside `1280×320`).

#### Strict SVG Validation Rules & Copy-Ready Skeleton
Every generated `.svg` MUST satisfy:
1. Root `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320" role="img" aria-labelledby="title desc">`.
2. Includes `<title id="title">...</title>` and `<desc id="desc">...</desc>`.
3. All `<defs>` IDs are file-unique (e.g., prefix with `rc-dark-` or `rc-light-`).
4. Zero `<script>`, zero `on*` handlers, zero `<foreignObject>`, zero `@import`/`http://`/`https://` URLs.
5. Explicit opaque background `<rect>` with `rx="16"` and `1px` inset border (`x="0.5" y="0.5" width="1279" height="319"`).
6. File size **`<= 30 KB`** (clean geometric banners average `2–10 KB`).

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320" role="img" aria-labelledby="rc-dark-title rc-dark-desc">
  <title id="rc-dark-title">repo-craft — GitHub Repository Presentation Engine</title>
  <desc id="rc-dark-desc">Dark theme hero banner for repo-craft</desc>
  <defs>
    <pattern id="rc-dark-grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#3d444d" stroke-opacity="0.22" stroke-width="1"/>
    </pattern>
  </defs>
  <rect x="0.5" y="0.5" width="1279" height="319" rx="16" fill="#151b23" stroke="#3d444d" stroke-width="1"/>
  <rect x="1" y="1" width="1278" height="318" rx="15" fill="url(#rc-dark-grid)"/>
  <rect x="64" y="88" width="4" height="144" rx="2" fill="#4493f8"/>
  <text x="92" y="156" fill="#f0f6fc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="52" font-weight="700" letter-spacing="-1">repo-craft</text>
  <text x="92" y="204" fill="#9198a1" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="22" font-weight="400">Turn raw codebases into crisp, dark-mode-safe GitHub storefronts.</text>
</svg>
```

---

### 3.2 Social Preview / Open Graph Image (`1280×640`)

When anyone shares a GitHub repository link on **X (Twitter), Discord, Slack, Reddit, LinkedIn, Telegram, or WeChat**, the platform fetches GitHub's `og:image`. Without a custom Social Preview, GitHub falls back to an auto-generated card featuring the author's avatar and raw repo stats—virtually invisible in fast social feeds. A custom Social Preview typically doubles link recognition and click-through.

#### Technical Specification
- **Exact Dimensions**: **`1280 × 640 px`** (exact 2:1 aspect ratio; GitHub minimum is `640 × 320 px`).
- **Format**: **PNG** (lossless crisp typography; avoid JPEG compression artifacts around code/logos).
- **Hard File Size Limit**: **Strictly `< 1 MB`** (`1,048,576` bytes; target **`<= 400 KB`** via Pillow `optimize=True` or `oxipng`/`pngquant` 256-color palette quantization).
- **Background**: **100% opaque solid background** (never alpha transparency—social apps composite transparent PNGs unpredictably over white, black, or gray cards).
- **Font Size Floor**: Title `>= 56–72px`, subtitle `>= 24–28px`, badges/chips `>= 18px`. Social cards render at ~400–520px wide on mobile feeds; small UI text becomes unreadable mush.

#### Cross-Platform Safe Zone Geometry
```text
+-------------------------------------------------------------------+  (0, 0)
|  80px top bleed margin (avoid vital text / borders here)          |
|   +-----------------------------------------------------------+   |
|   |               UNIVERSAL SAFE ZONE                         |   |
|100|                  1080 × 480 px                            |100|
|px |   +---------------------------------------------------+   |px |
|   |   |  CENTER CORE (640 × 480)                          |   |   |
|   |   |  Primary mark + repo name survive square-crop     |   |   |
|   |   |  thumbnails (WeChat / mobile link previews)       |   |   |
|   |   +---------------------------------------------------+   |   |
|   +-----------------------------------------------------------+   |
|  80px bottom margin (X/Twitter places domain pill bottom-left)    |
+-------------------------------------------------------------------+  (1280, 640)
```

- **Outer margin**: Keep **100px left/right** and **80px top/bottom** free of essential text, logos, or badges.
- **Bottom-left caution**: X/Twitter overlays a ~36px tall domain pill (`github.com`) at the bottom-left corner of summary-large cards; keep the bottom-left `280×60` region clear.
- **Zero-Figma Generation Pipeline**:
  1. Generate a standalone `1280×640` HTML/SVG template using the active preset's hex tokens (Section 4).
  2. Rasterize at `device_scale_factor=1` (`1280×640`) via headless Playwright/Chromium (or `resvg` / `cairosvg` + `Pillow`).
  3. Compress PNG and assert `size < 1_000_000` bytes and exact `(1280, 640)` dimensions.
  4. Save to `docs/assets/social-preview.png` (or `.github/social-preview.png`).

#### Exact User Upload Steps (Manual Step Required)
> **API Limitation**: GitHub does **not** expose a public REST or GraphQL endpoint to upload repository Social Preview images. `repo-craft` MUST generate the verified PNG locally and hand the user these exact 4 steps:
> 1. Open `https://github.com/<owner>/<repo>/settings`
> 2. Under **General**, scroll down to **Social preview**
> 3. Click **Edit** → **Upload an image...** and select `docs/assets/social-preview.png`
> 4. Save, then verify cache refresh by pasting the repo URL into Discord/Slack or an OG previewer (note: X/Twitter caches OG cards for hours; append `?v=2` when testing).

---

### 3.3 Screenshots, Window Chrome & Video/GIF Demos

#### Static Screenshots (GUI / Web / Desktop)
- **Capture Resolution**: Capture at **2× Retina (`1600px–1920px` pixel width)** so scaling down into GitHub's `~838–896px` `.markdown-body` column produces crisp HiDPI text.
- **Markdown Sizing**: Embed as `<img src="docs/assets/demo.png" alt="..." width="100%">` (or explicit `width="800"` for medium screenshots, `width="360"` for mobile screenshots inside a 2- or 3-column HTML table).
- **Composition Hygiene**:
  - Crop out OS taskbars, desktop clutter, bookmarks bars, notification badges, and personal emails/usernames.
  - Apply subtle framing (`12px` rounded corners, `1px` neutral border, optional `24px` calm backdrop pad) so light screenshots do not dissolve into `#ffffff` and dark screenshots do not dissolve into `#0d1117`.
  - Compress PNGs to **`<= 500 KB`** (hard warn at `> 1.5 MB`, hard error at `> 5 MB`).

#### GIF vs. MP4 `<video>` via GitHub `user-attachments/assets`
Committing a `15–25 MB` GIF into git permanently bloats every clone and pull forever, and external hosts over `5 MB` fail through Camo. Follow this decision rule:

| Demo Type | Recommended Format & Hosting | Limits & Optimization |
| :--- | :--- | :--- |
| **Walkthrough > 5s or rich UI motion** | **H.264 MP4** uploaded via GitHub Web UI → `https://github.com/user-attachments/assets/<uuid>` | **10 MB** (Free repos) / **100 MB** (Paid plans). Encode with `ffmpeg -i raw.mov -vcodec libx264 -pix_fmt yuv420p -crf 24 -vf "scale='min(1280,iw)':-2" -movflags +faststart -an demo.mp4`. Zero git repo bloat! |
| **Short 3–8s CLI / micro-interaction** | **Optimized GIF** (`<= 1.5 MB` target, `<= 2.5 MB` max) in repo OR `user-attachments` | Max `15–20 fps`, width `800–1000px`, quantized via `gifski` / `agg` / `ffmpeg` two-pass `palettegen`+`paletteuse`. |
| **Static CLI output showcase** | **Pure SVG Terminal Card** (`< 10 KB`) | Infinitely crisp, version-controlled as clean diffable XML, zero binary bloat! |

**Critical `user-attachments/assets` Rules**:
- **Public Visibility Trap**: Always upload the MP4 inside a **public** repository (web README editor or an issue/PR comment draft). Links generated inside a *private* repo return `404` / auth-gated to public readers!
- **Embed Syntax**:
  - *Bare URL (full-width native player)* — MUST sit on its own paragraph separated by blank lines:
    ```markdown
    https://github.com/user-attachments/assets/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
    ```
  - *Sized HTML `<video>` tag*:
    ```html
    <p align="center">
      <video src="https://github.com/user-attachments/assets/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" width="90%" controls muted></video>
    </p>
    ```

#### Agent-Executable CLI Recording Tools
1. **Charmbracelet `vhs`** *(Recommended for reproducible agent workflows)*:
   Scripted `.tape` files live in `docs/demo.tape` and regenerate crisp MP4/GIF cleanly in CI:
   ```tape
   Output docs/assets/demo.gif
   Output docs/assets/demo.mp4

   Set Shell "bash"
   Set FontSize 16
   Set Width 1100
   Set Height 540
   Set Padding 20
   Set Margin 16
   Set MarginFill "#151b23"
   Set BorderRadius 10
   Set WindowBar Colorful
   Set Theme "GitHub Dark"

   Type "mytool init --preset minimal-mono"
   Sleep 400ms
   Enter
   Sleep 2s
   ```
2. **`asciinema` + `agg`** *(Best for live terminal sessions → high-quality Rust/gifski GIF)*:
   ```bash
   asciinema rec demo.cast
   agg --font-size 22 --theme github-dark --cols 92 --rows 24 --speed 1.6 --idle-time-limit 1.5 demo.cast docs/assets/demo.gif
   ```
3. **Pure SVG Terminal Card** *(Zero external binary dependencies — always available to any agent)*:
   Generate a `viewBox="0 0 880 H"` dark terminal SVG (`#0d1117` background, `#151b23` 36px titlebar, `#3d444d` 1px border, three subtle `5px` window dots, monospace `$` prompt in `#3fb950`, command in `#f0f6fc`, muted output in `#9198a1`). Looks identical across Light and Dark GitHub themes without needing a dual pair!

---

### 3.4 Mermaid Diagrams on GitHub

GitHub renders fenced ```` ```mermaid ```` blocks natively inside an isolated sandbox iframe and automatically switches Mermaid's built-in theme between Light and Dark to match GitHub's active appearance.

#### Safe Diagram Types
Stick to the universally stable core diagram types on GitHub:
- `flowchart LR` / `flowchart TD` (architecture, pipelines, decision flows)
- `sequenceDiagram` (API calls, auth handshakes, agent loops)
- `stateDiagram-v2` (lifecycle & job state machines)
- `classDiagram` / `erDiagram` (data models & schemas)
- `gitGraph` (branching workflows)

*(Tip: A temporary ```` ```mermaid\ninfo\n``` ```` block reveals GitHub's exact deployed Mermaid version.)*

#### Dark/Light Color Safety Rules for Mermaid
- **Default Rule (Best)**: Use **zero** `%%{init: {'theme': ...}}%%` overrides and **zero** custom `classDef` fills. GitHub's automatic theme integration guarantees crisp contrast in Light, Dark Default, and Dark Dimmed.
- **When Custom Accent Styling Is Required**:
  - **NEVER** hardcode light-only pastel fills (e.g., `fill:#fff`, `fill:#f9f`, `fill:#eef2ff`) without paired text color—they either blind Dark Mode users or turn white text invisible!
  - **ALWAYS** pair `fill`, `stroke`, and `color` using **mid-luminance saturated fills with `#ffffff` text** (passes WCAG AA `>= 4.5:1` on BOTH `#ffffff` Light and `#0d1117` Dark canvases):
    ```mermaid
    flowchart LR
        A["Input Repo"] --> B["Static Scanner"]
        B --> C["Preset Engine"]
        C --> D["README + Assets"]

        classDef primary fill:#1f6feb,stroke:#58a6ff,color:#ffffff,stroke-width:1.5px;
        classDef success fill:#238636,stroke:#3fb950,color:#ffffff,stroke-width:1.5px;
        class C primary;
        class D success;
    ```

#### Readability & Hard Limits
- **GitHub Hard Limit**: `maxTextSize = 50,000` characters (cannot be overridden; exceeding it renders `Maximum text size in diagram exceeded`).
- **Visual Readability Caps**:
  - **`<= 12` nodes** (hard warn at `> 16`), **`<= 20` edges**.
  - Node labels **`<= 35` characters** (use `<br/>` sparingly or short noun phrases).
  - Always quote labels containing parentheses, colons, brackets, or slashes: `A["Parser (GFM / HTML)"]`.
  - Avoid `flowchart LR` chains longer than **5 horizontal hops** (GitHub shrinks wide diagrams to fit `838px`, rendering text microscopic); switch to `flowchart TD` or group into subgraphs.

---

## 4. Five Distinct Visual Style Presets (Anti-Cookie-Cutter System)

AI-generated READMEs suffer from an epidemic of identical centered purple-blue neon gradient banners, 12 rainbow badges, and emoji walls. `repo-craft` enforces **5 genuinely distinct, tasteful aesthetic presets** chosen by project archetype—**zero neon purple-pink gradient clichés**.

### 4.1 Preset Auto-Selection Decision Matrix

| Repo Signal / Archetype | Primary Preset | Fallback Preset |
| :--- | :--- | :--- |
| Systems library, compiler, algorithm, Go/Rust/C/Python core package, minimalist engineering tool | **`minimal-mono`** | `editorial-docs` |
| Desktop GUI, Web app, SaaS dashboard, browser extension, visual design/media app | **`product-studio`** | `craft-badge` |
| Power-user CLI, TUI (Ratatui/Bubbletea/Textual), shell plugin, DevOps/infra/security CLI | **`terminal-hacker`** | `minimal-mono` |
| SDK, multi-module framework, protocol spec, academic/ML paper repo, data/research toolkit | **`editorial-docs`** | `minimal-mono` |
| Agent skill, IDE plugin, GitHub Action, micro-utility, single-purpose script, userscript | **`craft-badge`** | `minimal-mono` |

---

### 4.2 Preset 1: `minimal-mono`
*Swiss typographic restraint for serious engineering tools, libraries, and utilities.*

- **Visual Philosophy**: Radical clarity. Monochrome ink + **one sharp functional accent** (Signal Vermilion). No heavy hero banner bloat; the code and crisp typography ARE the visual identity.
- **Banner Policy**: **None by default**, OR an ultra-slim `1280×160` typographic hairline wordmark (left-aligned, subtle accent dot/bar, zero background gradients).
- **Badge Policy**: **Max 3** `flat` or `flat-square` badges in restrained neutral tones (`color=1f2328` / `labelColor=59636e` or monochrome status), left-aligned directly below the one-liner. Zero vanity badges (no "made with love", no hit counters).
- **Hero Layout**: Left-aligned `# project-name` → bold 1-sentence value proposition → 2–3 tight metadata badges → immediate 3-line install & minimal working example above the fold.
- **Screenshots / Diagrams**: Clean default-themed Mermaid `flowchart` or crisp SVG diagram inside a hairline-bordered card; no glossy 3D mockups.
- **Anti-Patterns**: Centered emoji banners, `for-the-badge` giant pills, decorative stock art.

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `#ffffff` | `#0d1117` | Card / GitHub canvas match |
| `surface` | `#f6f8fa` | `#151b23` | Subtle container / code fill |
| `border` | `#d1d9e0` | `#3d444d` | Hairline 1px rules |
| `fg_primary` | `#111315` | `#f0f6fc` | Sharp display & body text |
| `fg_muted` | `#59636e` | `#8b949e` | Subtitles, metadata, captions |
| `accent` | `#d9381e` | `#ff6b4a` | Single sharp Signal Vermilion accent |
| `accent_subtle` | `#fff1ee` | `#2b1613` | Subtle highlight / callout tint |

---

### 4.3 Preset 2: `product-studio`
*Polished product-launch storefront for GUI apps, web tools, extensions, and visual software.*

- **Visual Philosophy**: Crisp hardware/software studio polish. Calm neutral backdrop + refined **Deep Teal / Slate-Blue** brand accent (never neon purple-magenta). Visual proof (framed screenshot or MP4 demo) dominates the upper fold.
- **Banner Policy**: **Centered `1280×300` `<picture>` SVG pair** (light/dark) featuring geometric app emblem, bold wordmark, and crisp 1-line tagline over an architectural dot/line grid.
- **Badge Policy**: **Max 4** `flat` badges (Release, License, Platform/OS, CI) centered cleanly below the tagline, followed by an inline quick-nav bar (`Features` · `Demo` · `Install` · `Docs`).
- **Hero Layout**: Centered `<picture>` banner → 1-sentence pitch → 4 badges + quick-nav links → full-width framed 2× Retina hero screenshot (or `user-attachments` MP4) → 2-column HTML feature showcase grid.
- **Screenshots / Diagrams**: Rounded `12px` window chrome on subtle studio surface with `1px` border; paired Light + Dark screenshots via `<picture>` if the app supports dark mode.
- **Anti-Patterns**: Uncropped raw desktop captures, 8+ badges wrapping onto two lines, burying the app screenshot below installation walls.

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `#ffffff` | `#0d1117` | Page background |
| `surface` | `#f4f7f9` | `#131a22` | Banner card / studio mat |
| `border` | `#cfd8e3` | `#2f3b49` | Framed screenshot & card borders |
| `fg_primary` | `#161c24` | `#eef3f8` | Headlines & UI labels |
| `fg_muted` | `#526071` | `#91a0b0` | Subtitles & feature descriptions |
| `accent` | `#0d7490` | `#22d3ee` | Refined Studio Teal primary accent |
| `accent_subtle` | `#e6f6fa` | `#0e2a33` | Pill fills & icon badges |

---

### 4.4 Preset 3: `terminal-hacker`
*Authentic ANSI terminal craft for power-user CLIs, TUIs, shells, and infra devtools.*

- **Visual Philosophy**: Command-first, zero fluff, unmistakably built by and for terminal natives. The hero IS an authentic framed terminal card (pure SVG or `vhs` demo) showing the real command and crisp ANSI output.
- **Banner Policy**: **No decorative marketing banner**. Instead, use a **`880×340` Pure-SVG Terminal Card** (or `vhs` GIF/MP4) immediately under a tight left-aligned monospace/bold header. Because the terminal card is intentionally a dark-chrome window (`#0d1117` with `#3d444d` border and macOS/minimal titlebar), it looks razor-sharp on **both** Light and Dark GitHub modes.
- **Badge Policy**: **Max 3–4** `flat-square` badges using dark terminal-style labels (`labelColor=151b23`), showing Package Registry (Cargo/PyPI/Homebrew/npm), CI, License, and Binary Size/MSRV.
- **Hero Layout**: Compact header (`# >_ toolname` or `# toolname`) + crisp 1-line technical summary → 3–4 tight `flat-square` badges → framed Terminal Hero (SVG card or VHS demo) → 1-line copy-paste install (`brew` / `cargo` / `pipx` / `curl`) → scannable `<kbd>` keybinding or flag table.
- **Screenshots / Diagrams**: Terminal recordings (`vhs` / `agg`) with `GitHub Dark` palette; ASCII/box-drawing pipeline snippets inside `text` code blocks OR default Mermaid flowcharts.
- **Anti-Patterns**: Fluffy business buzzwords ("revolutionize your workflow"), pastel marketing banners, missing copy-paste install snippet above the fold.

| Token | Light Mode (Outer Chrome) | Dark Mode (Outer Chrome) | Terminal Canvas (Universal) | Role |
| :--- | :--- | :--- | :--- | :--- |
| `canvas` | `#ffffff` | `#0d1117` | `#0d1117` | GitHub page / Terminal body |
| `surface` | `#f6f8fa` | `#151b23` | `#161b22` | Terminal titlebar / code surface |
| `border` | `#d1d9e0` | `#3d444d` | `#30363d` | Window frame border |
| `fg_primary` | `#1f2328` | `#f0f6fc` | `#e6edf3` | Primary command text |
| `fg_muted` | `#59636e` | `#8b949e` | `#7d8590` | Comments & secondary output |
| `accent` | `#1a7f37` | `#3fb950` | `#3fb950` | Phosphor Terminal Green (`$`, pass) |
| `accent_alt` | `#9a6700` | `#d29922` | `#d29922` | ANSI Amber (flags, highlights) |

---

### 4.5 Preset 4: `editorial-docs`
*Calm technical handbook aesthetic for SDKs, frameworks, specs, and research/ML repositories.*

- **Visual Philosophy**: Authoritative, readable, publication-grade clarity (think Stripe Docs / O'Reilly / academic paper landing page). Generous whitespace, deliberate editorial serif-plus-sans typographic contrast, structured architecture diagram, and crisp comparison/benchmark tables.
- **Banner Policy**: **Calm `1280×260` `<picture>` SVG pair** with warm paper-white (`#faf8f5`) / deep charcoal-slate (`#14181f`) card surface, optional Georgia serif display title + sans-serif subtitle, and a subtle technical rule/watermark on the right—no loud saturated backgrounds.
- **Badge Policy**: **Max 5** restrained `flat` badges (Docs, Paper/arXiv or Spec, Version, License, CI) in cohesive muted slate/forest tones.
- **Hero Layout**: Editorial `<picture>` banner → crisp 2-sentence abstract/thesis → badges + anchor TOC bar → high-signal Architecture Diagram (Mermaid or dual-theme SVG) → Quick Start code block → Comparison / Benchmark Table → collapsible `<details>` API reference & Citation (`BibTeX`) block.
- **Screenshots / Diagrams**: High-clarity architecture & dataflow diagrams (Mermaid or paired light/dark SVG schematics); clean aligned numerical tables (right-aligned numbers via `---:`).
- **Anti-Patterns**: Gimmicky GIFs, meme emojis in headings, walls of unstructured prose without tables or collapsible sections.

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `#ffffff` | `#0d1117` | GitHub canvas |
| `surface` | `#faf8f5` | `#141920` | Warm editorial paper / deep slate card |
| `border` | `#ddd8ce` | `#343c47` | Subtle book-rule dividers |
| `fg_primary` | `#1c1f24` | `#eceff4` | Editorial primary ink |
| `fg_muted` | `#5c6169` | `#949ca8` | Captions, footnotes, citations |
| `accent` | `#1f5c44` | `#4fb286` | Deep Forest Pine accent (calm & scholarly) |
| `accent_subtle` | `#ebf5f0` | `#132a21` | Highlighted table/diagram emphasis |

---

### 4.6 Preset 5: `craft-badge`
*Compact, punchy maker's utility card for agent skills, IDE plugins, GitHub Actions, and micro-tools.*

- **Visual Philosophy**: Small tool, zero pretension, instant comprehension in 10 seconds. Everything revolves around a tight centered header and an immediate **Before / After** (or Input → Output) proof block right at the top.
- **Banner Policy**: **No oversized `1280×320` banner**. Use EITHER a crisp centered **`72×72` geometric SVG emblem** (`<picture>` or dual-safe squircle) above `<h1 align="center">`, OR a compact **`1200×180`** pill-style header mark.
- **Badge Policy**: **Strict max 4 `flat-square` badges**, single centered row, cohesive palette (e.g., Version, License, Compatible Host/Runtime, CI).
- **Hero Layout**: Centered compact emblem + `<h1 align="center">` + 1-sentence pitch + max 4 `flat-square` badges → immediate **Before / After** 2-column HTML `<table>` (or `diff` snippet / visual pair) → 1-command install/setup → compact `<details>` configuration reference.
- **Screenshots / Diagrams**: Tight cropped component-level before/after screenshots (`width="100%"` inside two equal `width="50%"` `<td>` cells) rather than full-screen panoramas.
- **Anti-Patterns**: Writing a 500-line enterprise manual for a 200-line plugin; huge hero banners taller than the actual tool's feature list.

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `#ffffff` | `#0d1117` | GitHub canvas |
| `surface` | `#f6f8fa` | `#151b23` | Compact card / pill surface |
| `border` | `#d1d9e0` | `#3d444d` | Clean 1px square border |
| `fg_primary` | `#1f2328` | `#f0f6fc` | Sharp label & heading ink |
| `fg_muted` | `#59636e` | `#9198a1` | Meta & sub-captions |
| `accent` | `#c2590a` | `#f59e0b` | Craft Ochre / Amber accent |
| `accent_subtle` | `#fef6ec` | `#2b2010` | Subtle badge & highlight surface |

---

## 5. Automated Visual & Markdown Lint Rules Spec (`audit_readme.py`)

`audit_readme.py` enforces every rule in Sections 1–4 deterministically using lightweight Python (`stdlib` + `Pillow` + `xml.etree.ElementTree`, zero heavy ML/browser dependencies for static pass).

### 5.1 Execution & Output Contract
- **Exit Codes**: `0` = zero `ERROR` findings (`WARN`/`INFO` allowed); `1` = `>= 1` `ERROR` finding (or `>= 1` `WARN` when `--strict` is passed).
- **Output Format**: Human-readable terminal summary AND `--json` structured report:
  ```json
  {
    "readme": "README.md",
    "summary": { "errors": 1, "warnings": 2, "info": 1, "passed": false },
    "findings": [
      {
        "rule_id": "RC-VIS-001",
        "severity": "ERROR",
        "file": "docs/assets/arch.png",
        "line": 24,
        "message": "Transparent PNG has dark foreground (mean L=0.06, 84% opaque pixels < 3:1 vs #0d1117) without a dark-mode <picture> alternative.",
        "fix_hint": "Wrap in <picture> with a dark-mode variant, or bake an opaque #ffffff card with 16px padding and 1px #d1d9e0 border.",
        "auto_fixable": true
      }
    ]
  }
  ```

### 5.2 Dark/Light Mode & Raster Visual Checks (`RC-VIS-*`)

| Rule ID | Severity | Check & Exact Detection Algorithm | Auto-Fixable |
| :--- | :--- | :--- | :--- |
| **`RC-VIS-001`** | `ERROR` | **Transparent PNG Dark/Light Invisibility Check**: For every local PNG/WebP referenced in README *outside* a paired `<picture>` `<source>` (or used as the sole asset): load RGBA via Pillow. Compute `transparent_ratio = count(alpha < 128) / total_pixels`. If `transparent_ratio >= 0.15`, sample all opaque pixels (`alpha >= 128`) and compute WCAG relative luminance $L = 0.2126 R + 0.7152 G + 0.0722 B$ (linearized sRGB).<br>• **Dark-mode disaster**: If not scoped to `prefers-color-scheme: light` AND `fraction(contrast(pixel, #0d1117) < 3.0) >= 0.65` (or median opaque $L < 0.16$) → `ERROR`.<br>• **Light-mode disaster**: If not scoped to `prefers-color-scheme: dark` AND `fraction(contrast(pixel, #ffffff) < 3.0) >= 0.65` (or median opaque $L > 0.84$) → `ERROR`. | Yes (pad/frame or emit dual pair) |
| **`RC-VIS-002`** | `ERROR` | **Deprecated Theme Fragments**: Regex match `#gh-(dark\|light)-mode-only\b` in any Markdown image or HTML `src`/`srcset`. | Yes (rewrite to `<picture>`) |
| **`RC-VIS-003`** | `WARN` | **Incomplete `<picture>` Element**: `<picture>` has `prefers-color-scheme: dark` `<source>` without a light `<source>` or without a fallback `<img src="..." alt="...">`. | Yes |
| **`RC-VIS-004`** | `WARN` | **Theme Pair Aspect-Ratio Drift**: Inside a `<picture>`, dark and light local image dimensions differ in aspect ratio (`abs(r_dark - r_light) / r_light > 0.05`). Causes jarring layout jumps across themes. | No |
| **`RC-VIS-005`** | `WARN` | **Banner/Hero Aspect & Resolution Bounds**: Hero image (first non-badge image in top 40 lines) has pixel width `< 800px` (blurry on Retina) OR banner height-to-width ratio `> 0.35` (`> 448px` at 1280w — excessive vertical bloat) unless it is a UI screenshot/terminal demo. | No |
| **`RC-VIS-006`** | `ERROR` | **Social Preview Verification** *(when `--check-social-preview <path>` is passed)*: Assert image is PNG/JPG, exact `1280 × 640`, file size `< 1,048,576` bytes, and `0%` transparent pixels (`min(alpha) == 255`). | Yes (re-render/compress) |

### 5.3 SVG Sanitizer & Portability Checks (`RC-SVG-*`)

| Rule ID | Severity | Check & Exact Detection Algorithm | Auto-Fixable |
| :--- | :--- | :--- | :--- |
| **`RC-SVG-001`** | `ERROR` | **Inline `<svg>` in Markdown**: Detect raw `<svg[\s>]` outside fenced code blocks in `README.md` (GitHub strips inline SVGs). | No |
| **`RC-SVG-002`** | `ERROR` | **Blocked SVG Elements / Active Content**: Parse every local referenced `.svg` via `xml.etree.ElementTree`. Flag any `<foreignObject>`, `<script>`, `<iframe>`, `javascript:` URI, or `on[a-z]+` event attribute. | No |
| **`RC-SVG-003`** | `ERROR` | **External Resource / Web Font Dependency in SVG**: Scan SVG `<style>`, attributes, and `<image>` elements for `@import`, `url(https?://`, `<link`, `href="https?://`, or unbacked non-system `font-family` names (e.g., `Inter`, `Roboto`, `JetBrains Mono`, `Montserrat`, `Poppins`) lacking a standard system fallback (`sans-serif` / `monospace` / `serif`). | Yes (replace font stack) |
| **`RC-SVG-004`** | `WARN` / `ERROR` | **SVG Hygiene & Weight**: Missing `viewBox` (`ERROR`), missing `<title>` (`WARN`), or SVG size `> 50 KB` (`WARN`; `ERROR` if `> 250 KB`). | Partial |
| **`RC-SVG-005`** | `WARN` | **SVG Animations**: Presence of `<animate`, `<animateTransform`, `<animateMotion`, or `@keyframes` inside README-embedded `.svg`. | No |

### 5.4 GFM & HTML Sanitizer Safety Checks (`RC-GFM-*`)

| Rule ID | Severity | Check & Exact Detection Algorithm | Auto-Fixable |
| :--- | :--- | :--- | :--- |
| **`RC-GFM-001`** | `ERROR` | **Stripped HTML Tags or Attributes**: Outside fenced/inline code, detect `<style`, `<script`, `<iframe`, `<object`, `<embed`, `<form`, or HTML tags carrying `style=`, `class=`, or `target="_blank"`. | Yes (strip `target="_blank"`) |
| **`RC-GFM-002`** | `ERROR` | **Unsupported `<video>` Source**: Any `<video>` whose `src` does NOT start with `https://github.com/user-attachments/assets/` (relative paths & raw URLs fail on github.com). | No |
| **`RC-GFM-003`** | `ERROR` | **CommonMark Blank-Line Trap**: Detect Markdown syntax (`**`, `[text](url)`, `` ``` ``, `| col |`, `## `) on the line immediately following `<div ...>`, `<p ...>`, `<details>`, or `</summary>` without a blank line between them. | Yes (insert blank line) |
| **`RC-GFM-004`** | `ERROR` / `WARN` | **GitHub Alerts Integrity**:<br>• `ERROR` if `> [!(NOTE\|TIP\|IMPORTANT\|WARNING\|CAUTION)]` has leading indentation (nested inside a list/blockquote) or uses an unrecognized tag (e.g., `[!INFO]`, `[!DANGER]`).<br>• `WARN` if two alerts appear consecutively or total alerts `> 3`. | Partial |
| **`RC-GFM-005`** | `WARN` | **Unescaped Dual-Dollar Collision**: Outside code blocks/spans and `$$` math blocks, detect two unescaped `$` on the same paragraph line adjacent to digits (`\$\d+.*\$\d+`), which triggers accidental MathJax rendering. | Yes (escape as `\$`) |
| **`RC-GFM-006`** | `ERROR` / `WARN` | **Mermaid Safety & Limits**: Inside ```` ```mermaid ```` blocks:<br>• `ERROR` if block length `> 50,000` chars (`WARN` if `> 35,000`).<br>• `WARN` if `classDef` or `style` sets `fill:` without also setting explicit `color:`.<br>• `WARN` if `%%{init:` hardcodes `'theme': 'default'` or `'dark'` (breaks opposite GitHub theme).<br>• `WARN` if estimated node count `> 18`. | Partial |

### 5.5 Links, Anchors & Privacy Hygiene Checks (`RC-LNK-*`)

| Rule ID | Severity | Check & Exact Detection Algorithm | Auto-Fixable |
| :--- | :--- | :--- | :--- |
| **`RC-LNK-001`** | `ERROR` | **Broken Relative File / Asset Link**: Resolve every relative Markdown `[text](path)` and HTML `src`/`srcset`/`href` against the README's directory. Perform **case-sensitive** existence verification (prevents Windows-works / GitHub-Linux-404 bugs!). | No |
| **`RC-LNK-002`** | `ERROR` | **Broken Internal `#anchor` Link**: Build the exact GitHub heading slug set from all ATX/Setext headings + `<h1..h6>` + `<a id/name>` (lowercase → strip non-alphanumeric except spaces/hyphens/CJK → spaces to `-` → dedupe with `-1`, `-2`). Flag any `#fragment` not in the set. | No |
| **`RC-LNK-003`** | `ERROR` | **Template Placeholder or Local Path Leak**: Flag unresolved placeholders (`your-username`, `YOUR_REPO`, `example.com/your`, `TODO:`), `http://localhost`, or OS absolute paths (`[A-Za-z]:\\`, `/Users/`, `/home/`, `file:///`). | No |
| **`RC-LNK-004`** | `WARN` | **Fragile External Image Host**: Flag `<img>`/`![]()` pointing to ephemeral or rate-limited third-party hosts (`cdn.discordapp.com`, `imgur.com`, `dropbox.com`, `drive.google.com`, `notion.so`) instead of committed repo assets or `user-attachments`. | No |

### 5.6 Layout, Density & Storefront Hygiene Checks (`RC-LAY-*`)

| Rule ID | Severity | Check & Exact Detection Algorithm | Auto-Fixable |
| :--- | :--- | :--- | :--- |
| **`RC-LAY-001`** | `WARN` / `ERROR` | **Badge Bloat & Style Consistency**: Count `img.shields.io` / `badge.svg` / `badgen.net` badges in the top hero zone (first 50 lines): `WARN` if `> 6`, `ERROR` if `> 10`. Also `WARN` if multiple conflicting `style=` query values (`flat`, `flat-square`, `for-the-badge`, `plastic`) are mixed in the same badge row. | No |
| **`RC-LAY-002`** | `WARN` | **Above-the-Fold Value Budget**: Within the first 35 non-empty lines (or estimated `~650px` rendered height), README must establish: (a) project title, (b) concise description (`<= 2` sentences), and (c) at least one concrete proof or action (visual asset, quick-start command, or primary nav link). Flag oversized ASCII art blocks (`> 12` lines) or badge walls pushing content below the fold. | No |
| **`RC-LAY-003`** | `WARN` | **Heading Hierarchy**: Must have exactly one H1 (`# ` or `<h1>`) near top; never skip heading levels (`##` directly to `####`). | No |
| **`RC-LAY-004`** | `WARN` | **Table Mobile / Desktop Overflow Risk**: Flag Markdown tables with `> 6` columns, OR any cell containing an unbreakable token (URL / inline code without spaces) `> 60` characters. | No |
| **`RC-LAY-005`** | `ERROR` / `WARN` | **Oversized Binary Asset in Git**: For local referenced assets:<br>• Images/GIFs: `WARN` if `> 2 MB`, `ERROR` if `> 5 MB` (exceeds Camo limit & bloats git clone).<br>• Local `.mp4`/`.mov`/`.webm` in repo: `ERROR` if `> 2 MB` (use `user-attachments/assets`). | No |
| **`RC-LAY-006`** | `WARN` | **Missing or Generic Image `alt` Text**: Flag `<img>` without `alt` attribute, empty `alt=""` on non-decorative hero images, or lazy placeholders (`alt="image"`, `alt="screenshot"`, `alt="banner"`, `alt="logo"`). | No |

---

## 6. Local GitHub Preview Renderer & Repo Metadata Fidelity Spec

To visually verify a repository storefront *before* pushing to GitHub, `repo-craft`'s local preview renderer and metadata checklist must mirror `github.com` faithfully.

### 6.1 Local GitHub Preview Renderer Parity Spec

When rendering `README.md` locally (HTML + Playwright headless snapshots for Light & Dark QA), match GitHub's exact container metrics and rules:

| Property | Exact GitHub Value | Implementation Note |
| :--- | :--- | :--- |
| **Repo README Column Width** | **`838px–896px`** (desktop `1440px` viewport with About sidebar) | Render primary QA screenshots at **`896px` inner content width** (standalone `.markdown-body` max-width is `980px` with `45px` padding; mobile `< 768px` uses `15px` padding). |
| **Typography** | `-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif`; `16px` base; `1.5` line-height | Monospace: `ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace`; `85%` font-size inside `<code>`. |
| **Theme Simulation** | 3 selectable themes: **Light** (`#ffffff`), **Dark Default** (`#0d1117`), **Dark Dimmed** (`#212830`) | When capturing Playwright Light/Dark verification screenshots, ALWAYS call `page.emulate_media(color_scheme="light" | "dark")` alongside toggling Primer CSS variables so `<picture><source media="(prefers-color-scheme: ...)">` switches identically to real browsers! |
| **Sanitizer Fidelity** | Strip `<style>`, `style=""`, `class=""`, `<script>`, inline `<svg>`, `<iframe>`, `target="_blank"` *before* preview rendering | Never let a permissive local Markdown preview hide a bug that GitHub's sanitizer will strip on push! |
| **Theme-Desync Stress Test** *(Optional QA mode)* | Light canvas + `color_scheme="dark"` (and vice versa) | Validates Section 2.1's Defense-in-Depth framing rule: banners and diagrams must stay legible even when OS and GitHub appearance settings disagree. |

### 6.2 GitHub Repository Metadata Spec & Storefront Alignment

The README does not live in isolation—on `github.com/<owner>/<repo>`, the right-hand **About** sidebar sits directly beside the README above the fold, and search/social feeds display metadata before anyone clicks in.

| Field | Hard GitHub Limit | `repo-craft` Optimal Target | Formatting & Hygiene Rules |
| :--- | :--- | :--- | :--- |
| **About Description** | **350 characters** | **65–140 characters** | Plain text only (Markdown links/bold render literally; standard `:emoji:` shortcodes work, use at most 0–1). Must state *what it is* + *key differentiator*. |
| **Topics** | **Max 20 topics**, `<= 50 chars` each | **6–12 high-signal topics** | Strict charset `^[a-z0-9][a-z0-9-]{0,49}$` (lowercase ASCII, digits, hyphens only; no spaces). **Always public**, even on private repos. Mix language/runtime (`python`, `rust`), domain (`cli`, `agent-skill`), and category (`github`, `developer-tools`). |
| **Homepage URL** | Valid `http(s)` URL | Docs site / live demo / package registry | Leave blank rather than repeating `https://github.com/<owner>/<repo>` redundantly. |
| **Social Preview** | `1280×640` (min `640×320`), `< 1 MB`, PNG/JPG/GIF | `1280×640` opaque PNG, `<= 400 KB` | Matches the active Visual Style Preset (Section 4). Uploaded manually in **Settings → General → Social preview**. |
| **Sidebar Cleanliness** | Releases / Packages / Environments toggles | Disable empty unused sections | Uncheck *Packages* and *Deployments* in the About gear menu if unused so the sidebar stays crisp. |

#### Cross-Surface Coherence Check
Before shipping, verify all four storefront surfaces align without contradiction:
1. **About Description** ↔ matches the README's opening 1-sentence value proposition (no stale old project names or deprecated terminology).
2. **SVG Banner / Hero** ↔ matches the **Social Preview PNG** palette, typography, and active preset.
3. **Quick Start / Install Command** ↔ matches the actual package name, CLI binary, and latest release version.
4. **Light & Dark Local Preview** ↔ zero invisible text, zero clipped labels, zero broken images, and `audit_readme.py` exits `0`.
