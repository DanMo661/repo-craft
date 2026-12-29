<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
  <img alt="repo-craft — Dark-mode-safe, code-verified GitHub storefronts." src="./assets/banner-light.svg" width="100%" />
</picture>

<h1 align="center">repo-craft</h1>

<p align="center">
  <strong>Turn raw codebases into dark-mode-safe, code-verified GitHub storefronts.</strong>
</p>

[![Version](https://img.shields.io/badge/version-0.2.0-c2590a?style=flat-square)](SKILL.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-1a7f37?style=flat-square)](LICENSE)
[![Standard: Agent Skills](https://img.shields.io/badge/standard-Agent%20Skills-1f2328?style=flat-square)](https://agentskills.io)
[![Audit Rules](https://img.shields.io/badge/audit%20rules-54-59636e?style=flat-square)](scripts/audit_readme.py)

<p align="center">
  <strong>English</strong> · <a href="./README_ZH.md">简体中文</a>
</p>

</div>

---

Great open-source projects routinely lose visitors in the first 10 seconds: bare text drafts with no visuals, 3,000-word spec dumps, transparent diagrams that vanish in GitHub Dark Mode, or unedited AI copy stuffed with hype clichés and broken commands.

**`repo-craft`** is an open-standard Agent Skill (`SKILL.md` + auditable local Python scripts) calibrated against an [empirical benchmark of 148 GitHub repositories](references/benchmark-summary.md). It teaches coding agents to inspect real source code first, match structure to project archetype, generate zero-Figma dark/light visual assets, and pass 54 deterministic rendering and anti-slop checks before shipping.

```text
Phase 0: Silent Repo Recon   ──▶  Phase 1: 10s Hypothesis Card (≤2 defaults)
                                                     │
                                                     ▼
Phase 3: Metadata & Launch   ◀──  Phase 2: Assets + Copy + 54-Rule Audit + Dual-Theme Preview
```

<div align="center">
  <img alt="Terminal output showing repo-craft auditing README.md with zero errors across 54 rules" src="./assets/terminal-demo.svg" width="92%" />
</div>

---

## Quick Start

Install as an Agent Skill (works with Claude Code, Codex, Cursor, Antigravity, OpenCode, and DeepSeek Harness):

```bash
# Generic Agent Skills installer
npx skills add DanMo661/repo-craft

# Or clone directly into your agent's skills directory
git clone https://github.com/DanMo661/repo-craft.git ~/.agents/skills/repo-craft
```

Trigger it in natural language inside any repository:

- `"Craft a GitHub README, dark/light banner, and Social Preview for this repo"`
- `"Audit README.md only — don't edit files yet"` (`audit` mode)
- `"Polish README.md and README.zh-CN.md, strip AI slop, keep my screenshots"` (`polish` mode)
- `"Generate a 1280x640 Social Preview and light/dark banner using the minimal-mono preset"` (`assets` mode)

Or run the bundled Python 3.10+ scripts directly (zero hidden network calls; optional `Pillow` for PNG contrast inspection and local Edge/Chrome for PNG screenshots):

```bash
# 1. Audit any README against 54 GFM, dark-mode, SVG, link, layout, and EN/ZH anti-slop rules
python -B scripts/audit_readme.py README.md --repo-root . --archetype ai-agent --check-social-preview assets/social-preview.png

# 2. Generate Light/Dark opaque-card SVG banners (5 presets) and a 1280x640 Social Preview PNG
#    (Writes to gitignored preview-out/ here; pass --out-dir assets inside your own target repo)
python -B scripts/gen_assets.py banner --title "my-tool" --tagline "Single-binary SQL log viewer." --preset terminal-hacker --out-dir preview-out/assets
python -B scripts/gen_assets.py social --title "my-tool" --tagline "Single-binary SQL log viewer." --repo "owner/my-tool" --preset terminal-hacker --out preview-out/assets/social-preview.png

# 3. Preview with GitHub HTML sanitizer parity across Light, Dark, and OS/UI Desync themes
python -B scripts/preview_render.py README.md --themes light,dark,desync --screenshot
```

---

## Backed by Data: 148-Repo Empirical Benchmark

Instead of recycling generic README templates, `repo-craft` routes structure and thresholds from [132 global breakout repositories](research/data/combined_148_repos.json) across 6 archetypes (`25 cli`, `25 library`, `25 ai-agent`, `25 app`, `20 plugin`, `12 hardware`; median `38,802` stars) contrasted against `16` anonymized active `5–40★` repositories:

| Metric | Breakout All (n = 132) | Under-Discovered (n = 16) | Observed Delta |
| :--- | ---: | ---: | ---: |
| Links out to external docs site or wiki | **94.7%** | 43.8% | **+50.9pp** |
| Inline tables inside README | **37.9%** (med 0) | 87.5% (med 3) | **−49.6pp** |
| Above-the-fold visual proof (top 45 lines) | **90.2%** (`100%` app) | 62.5% | **+27.7pp** |
| GitHub `About` description length | **61 chars** | 135.5 chars | **2.2× tighter** |
| `<picture>` dark/light vs `#gh-dark-mode-only` | **24.2%** vs 3.0% | 12.5% vs 0.0% | **8:1 `<picture>`** |
| Mermaid diagrams embedded in README | **0.8%** (1/132) | 0.0% | Avoid by default |

Full cross-archetype tables live in [`references/benchmark-summary.md`](references/benchmark-summary.md).

---

## Core Capabilities

- **6 Archetype Blueprints (Loaded On Demand):** Tailored section sequences and budgets for [`cli`](references/archetypes/cli.md), [`library`](references/archetypes/library.md), [`ai-agent`](references/archetypes/ai-agent.md), [`app`](references/archetypes/app.md), [`plugin`](references/archetypes/plugin.md), and [`hardware`](references/archetypes/hardware.md).
- **5 Anti-Cookie-Cutter Visual Presets:** [`minimal-mono`](references/visual-presets.md), `product-studio`, `terminal-hacker`, `editorial-docs`, and `craft-badge` — explicit Primer v8+ Light/Dark tokens, opaque rounded cards (`rx="16"`) that survive OS-vs-GitHub theme desync, and system font stacks only.
- **54-Rule Deterministic Auditor (`scripts/audit_readme.py`):** Catches stripped GitHub HTML (`style=`, `class=`, inline `<svg>`), CommonMark blank-line traps, Windows-vs-Linux case-sensitive broken paths, Pillow RGBA dark-mode invisibility on transparent PNGs, EN + ZH Tier-1 hype clichés, rigged all-check comparison matrices, and unbacked benchmark multipliers.
- **GitHub-Sanitized Dual-Theme Preview (`scripts/preview_render.py`):** Applies GitHub's sanitizer rules locally before rendering Primer v8+ `Light`, `Dark`, and `Desync` HTML/PNG snapshots so broken markup never reaches production.
- **Repo Discovery & Launch Kit (`references/metadata-launch.md`):** Generates `50–100` char `About` copy, `5–10` curated `Topics`, bilingual sync rules, and a 2-minute manual GitHub upload + Show HN checklist.

---

## How It Compares

| Tool | Code-Truth Audit | Visual Assets (`<picture>` + `1280×640`) | EN + ZH Anti-Slop Gate | Best Used When |
| :--- | :--- | :--- | :--- | :--- |
| **`repo-craft`** | 54 deterministic rules + manifest checks | Light/Dark SVG banners, SVG terminal cards, PNG OG | Regex + AST linter + rewrites | Preparing a single repo's full GitHub storefront inside a coding agent |
| **`readme.so` / `Best-README-Template`** | None | Manual | None | You prefer a browser drag-and-drop editor without running local scripts |
| **`charmbracelet/vhs`** | None | **Real animated terminal GIF/MP4** (stronger for motion) | None | Recording live interactive TUI/CLI animations (`repo-craft` pairs well with VHS) |
| **`blader/humanizer` / `stop-slop`** | None | None | **Deeper general-prose style editing** (EN) | Polishing long-form blog posts, essays, or release announcements |

---

## Non-Goals (When NOT to Use This)

- **Personal GitHub Profile (`<username>/<username>`) pages:** Out of scope for the current release; `repo-craft` targets single-project repositories only.
- **Multi-page documentation sites:** Use VitePress, Docusaurus, MkDocs, or Mintlify for full API manuals — `repo-craft` keeps root `README.md` short and links out to docs.
- **Automated live GUI screen capture:** In headless setups without a running desktop app, `repo-craft` will not invent fake UI mockups; it outputs an exact `2×` Retina capture spec for the author.
- **Silent remote GitHub mutations:** `repo-craft` never runs `gh repo edit`, uploads Social Previews, or pushes commits automatically.

---

## Repository Layout

<details>
<summary>Expand directory tree and script self-tests</summary>

```text
repo-craft/
├── SKILL.md                         # Core Agent Skill entrypoint (4 phases, 6 invariants)
├── references/
│   ├── benchmark-summary.md         # Unified 148-repo empirical stats
│   ├── archetypes/                  # cli, library, ai-agent, app, plugin, hardware
│   ├── visual-presets.md            # 5 aesthetic presets, Primer v8+ tokens, GFM rules
│   ├── anti-slop.md                 # EN + ZH lexicon, Non-Goals, 10 Before/After rewrites
│   └── metadata-launch.md           # About, Topics, bilingual sync, 2-min launch kit
├── scripts/
│   ├── audit_readme.py              # 54-rule deterministic README & storefront auditor
│   ├── gen_assets.py                # Banner SVG pair, terminal SVG card, 1280x640 PNG OG
│   └── preview_render.py            # Sanitized Primer v8+ Light/Dark/Desync renderer
├── tests/                           # 65 reverse-tested unittest cases
├── research/                        # Raw 148-repo JSON dataset, miners, 4 deep reports
├── assets/                          # Dogfooded banners, terminal card, social-preview.png
├── README.md                        # English documentation
├── README_ZH.md                     # Chinese documentation
└── LICENSE                          # MIT
```

Run the full self-test suite (`65` tests):

```bash
python -B -m unittest discover -s tests -v
```

</details>

---

## License

[MIT](LICENSE)
