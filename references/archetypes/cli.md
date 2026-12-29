# Archetype: CLI / TUI / Dev Binary

Self-contained technical handbook. Prove visual output or speed **above the fold** before asking the reader to install.

## Empirical Targets (n = 25 Breakout CLIs)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length Budget** | `200–500` lines (`1,000–2,000` words) | Median `402` lines / `1,338` words / `16` code blocks |
| **Badges** | `3–6` (`flat-square` or `flat`) | Median `4` (CI, registry/release, license, optional Discord) |
| **Repo Metadata** | Desc `35–60` chars · `6–10` topics | Median `44` chars · `6` topics · `52%` set homepage |
| **Visual Proof** | Mandatory in top 45 lines | `92%` above-fold visual · `40%` GIF/video (`32%` GIF, `8%` MP4) |
| **Proof & Folding** | Benchmarks + `<details>` OS install | `48%` comparison/benchmarks · `52%` tables · `28%` `<details>` |
| **Diagrams & Docs** | `0` Mermaid · External docs `84%` | `0%` Mermaid across all 25 CLI breakouts |

- **About Description Formula:** `[Adjective] [category/replacement] for [familiar tool/task]` (e.g., *"A simple, fast and user-friendly alternative to 'find'"*).
- **Recommended Presets:** Primary `terminal-hacker` (CLIs, TUIs, shells, infra); Fallback `minimal-mono` (minimalist Unix filters, compilers). See `references/visual-presets.md`.

## Above-the-Fold Formula (Lines 1–45)

1. Centered `<picture>` dark/light SVG logo or tight left-aligned `# tool-name` heading.
2. Single-row badge strip (`<= 5` badges; no vanity hit-counters).
3. One-sentence replacement or capability tagline naming what legacy tool or workflow it replaces.
4. Compact inline jump bar (`Features · Installation · Usage · Configuration`) + optional maintained i18n switcher.
5. **Immediate visual proof inside the first viewport:** crisp terminal screenshot, 10–15s VHS GIF / native MP4, or theme-aware `<picture>` benchmark bar chart proving *why it exists* before `## Installation`.

## Canonical H2 Sequence

1. **`## Highlights` / `## Features`** — 3–6 concrete capabilities; for visual CLI upgrades (`bat`, `difftastic`), show annotated output before install.
2. **`## Installation`** (`88%` prevalence) — Keep the top 2–3 one-liners visible (`brew`, `curl | sh`, `cargo`/`winget`/`uvx`); fold secondary Linux distros and package managers inside `<details><summary>Other platforms</summary>`.
3. **`## Usage` / `## Quick Start`** — Copy-pasteable `$` recipes showing real output and wall-clock timings; include Unix pipe composition (`fzf`, `rg`, `git`) where relevant.
4. **`## Comparison` / `## Benchmarks`** (`48%`) — Honest matrix naming real incumbents (`grep`, `find`, `pip`) or reproducible timing chart with hardware + script link.
5. **`## Configuration` & `## Integrations`** — Config file path, env vars, shell completions, editor hooks.
6. **`## Known Issues` / `## Non-Goals`** — Optional, high-trust candor when hard constraints exist (memory limits, unsupported OS, non-patch diffs).
7. **`## Contributing`, `## Sponsors` (`40%`), `## License`**.

## Visual Asset Guide

- **Interactive TUI / multi-step workflows:** Upload H.264 MP4 via GitHub UI (`https://github.com/user-attachments/assets/<uuid>`) for zero git bloat (`lazygit` pattern), or record reproducible Charmbracelet `vhs` `.tape` scripts (`600–1000px`, `15–20 fps`, GIF `<= 1.5 MB`).
- **Static CLI output showcase:** Generate a pure-SVG terminal card (`880×H`, `#0d1117` canvas, `#161b22` titlebar, `#30363d` border, `< 10 KB`). Dark chrome renders cleanly on both Light and Dark GitHub themes without a dual pair.
- **Speed-first wedge:** Make a `<picture>` dark/light SVG benchmark bar chart the hero visual (`uv` pattern) rather than a decorative logo.

## CLI-Specific Anti-Patterns

- **Unfolded package-manager wall:** Dumping 25 Linux distro install blocks uncompressed before showing usage (`zoxide` solves this with `<details>` accordions).
- **Zero above-fold visual on a visual tool:** The only 2/25 CLI repos lacking an above-fold visual were the 2 lowest-starred repos in the cohort (`6.3k–7.5k★` vs. `36.9k★` median).
- **Unbacked speed adjectives:** Calling a tool "blazing fast" without a timing table or reproducible benchmark (`48%` of winners prove speed; only `4%` use the cliché).
- **Raw `--help` dump:** Never paste raw flag walls above the fold; keep flag tables in `docs/` or `<details>`.

## Structural Skeleton

````markdown
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="toolname — terminal output preview" src="docs/assets/hero-light.svg" width="880">
</picture>

# toolname

**A `<differentiator>` alternative to `<incumbent>` with `<concrete capability>`.**

[![CI](...)][ci] [![Release](...)][rel] [![License](...)][lic]

[Highlights](#highlights) · [Installation](#installation) · [Usage](#usage) · [Benchmarks](#benchmarks)

</div>

## Highlights
- **Replaces `<incumbent>`:** `<concrete delta + verified number>`.

## Installation
```bash
brew install owner/tap/toolname
```

<details>
<summary>Other platforms (Cargo, Winget, Arch, Debian)</summary>

| Platform | Command |
| :--- | :--- |
| Cargo | `cargo install toolname` |

</details>

## Usage
## Benchmarks
## Configuration
## Non-Goals
## License
````
