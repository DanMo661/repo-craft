# Empirical GitHub Presentation Benchmark: CLI, Library & AI-Agent Repositories (n = 75)

> **Dataset:** [`research/data/group1_cli_lib_ai.json`](./data/group1_cli_lib_ai.json) · **Miner:** [`research/scripts/mine_group1.py`](./scripts/mine_group1.py)
> **Scope:** 75 globally acclaimed breakout open-source repositories (25 `cli`, 25 `library`, 25 `ai-agent`) mined live via authenticated GitHub REST API (`/repos/{owner}/{repo}` and `/repos/{owner}/{repo}/readme`) with code-block masking, reference-link resolution, HTML-comment stripping, spacer-pixel exclusion, and direct qualitative inspection of 18+ raw READMEs.

---

## Executive Summary: Six Empirical Realities That Break Conventional README Advice

Across 75 breakout repositories (median **44,594★**, range **6,335★–237,337★**), real-world high-converting GitHub presentation diverges sharply from generic "awesome README" templates:

1. **Mermaid diagrams are literally 0/75 (0.0%).** Not a single breakout repo in `cli`, `library`, or `ai-agent` embeds a ```` ```mermaid ```` block in its README. When architecture, benchmarks, or decision flows are shown, winners ship custom theme-aware SVG/PNG `<picture>` graphics (`uv`, `ruff`, `browser-use`, `dify`) or ultra-short 5–8 line ASCII flow diagrams (`browser-use`).
2. **HTML5 `<picture>` with `prefers-color-scheme` has replaced GitHub's `#gh-dark-mode-only` fragment (22 vs. 1).** Nearly one-third of all repos (**29.3%**, rising to **36.0%** in `ai-agent` and **32.0%** in `library`) ship native light/dark `<picture>` assets—sometimes extending beyond logos to benchmark charts (`uv`, `ruff`), all 5 feature screenshots (`dify`), and 4-variant mobile + dark/light diagrams (`browser-use`). Only **1/75** (`drizzle-team/drizzle-orm`) still uses `#gh-dark-mode-only`.
3. **A 3× structural length split separates CLI handbooks from Library gateways.** Median `cli` READMEs run **402 lines / 1,338 words / 16 code blocks** (self-contained manuals; only **52%** set a repo homepage). Median `library` READMEs run **131 lines / 569 words / 2 code blocks** (**100%** set a homepage and **100%** hand off to external docs). `ai-agent` sits in between (**187 lines / 963 words / 5 code blocks**, **96%** external docs) acting as a multi-entry product launchpad.
4. **Badges are fiercely restrained—and 28% of top AI-Agent repos use zero badges.** Median badge counts are **4** (`cli`), **4** (`library`), and **5** (`ai-agent`). Seven of 25 AI-agent leaders (`ollama`, `openai/codex`, `anthropics/skills`, `cline`, `modelcontextprotocol/servers`, `vercel-labs/agent-skills`, `vllm`) run **0 badges**. Heavy badge walls (`lobehub`: 42 badges) are extreme outliers, not the norm.
5. **AI marketing slop is nearly absent in elite repos.** Raw phrase-scan hits occur in only **4.0%** of `cli` (1/25), **12.0%** of `library` (3/25), and **24.0%** of `ai-agent` (6/25)—and manual auditing removes 2 non-slop matches (`litellm`'s table entry for the `Empower` LLM provider and `aider`'s quoted user tweet), leaving **10.7% (8/75)** genuine author-written hits. Zero of 75 repos use *"unleash"*, *"game-changer"*, *"harness the power"*, *"one-stop"*, *"supercharge"*, *"comprehensive solution"*, *"cutting-edge"*, *"elevate"*, or *"delve"*.
6. **2026 READMEs are becoming agent-readable and zero-install.** **48%** (12/25) of `ai-agent` repos reference MCP and **24%** (6/25) reference Agent Skills; `browser-use` embeds a dedicated `> **AI agents and crawlers:**` block pointing to `llms.txt` alongside a copy-paste prompt-to-install block; `pydantic` puts an `llms.txt` badge in its hero; `polars` puts `Agents: Skill - MCP` beside its language docs; and `ruff`, `textual`, `uv`, `opencode`, and `claude-code` lead with zero-setup `uvx` / `curl | sh` try-it commands.

---

## 1. Summary Statistics by Archetype

All figures are computed directly from [`group1_cli_lib_ai.json`](./data/group1_cli_lib_ai.json). Above-the-fold (`above_fold_*`) is measured uniformly over the first **45 lines**; hero centering and logo/banner presence are measured over the first **35 lines**.

| Metric | `cli` (n = 25) | `library` (n = 25) | `ai-agent` (n = 25) | All 75 |
| :--- | ---: | ---: | ---: | ---: |
| **Repo Count** | 25 | 25 | 25 | 75 |
| **Median Stars** (min–max) | **36,910** (6.3k–219k) | **37,972** (7.7k–132k) | **93,277** (22k–237k) | **44,594** |
| **Median README Lines** (IQR) | **402** (200–762) | **131** (65–414) | **187** (102–344) | **211** (111–487) |
| **Median README Words** | **1,338** | **569** | **963** | **1,062** |
| **Median README Bytes** | 13,746 | 7,202 | 9,682 | 9,682 |
| **Hero Centered** (≤35 lines) | 64.0% (16/25) | 68.0% (17/25) | **76.0%** (19/25) | 69.3% (52/75) |
| **Logo or Banner** (≤35 lines) | 88.0% (22/25) | 88.0% (22/25) | 88.0% (22/25) | **88.0%** (66/75) |
| **Dark/Light `<picture>`** | 20.0% (5/25) | 32.0% (8/25) | **36.0%** (9/25) | 29.3% (22/75) |
| **`#gh-dark/light-mode-only`** | 0.0% (0/25) | 4.0% (1/25) | 0.0% (0/25) | 1.3% (1/75) |
| **Median Badge Count** (mean) | **4** (5.7) | **4** (4.8) | **5** (5.9) | **4** (5.5) |
| **Zero-Badge READMEs** | 4.0% (1/25) | 16.0% (4/25) | **28.0%** (7/25) | 16.0% (12/75) |
| **Above-Fold Visual** (≤45 lines) | **92.0%** (23/25) | 88.0% (22/25) | 88.0% (22/25) | 89.3% (67/75) |
| **Above-Fold Code** (≤45 lines) | 28.0% (7/25) | **44.0%** (11/25) | 40.0% (10/25) | 37.3% (28/75) |
| **Above-Fold Tagline** (≤45 lines) | **100.0%** (25/25) | 96.0% (24/25) | 96.0% (24/25) | 97.3% (73/75) |
| **Median Non-Badge Images** | **4** | 2 | 1 | 2 |
| **Uses GIF** (`gif_count > 0`) | **32.0%** (8/25) | 8.0% (2/25) | 8.0% (2/25) | 16.0% (12/75) |
| **Uses Native Video** (`video_count > 0`) | **8.0%** (2/25) | 0.0% (0/25) | 4.0% (1/25) | 4.0% (3/75) |
| **Uses GIF or Video** | **40.0%** (10/25) | 8.0% (2/25) | 12.0% (3/25) | 20.0% (15/75) |
| **Uses SVG (non-badge)** | 44.0% (11/25) | **60.0%** (15/25) | 36.0% (9/25) | 46.7% (35/75) |
| **Uses Mermaid** | **0.0%** (0/25) | **0.0%** (0/25) | **0.0%** (0/25) | **0.0%** (0/75) |
| **Uses `<details>` Accordions** | **28.0%** (7/25) | 16.0% (4/25) | 24.0% (6/25) | 22.7% (17/75) |
| **Uses GitHub Alerts** (`[!NOTE]` etc.) | 20.0% (5/25) | 8.0% (2/25) | **24.0%** (6/25) | 17.3% (13/75) |
| **Uses Tables** | **52.0%** (13/25) | 24.0% (6/25) | 48.0% (12/25) | 41.3% (31/75) |
| **Median Code Blocks** | **16** | **2** | **5** | 5 |
| **Has Table of Contents** | **44.0%** (11/25) | 8.0% (2/25) | 20.0% (5/25) | 24.0% (18/75) |
| **Bilingual / i18n Links** | 20.0% (5/25) | 12.0% (3/25) | 20.0% (5/25) | 17.3% (13/75) |
| **External Docs Link** | 84.0% (21/25) | **100.0%** (25/25) | **96.0%** (24/25) | 93.3% (70/75) |
| **Dedicated Install Section** | **88.0%** (22/25) | 68.0% (17/25) | 72.0% (18/25) | 76.0% (57/75) |
| **Comparison / Benchmarks Section** | **48.0%** (12/25) | 20.0% (5/25) | 32.0% (8/25) | 33.3% (25/75) |
| **Non-Goals / Limitations Section** | **8.0%** (2/25) | 0.0% (0/25) | 4.0% (1/25) | 4.0% (3/75) |
| **AI Slop Hits (Raw / Audited)** | **4.0% / 4.0%** (1/25) | 12.0% / 12.0% (3/25) | 24.0% / 16.0% (6 → 4) | 13.3% / 10.7% |
| **Median Topics** (% with 0 topics) | **6** (12% zero) | **9** (8% zero) | **9** (24% zero) | **8** (14.7% zero) |
| **Median Description Chars** (mean) | **44** (51.7) | **66** (80.4) | **61** (91.1) | **53** (74.4) |
| **Homepage URL Set** | 52.0% (13/25) | **100.0%** (25/25) | 92.0% (23/25) | 81.3% (61/75) |

### Key Quantitative Nuances

- **Visual vs. Code Above the Fold:** Every archetype anchors on a visual hero (**88–92%**), but `library` (**44%**) and `ai-agent` (**40%**) pair it with **runnable code inside the first 45 lines** far more often than `cli` (**28%**), where screenshots, GIFs, and benchmark charts carry the first screen instead of code blocks.
- **GIFs & Videos vs. Animated WebP & YouTube:** Motion media peaks in `cli` (**40.0%** GIF or native GitHub video—led by `jesseduffield/lazygit` with 16 native `user-attachments` videos and `charmbracelet/gum` with 12 VHS-recorded GIFs). `ai-agent` leans slightly more on static paired screenshots (`dify`), `.webp` frames (`lobehub`), or linked YouTube tutorials (3 repos, plus 4 in `cli` and 1 in `library`). Notice we explicitly excluded 1px transparent `spacer.gif` layout hacks (`Textualize/textual` had 7 of them) so `gif_count` measures genuine media only.
- **Metadata Strategy (`description` & `topics`):**
  - `cli` descriptions are famously terse (**median 44 chars**): *"A monitor of resources"* (`btop`, 22c), *"A tool for glamorous shell scripts 🎀"* (`gum`, 36c), *"A simple, fast and user-friendly alternative to 'find'"* (`fd`, 54c). The dominant formula is **`[Adjective] [replacement/category] for [familiar tool/task]`**.
  - `library` descriptions target **50–100 chars** (**median 66 chars**), naming runtime/language + core primitive (*"Typer, build great CLIs. Easy to code. Based on Python type hints."*, 66c), with **median 9 topics** and **100% homepage**.
  - `ai-agent` descriptions are bimodal (**median 61c, mean 91c**): crisp positioning (*"Coding agent that runs in your terminal"*, `openai/codex`, 39c) vs. full SEO summaries up to 240 chars (`anthropics/claude-code`, 240c; `BerriAI/litellm`, 238c; `langgenius/dify`, 218c). Crucially, the **24%** of `ai-agent` repos with **0 topics** are almost exclusively megabrands (`anomalyco/opencode`, `anthropics/claude-code`, `openai/codex`, `cline/cline`, `modelcontextprotocol/servers`, `vercel-labs/agent-skills`) that do not rely on GitHub topic discovery—whereas discoverable growth repos (`browser-use`, `dify`, `vllm`, `firecrawl`, `langgraph`, `composio`) pack **17–20 topics**.
- **AI Slop Audit:** Across all 75 READMEs, the only phrases that appeared at all were `seamlessly` (4), `effortlessly` (3), `seamless` (2), `blazing fast` (1 — `yazi`), `next-generation` (1 — `httpx`), `dive into` (1 — `crewAI`), `streamline` (1 — `langgraph`), `empower` (1 — false positive: third-party provider `Empower` in `litellm`'s table), and `revolutionary` (1 — quoted tweet in `aider`). **Zero** top repos used *"unleash"*, *"supercharge"*, *"game-changer"*, *"harness the power"*, *"one-stop"*, *"comprehensive solution"*, *"cutting-edge"*, *"elevate"*, or *"delve"*.
- **2026 Ecosystem Signals:** Beyond traditional README sections, `ai-agent` repos show strong adoption of **MCP mentions (12/25 = 48%)**, **Agent Skills mentions (6/25 = 24%)**, and emerging **`llms.txt`** exposure (`browser-use`, `pydantic`, plus `polars` linking both `Skill` and `MCP` directly from its hero link bar). Meanwhile, explicit **Sponsors** sections remain heavily concentrated in indie/community-funded `cli` (10/25 = 40%) and `library` (10/25 = 40%) repos versus VC-backed `ai-agent` repos (2/25 = 8%).

---

## 2. Most Common H2 Section Sequences by Category

Mapping every `##` heading across all 75 repositories into canonical functional buckets reveals three distinct information architectures. *(Relative position `0.00` = first H2; `1.00` = final H2.)*

### 2.1 `cli` — The Self-Contained Handbook Architecture

| H2 Functional Bucket | Repo Prevalence | Median Rank | Median Rel. Pos | Role in Flow |
| :--- | :---: | :---: | :---: | :--- |
| **Install / Quickstart** | 76% (19/25) | #2 | 0.14 | Core conversion step (often multi-OS tables / `<details>`) |
| **Features** | 48% (12/25) | #3 | 0.22 | Concrete capabilities, flags, visual previews |
| **Configuration / Customization** | 48% (12/25) | #5 | 0.60 | Config files, themes, shell hooks, env vars |
| **Community / Sponsors** | 48% (12/25) | #7 | 0.80 | GitHub Sponsors, Discord, support |
| **License** | 48% (12/25) | #8 | 1.00 | Standard footer |
| **Usage / API** | 44% (11/25) | #4 | 0.33 | Everyday command recipes & shell pipes |
| **Contributing / Credits** | 44% (11/25) | #7 | 0.78 | Dev build steps, maintainers, acknowledgements |
| **Overview / Pitch** | 40% (10/25) | #2 | 0.08 | Highlights, Elevator Pitch, "What is it?" |
| **Demo / Examples** | 40% (10/25) | #5 | 0.40 | Annotated screenshots, GIFs, sample transcripts |
| **Comparison / Benchmarks** | 28% (7/25)* | #4 | 0.43 | Alternatives matrix or wall-clock speedups *(48% incl. H3s)* |
| **Ecosystem / Integrations** | 28% (7/25) | #5 | 0.60 | Shell completions, editor plugins, `fzf`/`ripgrep` piping |
| **FAQ / Troubleshooting / Caveats** | 28% (7/25) | #6 | 0.44 | Terminal color fixes, Windows notes, non-goals |

- **Most common first H2s:** `Install / Quickstart` (5), `Overview / Pitch` (4), `Features` (3), `TOC` (2), `Demo / Examples` (2).
- **Dominant section transitions:** `Features → Demo / Examples → Install / Quickstart → Usage → Configuration → Community/Contributing → License`.
- **Signature sequence:**
  `Hero (Logo + 3–6 Badges + 1-line Pitch + Terminal Screenshot/GIF/Chart)` → `Highlights / Features` → `Installation (copy-paste + folded OS matrix)` → `Usage & Recipes` → `Benchmarks / Alternatives` → `Configuration & Integrations` → `FAQ / Troubleshooting` → `Contributing / Sponsors / License`.

### 2.2 `library` — The High-Speed Docs Gateway Architecture

| H2 Functional Bucket | Repo Prevalence | Median Rank | Median Rel. Pos | Role in Flow |
| :--- | :---: | :---: | :---: | :--- |
| **Install / Quickstart** | 64% (16/25) | #2 | 0.25 | Single package-manager command (`npm i` / `uv add`) |
| **Contributing / Credits** | 48% (12/25) | #5 | 0.67 | Contributor guide, local build, authors |
| **Community / Social Proof / Sponsors** | 48% (12/25) | #3 | 0.50 | Sponsors, Discord, real-world testimonials/adopters |
| **License** | 44% (11/25) | #6 | 1.00 | Standard footer |
| **Documentation** | 40% (10/25) | #3 | 0.33 | Explicit early handoff to `*.dev` / `docs.*` *(100% link externally)* |
| **Overview / Pitch** | 24% (6/25) | #1 | 0.00 | "What is X?", "Why?" |
| **Demo / Examples** | 24% (6/25) | #5 | 0.40 | Minimal runnable API snippet (often placed *before* H2s!) |
| **Features** | 20% (5/25) | #1 | 0.00 | 4–8 scannable differentiators (size, zero-deps, runtime support) |
| **Usage / API** | 20% (5/25) | #3 | 0.30 | Basic parse/route/store example |
| **Ecosystem / Integrations** | 20% (5/25) | #3 | 0.83 | Monorepo packages, sibling libraries |

- **Most common first H2s:** `Overview / Pitch` (4), `Features` (3), `Install / Quickstart` (3), `Documentation` (2), `Sponsors / Community` (2).
- **Dominant section transitions:** `Features → Install / Quickstart → Documentation → Contributing / Sponsors → License` (5× `Install → Documentation`, 5× `Documentation → Contributing`, 5× `Contributing → License`).
- **Signature sequence:**
  `Hero (Centered Dark/Light SVG Logo + 3–5 Badges + Tagline + Docs/Community Bar + Optional 6–15 Line API Taste)` → `What is X? / Features` → `Install` → `Minimal Usage Example` → `Documentation (Handoff)` → `Sponsors / Community` → `Contributing` → `License`.

### 2.3 `ai-agent` — The Multi-Entry Product Launchpad Architecture

| H2 Functional Bucket | Repo Prevalence | Median Rank | Median Rel. Pos | Role in Flow |
| :--- | :---: | :---: | :---: | :--- |
| **Install / Quickstart** | **76%** (19/25) | **#1** | **0.00** | **#1 entry point:** Multi-path (Cloud / CLI / Docker / SDK / Prompt) |
| **Contributing / Credits** | 52% (13/25) | #5 | 0.71 | Dev setup, good first issues, BibTeX citation |
| **Documentation** | 48% (12/25) | #3 | 0.60 | External docs hub + `llms.txt` / MCP docs links |
| **Community / Social Proof / Sponsors** | 36% (9/25) | #6 | 0.86 | Discord, Slack, Discussions, user quotes |
| **Overview / Pitch** | 32% (8/25) | #1 | 0.00 | "What is X?", "Why X?", "What are you building?" |
| **License** | 32% (8/25) | #8 | 1.00 | Standard footer (note Apache-2.0 / custom enterprise licenses) |
| **Features** | 28% (7/25) | #2 | 0.12 | Capabilities, workflows, "What you can build" |
| **Ecosystem / Integrations** | 28% (7/25) | #4 | 0.43 | Model providers table, MCP servers, Plugins/Skills, SDKs |
| **Usage / API** | 24% (6/25) | #3 | 0.40 | CLI/REST/SDK example or multi-mode walkthrough |
| **FAQ / Caveats / Security** | 20% (5/25) | #6 | 0.67 | Security advisories, data retention, disclaimer, telemetry |

- **Most common first H2s:** **`Install / Quickstart` (10/25 = 40%!)**, `Overview / Pitch` (6), `Features` (3).
- **Dominant section transitions:** `Install / Quickstart → Documentation` (5), `Install / Quickstart → Usage / API` (4), `Features → Install / Quickstart` (4), `Usage / API → Ecosystem / Integrations → Documentation` (3).
- **Signature sequence:**
  `Hero (Centered Dark/Light Banner + 0–6 Badges + CTA Link Bar + Bilingual Bar + Hero Screenshot/GIF/ASCII Loop)` → `Quickstart (Multi-Path: Cloud vs. CLI vs. Docker vs. SDK)` → `What You Can Build / Core Capabilities` → `Models, Tools & MCP/Skills Ecosystem (Table)` → `Documentation & Agent Resources` → `Security / Privacy / Data Policy` → `Community / Contributing / Citation / License`.

---

## 3. Concrete Archetype Blueprints for `repo-craft`

### Blueprint A: `cli` (Terminal Tools, TUIs, Dev Binaries)

- **Target Budget:** `200–500` lines (`1,000–2,000` words) · `3–6` badges (CI, latest release/crate/PyPI, license, optional Discord/downloads) · Description `35–60` chars · `6–10` topics.
- **Above-the-Fold Formula (Lines 1–45):**
  1. Centered SVG/PNG logo or crisp `# tool-name` heading (use `<picture>` for dark/light logo).
  2. Single-row badge strip (`≤5` badges; zero vanity hit-counters).
  3. One-sentence replacement/capability tagline: *"`<tool>` is a `<key differentiator>` alternative to `<incumbent>`."*
  4. Compact inline anchor nav (`Features • Installation • Usage • Configuration`) + optional translation switcher if maintained.
  5. **Immediate visual proof inside the first viewport:** one crisp terminal screenshot, 10–15s VHS GIF / native GitHub video, or theme-aware benchmark bar chart proving *why it exists* before asking the user to install it.
- **Canonical Section Order:**
  1. `## Highlights` or `## Features` (3–6 concrete bullets; if visual like `bat`/`difftastic`, pair each bullet with an annotated screenshot or short video).
  2. `## Installation` (lead with the 2–3 most popular one-liners—`brew`, `curl | sh`, `cargo`/`winget`—and fold secondary Linux distros/package managers inside `<details><summary>Other platforms</summary>` tables).
  3. `## Usage` / `## Quick Start` (copy-pasteable `$` commands showing real output, ideally with concrete timings or before/after diffs).
  4. `## Comparison` or `## Benchmarks` (honest feature matrix or reproducible timing chart; name real incumbents like `grep`, `find`, `pip`, `sed`).
  5. `## Configuration` & `## Integrations` (shell completions, `fzf`/editor hooks, config file path).
  6. `## Known Issues` / `## Non-Goals` (optional but high-trust when constraints exist—e.g., `difftastic`, `gitui`).
  7. `## Contributing`, `## Sponsors` (if applicable), `## License`.
- **Visual Requirements:** High-contrast terminal recordings (`VHS` GIFs at 600–800px width, native GitHub `.mp4` drag-and-drop bare links, or clean PNG terminal screenshots). Avoid walls of unformatted `--help` dumps above the fold.
- **CLI-Specific Anti-Patterns:**
  - *The Unfolded Package-Manager Wall:* Listing 25 Linux distros uncompressed before showing usage (`zoxide` solves this with 14 `<details>` accordions; `lazygit`'s 24-item flat install list requires a giant TOC).
  - *No Visual Proof on a Visual Tool:* Only 2/25 CLI repos (`chmln/sd`, `dalance/procs`) lack an above-fold visual—and they are the two lowest-starred repos in the entire CLI cohort (7.5k★ and 6.3k★ vs. 36.9k★ median!).
  - *Empty Adjective Claims:* Saying "blazingly fast" without a benchmark table or timing output (only 1/25 CLI repos even uses "blazing fast", whereas 48% back performance claims with benchmarks/comparisons).

---

### Blueprint B: `library` (SDKs, Frameworks, Runtimes, UI Kits)

- **Target Budget:** `70–220` lines (`300–900` words) · `0–5` badges (CI, npm/PyPI/crates version, license, optional bundle size / `llms.txt`) · Description `45–90` chars · `8–12` topics · **Dedicated `homepage` URL mandatory (100% of leaders)**.
- **Above-the-Fold Formula (Lines 1–45):**
  1. Centered `<picture>` dark/light SVG logo or wordmark banner.
  2. Crisp 1–2 line positioning statement naming the language/runtime and primary primitive.
  3. Compact badge row (`≤5`) + centered navigation bar (`Docs • Playground/Demo • Discord`).
  4. **Either** a **6–15 line "Taste of API" runnable code block** showing the library's signature ergonomics directly above the fold (`hono`, `zod`, `duckdb`, `httpx`, `bun`), **or** a single **theme-aware proof visual** (benchmark chart for speed-first tools like `ruff`, or code-next-to-rendered-output for visual libraries like `textual`).
- **Canonical Section Order:**
  1. `## Features` or `## What is <Lib>?` (5–8 crisp bullets with concrete facts: bundle size in kB, zero deps, supported runtimes/Python versions, standards compliance).
  2. `## Installation` (1–2 copy-paste commands: `npm install`, `uv add`, `cargo add`).
  3. `## Quick Start` / `## Basic Usage` (1–3 focused snippets: happy path + error handling or typing payoff; stop before turning into a full manual).
  4. `## Documentation` (prominent handoff link to external docs site, API reference, playground, and optional `llms.txt` / Agent Skill link).
  5. `## Testimonials` / `## Adopters` / `## Sponsors` (only real, linked, verifiable production users or sponsors—never fabricated quotes).
  6. `## Contributing` & `## License`.
- **Visual Requirements:** Crisp SVG wordmark (`60%` of libraries use non-badge SVGs—highest of all three archetypes) wrapped in `<picture>` dark/light sources. Skip GIFs/videos (**92% of libraries use neither**) *unless* the library outputs visual UI (`Textualize/textual`, `Textualize/rich`) or IDE type-safety autocomplete (`trpc/trpc`).
- **Library-Specific Anti-Patterns:**
  - *Duplicating the Docs Site Inside the README:* Pushing past 500 lines duplicates documentation that immediately drifts out of sync; 100% of top libraries keep the README as a conversion gateway to a hosted docs site.
  - *Burying the Code Snippet Below Badges + Prose:* Developers evaluate a library by its API ergonomics in <10 seconds. If your README has no code snippet in the first 45 lines (or a prominent docs portal like `shadcn/ui`), you create immediate friction.
  - *Stale/Unlinked "Trusted By" Claims or Buzzword Taglines:* Top libraries either cite verifiable linked quotes (`ruff`, `fastapi`) or let concrete numbers (`2kb gzipped`, `zero dependencies`, `100% coverage`) speak.

---

### Blueprint C: `ai-agent` (Coding Agents, Agent Frameworks, MCP/Skill Repos, Local LLM Runtimes)

- **Target Budget:** `100–350` lines (`500–1,600` words) · `0–6` badges (0 badges is totally normal for clean lab/product repos; otherwise version, CI, license, Discord, optional `llms.txt`) · Description `45–140` chars · `8–15` topics (indie repos MUST set topics even though OpenAI/Anthropic skip them) · `homepage` set (**92%** of leaders).
- **Above-the-Fold Formula (Lines 1–45):**
  1. Centered `<picture>` dark/light logo/banner (consider responsive mobile source if wide diagram).
  2. Sharp 1-sentence positioning statement clarifying **what the agent runs on** (terminal, IDE, browser, local server, SDK) and **what it produces**.
  3. Primary CTA bar (`Docs · Cloud/Demo · Discord`) + compact badge strip (`0–6` badges) + optional bilingual bar if targeting global adoption (`opencode`, `dify`, `open-webui`, `lobehub`).
  4. **One immediate comprehension artifact:** either a crisp product screenshot/GIF (`opencode`, `claude-code`, `dify`), a 5-line ASCII execution loop (`browser-use`), or a 2×2 entry-surface selector card (`cline`: CLI / Desktop / VS Code / JetBrains).
- **Canonical Section Order:**
  1. `## Quickstart` (**first H2 in 40% of AI-agent repos!**) — explicitly branch by user persona if multiple entry modes exist (e.g., *Path 1: Cloud / Path 2: CLI or Prompt-to-Install / Path 3: Python/TS SDK / Docker Compose*). Include zero-friction `curl | sh` or `uvx` command and explicit prerequisite hardware/API-key requirements.
  2. `## What You Can Build` / `## Capabilities` (concrete task scenarios—*"Turn a support ticket into a draft reply"*, *"Book a driving test"*—paired with theme-aware screenshots or runnable typed snippets, not vague capability buzzwords).
  3. `## Models, Tools & Ecosystem` (Markdown table of supported LLM providers, MCP server commands, Skills/Plugins, or deployment surfaces—**48%** of AI-agent repos use tables!).
  4. `## Documentation` (plus optional **Agent/LLM Instructions** callout with `llms.txt`, MCP docs server, or exact version pinning).
  5. `## Security, Privacy & Telemetry` (use GitHub Alerts `> [!IMPORTANT]` / `> [!NOTE]` for API key safety, sandbox boundaries, deprecation notices, or data collection—**24%** of AI-agent repos use GH Alerts, highest of all archetypes).
  6. `## Community`, `## Contributing`, `## Citation` (for research-adjacent runtimes like `vllm`, `browser-use`, `llama_index`), `## License`.
- **Visual Requirements:** Dark/light `<picture>` pairs for UI screenshots and diagrams (`36%` adoption—highest across all groups). Keep feature screenshots to 520–800px width with descriptive `alt` text. Use concise ASCII diagrams over Mermaid for agent loops.
- **AI-Agent-Specific Anti-Patterns:**
  - *The 40-Badge "Hype Wall" & Star-Begging:* Stacking 15+ shields, 7 social-share buttons, Trendshift/ProductHunt banners, and `> [!IMPORTANT] Star Us` callouts (`lobehub`: 42 badges) pushes the actual product below line 75 and signals marketing spam to skeptical engineers.
  - *Vague "Seamless Autonomous Multi-Agent" Slop:* `ai-agent` has **4× the raw slop rate of `cli`** (24% vs. 4%), heavily clustered around *"seamless(ly)"* and *"dive into"*. Replace with concrete task examples, supported model/provider tables, and verifiable eval scores with benchmark dates (`browser-use`).
  - *Hiding Deployment / Privacy / API-Key Reality:* Agents execute shell commands, access browsers, and send code to LLMs. Failing to state upfront whether it runs locally vs. cloud, which models work, and how data/telemetry is handled kills enterprise and senior-dev trust (`claude-code` dedicates a full H2 to data retention; `dify` states exact Docker RAM/CPU minimums).

---

## 4. Standout Real-World Case Studies

Every case study below is grounded directly in the inspected raw README and verified dataset metrics.

### 4.1 CLI Case Studies

#### 1. `astral-sh/uv` (94,015★ · 326 lines · 1,080 words · 3 badges) — *Proof-First Benchmark Hero*
- **What makes it convert:** Rather than spending the top viewport on a stylized logo, `uv` places a **dark/light `<picture>` benchmark bar chart** ("Installing Trio's dependencies with a warm cache") at line 9—immediately proving its *"10–100x faster than pip"* claim visually before the first H2. Its `## Highlights` section anchors comprehension via **named incumbent replacement** (*"A single tool to replace `pip`, `pip-tools`, `pipx`, `poetry`, `pyenv`, `twine`, `virtualenv`"*). Every `## Features` sub-section shows real `console` transcripts with real millisecond wall-clock timings (`Resolved 2 packages in 0.33ms`), then hands off cleanly to `docs.astral.sh/uv`.
- **Transferable rule:** When speed is your primary wedge, make a theme-aware benchmark chart—not a decorative logo—your hero visual, and list the exact legacy tools your binary replaces.

#### 2. `sharkdp/bat` (61,963★ · 950 lines · 4,730 words · 4 badges) — *Visual-Before-Install Conversion*
- **What makes it convert:** Inside 20 lines, `bat` delivers a centered SVG logo, 4 muted badges, a 9-word tagline (*"A `cat(1)` clone with syntax highlighting and Git integration"*), a 5-item inline jump bar, and a 5-language switcher (`English / 中文 / 日本語 / 한국어 / Русский`). Then—*before* `## Installation`—it displays **three real terminal screenshots** (syntax highlighting, Git diff gutter, non-printable characters). By line 50 the visitor has already decided to install it. It also documents real Unix composition (`fzf`, `fd`, `ripgrep`, `tail -f`, `git diff`) and uses 8 GitHub Alerts for platform caveats.
- **Transferable rule:** For developer utilities that improve visual output, prove the visual upgrade *above* installation, and show composable pipelines with neighboring tools (`fzf`, `rg`, `git`).

#### 3. `ajeetdsouza/zoxide` (41,337★ · 554 lines · 2,249 words · 3 badges) — *Accordion-Disciplined Multi-OS Packaging*
- **What makes it convert:** `zoxide` pairs a dark/light `<picture>` SVG logo with a crisp 3-line pitch (*"zoxide is a **smarter cd command**"*), an animated tutorial GIF + 9-line commented cheat sheet right under `## Getting started`, and **14 `<details>` accordions** covering 40+ OS distributions and shells (even using strikethrough footnotes to warn users away from outdated Debian/Ubuntu `apt` packages). The result reads cleanly in 30 seconds while still functioning as a complete install encyclopedia.
- **Transferable rule:** Never let a 30-distro installation matrix bury your usage examples; keep the primary install visible and collapse OS/distro tables into `<details>` accordions.

#### 4. `jesseduffield/lazygit` (84,789★ · 641 lines · 16 native videos) & `Wilfred/difftastic` (26,438★ · 203 lines) — *Authentic Voice & Radical Honesty*
- **What makes them convert:** Two complementary persuasion superpowers rarely taught in templates:
  - `lazygit` pairs **16 native GitHub video embeds** (bare `user-attachments/assets/<uuid>` links, starting right in the hero with `commit_and_push`) with an unforgettable, human **"Elevator Pitch"** venting about raw `git rebase -i` and hunk patching—zero corporate gloss, instant emotional resonance with every developer who has ever fought `git add -p`.
  - `difftastic` (203 lines) pairs 4 crisp annotated syntax-diff screenshots (`^ Difftastic understands when whitespace matters...`) with explicit **`## Known Issues`** (admitting high memory use and poor scaling on massive diffs) and **`## Non-goals`** (explicitly telling users to use `diff` for patches and linking competitor `mergiraf` for AST merging). That candor signals senior engineering maturity immediately.
- **Transferable rule:** For interactive TUIs, prefer native GitHub MP4 embeds per workflow; for technical tools with sharp trade-offs, an honest 8-line `Non-goals` / `Known Issues` section builds more trust than ten feature bullets.

---

### 4.2 Library Case Studies

#### 1. `honojs/hono` (33,712★ · 84 lines · 327 words · 11 badges) — *The 84-Line High-Velocity Gateway*
- **What makes it convert:** The entire README fits in 84 lines. By line 32—well above the fold—the visitor has seen the centered title image, the 2-sentence runtime list (Cloudflare Workers, Deno, Bun, Node, Lambda), and a **6-line complete TypeScript HTTP server** (`app.get('/', (c) => c.text('Hono!'))`), followed immediately by `npm create hono@latest`, 5 crisp feature bullets with hard specs (`hono/tiny` under 12kB, zero deps), and a 1-line handoff to `hono.dev`.
- **Transferable rule:** If your library's API fits in ≤10 lines of idiomatic code, put that snippet directly above the fold *before* your first H2.

#### 2. `astral-sh/ruff` (52,288★ · 454 lines · 1,714 words · 6 badges) — *Evidence + Peer-Authority Proof*
- **What makes it convert:** `ruff` stacks four layers of irrefutable credibility before asking for an install: (1) a `Docs | Playground` bar right below the title; (2) a dark/light `<picture>` SVG benchmark bar chart (linting CPython from scratch); (3) named open-source adopters (`Apache Airflow`, `FastAPI`, `Hugging Face`, `Pandas`, `SciPy`); and (4) **`## Testimonials`** with direct links to public posts by recognizable Python/devtool creators (FastAPI, GraphQL, Conda, isort, Zulip). Then it lowers trial friction to zero with `uvx ruff check`.
- **Transferable rule:** Social proof works on GitHub *only* when it is verifiable, linked, and specific (exact speedups on named repos)—paired with a zero-install try-it command (`uvx` / `npx`) and live Playground link.

#### 3. `Textualize/textual` (37,972★ · 211 lines · 569 words · 4 badges) — *The Visual-Library Exception*
- **What makes it convert:** Unlike headless backend libraries, `textual` sells visual polish in the terminal and browser. It opens with a splash graphic, then floats a right-aligned rendered clock preview (`<img align="right" width="250">`) **directly alongside the 25-line Python `ClockApp` source code** that produces it, follows with a **2×3 HTML `<table>` widget gallery** (buttons, tree, data table, inputs, listview, textarea), and closes with a zero-install `uvx --python 3.12 textual-demo` command.
- **Transferable rule:** For UI, charting, or visual-output libraries, show the rendered output *right beside* the minimal code that generated it, and organize multi-component showcases in a compact 2-column HTML table instead of a giant vertical scroll.

#### 4. `colinhacks/zod` (44,742★ · 218 lines) & `shadcn-ui/ui` (131,893★ · 17 lines) — *The Calibrated Gateway Spectrum*
- **What makes them convert:** Together these define the two clean ends of library README design:
  - `zod` (218 lines) executes the textbook **Self-Sufficient Gateway**: centered SVG logo + 5 badges + prominent `### Read the docs →` CTA, a 12-line `User.parse(input)` taste-of-API, 8 bulleted specs (`2kb` core gzipped, zero deps), `npm install zod`, and a crisp `Basic usage` tour covering parsing, AOT compilation (explicitly admitting *"a bare `z.string()` gains nothing"* and CSP caveats!), `safeParse`, and `z.infer<>`.
  - `shadcn-ui/ui` (17 lines, 58 words, 0 badges, 132k★) proves the **Pure Portal** boundary: when an interactive web docs site (`ui.shadcn.com/docs`) *is* the distribution channel, a 1-image OpenGraph hero + 2-sentence pitch + bare docs link outperforms a stale 400-line README mirror.
- **Transferable rule:** Default to the `zod`/`hono` gateway (80–220 lines) for installable packages; only collapse to the `shadcn/ui` pure portal (<50 lines) when your website is already an interactive copy/browse product with independent organic traffic.

---

### 4.3 AI-Agent Case Studies

#### 1. `anomalyco/opencode` (237,337★ · 116 lines · 469 words · 3 badges) — *Restrained Modern Flagship*
- **What makes it convert:** The highest-starred repository in our entire 75-repo benchmark is just **116 lines long** and has **zero AI marketing slop**. Above the fold: a centered `<picture>` dark/light ornate SVG logo, a 6-word tagline (*"The open source AI coding agent."*), 3 `flat-square` badges (Discord, npm, Build), a 22-language switcher bar, and a single full-width terminal UI screenshot linking to `opencode.ai`. Below the fold: a single `# YOLO` `curl | bash` + package-manager code block, a 4-row Desktop App download table, a crisp explanation of its two `Tab`-switchable modes (`build` vs. read-only `plan`), and a direct handoff to `opencode.ai/docs`.
- **Transferable rule:** Restraint scales to 237k★. One crisp theme-aware logo, one authentic full-width UI screenshot, 3 flat badges, and one multi-method install block beat 500 lines of AI buzzwords every time.

#### 2. `browser-use/browser-use` (124,605★ · 330 lines · 10 badges · 9 `<details>`) — *The 2026 Agent-Native Playbook*
- **What makes it convert:** Easily the most forward-looking README in the 75-repo sample, pioneering four patterns that define modern AI-agent presentation:
  1. **Verifiable benchmark opening:** Opens with dated, linked benchmark ranks (*"97.6% on Stealth Bench V2 (Dec 8, 2026). #1 of 5 on BrowserArena (91%)"*).
  2. **6-line ASCII execution loop** (`task → model writes a cell → REPL runs on Chrome CDP → finish(result)`) followed by *"The model, a REPL and CDP. That's the whole agent."*—instant mental model without Mermaid clutter.
  3. **4-variant responsive dark/light `<picture>` decision diagram** (`max-width: 600px` × `prefers-color-scheme`) routing visitors cleanly into **Path 1: Hosted Cloud**, **Path 2: CLI (including a copy-paste prompt to paste into Claude Code/Codex!)**, and **Path 3: Python Library** (with a 4-row `Browser(...)` comparison table).
  4. **Explicit `> AI agents and crawlers:` directive** pointing LLM agents to `llms.txt` and exact version-pinning rules (`==`, never `>=`).
- **Transferable rule:** When your agent ships as Cloud + CLI + SDK + MCP, route visitors visually in the first screen with a clear 2–3 path fork, include a 5-line ASCII mental model, and add `llms.txt` / prompt-to-install hooks for agentic consumers.

#### 3. `langgenius/dify` (163,896★ · 169 lines · 812 words · 4 badges) — *Dual-Track Visual Product Showcase*
- **What makes it convert:** At just 169 lines, `dify` solves the hard problem of presenting a full-stack visual AI platform to both non-technical builders and DevOps self-hosters. Its hero puts **`Try Dify Cloud · Self-host with Docker · Documentation`** right below a 1-sentence pitch and 18-language switcher. Under `## What you can build`, each of five concrete use cases (*Automate tasks with workflows*, *Connect agents to tools*, *Answer questions from your documents (RAG)*, *Keep context across chat messages*, *Compare models and prompts*) opens with a 2-sentence real scenario and renders a **520px dark/light `<picture>` `@2x.png` screenshot pair**. `## Self-host with Docker Compose` states exact hardware minimums (`2 CPU cores, 4 GiB RAM`), exact secret-generation steps, and the exact verification command (`docker compose ps --all`).
- **Transferable rule:** For GUI/workflow agent platforms, ship dark/light screenshot pairs per concrete job-to-be-done, keep self-hosting copy-pasteable with explicit RAM/CPU prerequisites, and resist the urge to bloat badges (only 4 social icon badges at the bottom!).

#### 4. `pydantic/pydantic-ai` (21,996★ · 377 lines) & `anthropics/claude-code` (160,842★ · 72 lines) — *Use-Case Code Routing vs. Trust-First Minimalism*
- **What makes them convert:**
  - `pydantic-ai` bridges `library` and `ai-agent` seamlessly: centered dark/light SVG logo, 6 crisp badges (including `coverage 100%`), a 14-word tagline (*"Agents, realtime voice, image generation, embeddings. Every model, every interface, typed end to end."*), and a killer **`## What are you building?`** H2 that splits immediately into three complete, copy-pasteable `uv add` + Python patterns (*Coding agent*, *Data extraction*, *Durable workflow*) with explicit `**Build this →**` doc links—zero marketing slop.
  - `claude-code` (72 lines, 2 badges, 0 slop) shows the opposite high-trust pole: 1 GIF (`./demo.gif`), a `> [!NOTE]` deprecation alert on npm, 4 crisp OS install blocks, and an explicit **`## Data collection, usage, and retention`** section addressing enterprise privacy upfront.
  - *(Anti-pattern contrast: `lobehub/lobehub`, 519 lines, 42 badges—including 7 social-share buttons, Trendshift, ProductHunt, and a `> [!IMPORTANT] Star Us` prompt—illustrates the exact visual noise that top peers like `opencode`, `dify`, `claude-code`, and `cline` deliberately avoid.)*

---

## Appendix: Dataset Coverage & Canonical Resolvings

All 75 target slots were mined with 100% completion (25 `cli`, 25 `library`, 25 `ai-agent`, 0 failures, 0 backups needed). GitHub API redirects/aliases automatically resolved moved repositories to their current canonical `full_name`:

- `extrawurst/gitui` → `gitui-org/gitui`
- `unjs/nitro` → `nitrojs/nitro`
- `ai/nanostores` → `nanostores/nanostores`
- `All-Hands-AI/OpenHands` → `OpenHands/OpenHands`
- `block/goose` → `aaif-goose/goose`
- `lobehub/lobe-chat` → `lobehub/lobehub`
- `anomalyco/opencode`, `ggml-org/llama.cpp`, `fastapi/typer`, `Aider-AI/aider`, `firecrawl/firecrawl` resolved directly at their canonical paths.
