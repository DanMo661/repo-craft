# Empirical GitHub Presentation Benchmark: App, Plugin, Hardware & Contrast-Low Repositories (n = 73)

> **Dataset:** [`research/data/group2_app_plugin_hw.json`](./data/group2_app_plugin_hw.json) · **Miner:** [`research/scripts/mine_group2.py`](./scripts/mine_group2.py)
> **Scope:** 73 live open-source GitHub repositories mined via authenticated GitHub REST API (`/repos/{owner}/{repo}`, `/repos/{owner}/{repo}/readme`, and `/search/repositories`) across four groups: **25 `app`** (desktop, web & self-hosted breakouts), **20 `plugin`** (editor, browser, PKM & platform extensions), **12 `hardware`** (embedded firmware, IoT, 3D printing & robotics), and **16 `contrast-low`** (recently active 5–40★ software repositories with `size > 250 KB`, strictly anonymized across both JSON and prose).
> **Schema Parity:** Identical 43-field JSON schema and key ordering as [`group1_cli_lib_ai.json`](./data/group1_cli_lib_ai.json) (code-block masking, inline + reference + shorthand reference image resolution, HTML-comment stripping, and direct qualitative inspection of 18+ standout raw READMEs).

---

## Executive Summary: Six Empirical Realities That Separate Breakout Repos from Under-Discovered Repos

Across **57 breakout repositories** (median **25,135★**, range **854★–168,469★**) contrasted directly against **16 actively maintained under-discovered repositories** (median **9★**, range **6★–38★**), real-world data overturns several textbook README myths:

1. **The #1 quantitative differentiator is docs offloading and curation restraint, not writing *more* text.** **96.5%** (55/57) of breakout repos — including **100%** of `app` and **100%** of `hardware` — offload deep reference docs to an external docs site (`docs.*`, VitePress, Docusaurus, GitHub Pages, or Wiki), keeping median README length to **896 words** with **0 median tables** (**33.3%** incidence) and **0 median code blocks** (**47.4%** incidence). By contrast, only **43.8%** (7/16) of `contrast-low` repos link to external docs (**+52.7pp gap**); instead, they dump raw specs directly into README — producing **1.60× longer** median READMEs (**1,432 words**), **87.5%** table prevalence (**−54.2pp** vs. breakouts, median **3.0 tables**), and **87.5%** code-block prevalence (**−40.1pp**, median **3.5** / mean **6.9 code blocks**).
2. **Every single breakout `app` (25/25 = 100%) shows a visual above the fold, and zero exceed 2,100 words.** Desktop/web/self-hosted apps treat README as a visual landing page: **100%** above-the-fold visual, **88%** logo/banner, **80%** centered hero, **96%** homepage URL, **96%** GitHub topics (median **12**), **52%** live demo, **52%** Docker quickstart, and **0%** over 2,500 words (median **879 words**, max **2,060**).
3. **`plugin` READMEs are the longest and most accordion-heavy archetype — split between instant visual proof and deep reference catalogs.** Plugins run a median of **1,411 words / 221 lines** (**35%** exceed 2,500 words), lead all categories in `<details>` collapsible sections (**30.0%**, e.g. `catppuccin`: 41, `obsidian-excalidraw-plugin`: 8, `tokyonight.nvim`: 7) and video embeds (**20.0%**), and rely on **direct store/marketplace install badges or tables** (**45%** link to Chrome Web Store, AMO, VS Code Marketplace, or App Store).
4. **`hardware` repos split bimodally into ultra-thin "router" READMEs (41.7% under 200 words) and structured ecosystem hubs — while leading Group 2 in dark/light theme adaptation (41.7%).** Five of 12 hardware repos (`esphome`, `klipper`, `zmk`, `meshtastic`, `qmk`) are 13–40 line portals routing users immediately to dedicated documentation websites; the other 7 (`Tasmota`, `Marlin`, `MicroPython`, `PX4`, `Betaflight`, `Flipper Zero`, `SlimeVR`) pair a theme-aware hero banner with supported-MCU/vehicle tables, build/flash/SITL commands, and explicit safety or hardware-ownership boundaries.
5. **Discovery metadata and description brevity strongly separate breakouts from `contrast-low`.** Breakouts outpace `contrast-low` by **+30.7pp** on repo homepage (**80.7%** vs. **50.0%**, **96.0%** in `app`), **+27.0pp** on having any GitHub topics (**89.5%** vs. **62.5%**), and **+12.5pp** on having a license (**100.0%** vs. **87.5%**). Simultaneously, breakout repo descriptions are nearly **half as long** (median **75 chars** vs. **135.5 chars** in `contrast-low`!) — crisp single-sentence positioning beats keyword-stuffed blurbs.
6. **Mermaid is virtually nonexistent (1.8%), zero-badge minimalism is widespread (24.6%), and genuine AI marketing slop is rare (14.0% audited, 0.0% multi-hit).** Only **1/57** breakouts (`spacedriveapp/spacedrive`) uses a Mermaid diagram (just **1/132 = 0.76%** combined across Groups 1 and 2!). Nearly a quarter of breakouts (**24.6%**, including `ghostty`, `alacritty`, `glance`, `plausible`, `clash-verge-rev`, `tokyonight.nvim`, `obsidian-tasks`, `flipperzero-firmware`) run **zero badges**. After auditing 2 false positives in raw phrase scans (a third-party Prisma sponsor blurb in `refined-github` and a negated *"not an enterprise-grade product"* disclaimer in `obsidian-excalidraw-plugin`), **0/57** breakout repos trigger 2+ AI-slop clichés.

---

## 1. Quantitative Benchmark Table by Category

All figures are computed directly from [`group2_app_plugin_hw.json`](./data/group2_app_plugin_hw.json). Above-the-fold metrics (`above_fold_*`) evaluate the top **45 non-empty lines** (comment-stripped); logo/banner checks evaluate the top **25 non-empty lines**.

### 1.1 Presence & Structural Rates (`k/n` and `%`)

| Metric | `app` (n = 25) | `plugin` (n = 20) | `hardware` (n = 12) | **Breakout All (n = 57)** | `contrast-low` (n = 16) | **Delta (Brk − Low)** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **External Docs Link** | **100.0%** (25/25) | 90.0% (18/20) | **100.0%** (12/12) | **96.5%** (55/57) | 43.8% (7/16) | **+52.7pp** |
| **Homepage URL Set** | **96.0%** (24/25) | 65.0% (13/20) | 75.0% (9/12) | **80.7%** (46/57) | 50.0% (8/16) | **+30.7pp** |
| **Above-Fold Visual** | **100.0%** (25/25) | 90.0% (18/20) | 75.0% (9/12) | **91.2%** (52/57) | 62.5% (10/16) | **+28.7pp** |
| **GitHub Topics (`>=1`)** | **96.0%** (24/25) | 85.0% (17/20) | 83.3% (10/12) | **89.5%** (51/57) | 62.5% (10/16) | **+27.0pp** |
| **Hero Centered** | **80.0%** (20/25) | 55.0% (11/20) | 33.3% (4/12) | **61.4%** (35/57) | 37.5% (6/16) | **+23.9pp** |
| **README `<= 1,500` Words** | **84.0%** (21/25) | 50.0% (10/20) | **83.3%** (10/12) | **71.9%** (41/57) | 50.0% (8/16) | **+21.9pp** |
| **Logo or Banner (Top 25 Lines)** | **88.0%** (22/25) | 80.0% (16/20) | 75.0% (9/12) | **82.5%** (47/57) | 62.5% (10/16) | **+20.0pp** |
| **Has Any Non-Badge Image** | **100.0%** (25/25) | 85.0% (17/20) | 75.0% (9/12) | **89.5%** (51/57) | 75.0% (12/16) | **+14.5pp** |
| **GitHub Alerts (`[!NOTE]` etc.)** | **24.0%** (6/25) | 20.0% (4/20) | 8.3% (1/12) | **19.3%** (11/57) | 6.2% (1/16) | **+13.0pp** |
| **SPDX License Present** | **100.0%** (25/25) | **100.0%** (20/20) | **100.0%** (12/12) | **100.0%** (57/57) | 87.5% (14/16) | **+12.5pp** |
| **GitHub Pages Enabled** | 28.0% (7/25) | **40.0%** (8/20) | 16.7% (2/12) | **29.8%** (17/57) | 18.8% (3/16) | **+11.1pp** |
| **Dark/Light Theme Adaptation (Any)** | 24.0% (6/25) | 10.0% (2/20) | **41.7%** (5/12) | **22.8%** (13/57) | 12.5% (2/16) | **+10.3pp** |
| &nbsp;&nbsp;↳ `<picture>` `prefers-color-scheme` | 20.0% (5/25) | 10.0% (2/20) | **25.0%** (3/12) | 17.5% (10/57) | 12.5% (2/16) | +5.0pp |
| &nbsp;&nbsp;↳ `#gh-dark/light-mode-only` | 4.0% (1/25) | 0.0% (0/20) | **16.7%** (2/12) | 5.3% (3/57) | 0.0% (0/16) | +5.3pp |
| **Non-Badge SVG Used** | **52.0%** (13/25) | 25.0% (5/20) | 41.7% (5/12) | **40.4%** (23/57) | 31.2% (5/16) | **+9.1pp** |
| **`<details>` Accordions Used** | 8.0% (2/25) | **30.0%** (6/20) | 0.0% (0/12) | **14.0%** (8/57) | 6.2% (1/16) | **+7.8pp** |
| **Repo Description Present** | 100.0% (25/25) | 100.0% (20/20) | 100.0% (12/12) | **100.0%** (57/57) | 93.8% (15/16) | +6.2pp |
| **Video Embedded / Linked** | 12.0% (3/25) | **20.0%** (4/20) | 0.0% (0/12) | 12.3% (7/57) | 6.2% (1/16) | +6.0pp |
| **GIF Used** | 12.0% (3/25) | **15.0%** (3/20) | 0.0% (0/12) | 10.5% (6/57) | 6.2% (1/16) | +4.3pp |
| **Has Table of Contents** | 12.0% (3/25) | 10.0% (2/20) | 0.0% (0/12) | 8.8% (5/57) | 6.2% (1/16) | +2.5pp |
| **Mermaid Diagram Used** | 4.0% (1/25) | 0.0% (0/20) | 0.0% (0/12) | **1.8%** (1/57) | 0.0% (0/16) | +1.8pp |
| **Has Any Badge** | **84.0%** (21/25) | 65.0% (13/20) | 75.0% (9/12) | 75.4% (43/57) | 75.0% (12/16) | +0.4pp |
| **Zero-Badge README** | 16.0% (4/25) | **35.0%** (7/20) | 25.0% (3/12) | 24.6% (14/57) | 25.0% (4/16) | −0.4pp |
| **Above-Fold Tagline** | 100.0% (25/25) | 100.0% (20/20) | 100.0% (12/12) | 100.0% (57/57) | 100.0% (16/16) | 0.0pp |
| **Dedicated Install Section** | **92.0%** (23/25) | 80.0% (16/20) | 50.0% (6/12) | 78.9% (45/57) | 81.2% (13/16) | −2.3pp |
| **Non-Goals / Limitations Noted** | 8.0% (2/25) | 15.0% (3/20) | **16.7%** (2/12) | 12.3% (7/57) | 18.8% (3/16) | −6.5pp |
| **Bilingual / i18n README Links** | **20.0%** (5/25) | 10.0% (2/20) | 8.3% (1/12) | 14.0% (8/57) | 25.0% (4/16) | −11.0pp |
| **Above-Fold Code Block** | 24.0% (6/25) | 25.0% (5/20) | 8.3% (1/12) | 21.1% (12/57) | **37.5%** (6/16) | **−16.4pp** |
| **Comparison / Benchmarks Section** | 8.0% (2/25) | 5.0% (1/20) | 16.7% (2/12) | 8.8% (5/57) | **31.2%** (5/16) | **−22.5pp** |
| **Has Any Code Block** | 56.0% (14/25) | 50.0% (10/20) | 25.0% (3/12) | 47.4% (27/57) | **87.5%** (14/16) | **−40.1pp** |
| **Has Any Table** | 24.0% (6/25) | 45.0% (9/20) | 33.3% (4/12) | 33.3% (19/57) | **87.5%** (14/16) | **−54.2pp** |
| **AI Slop Hits (Raw / Audited)** | 20.0% / 20.0% | 20.0% / 10.0% | 8.3% / 8.3% | **17.5% / 14.0%** | 6.2% / 6.2% | +7.8pp *(aud.)* |
| **2+ AI Slop Hits (Audited)** | **0.0%** (0/25) | **0.0%** (0/20) | **0.0%** (0/12) | **0.0%** (0/57) | 0.0% (0/16) | 0.0pp |

### 1.2 Scale & Count Distributions (Median, IQR, Mean)

| Metric | `app` (n = 25) | `plugin` (n = 20) | `hardware` (n = 12) | **Breakout All (n = 57)** | `contrast-low` (n = 16) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Stars** | **65,537** (39k–96k) | **14,241** (8k–27k) | **12,870** (12k–21k) | **25,135** (12k–67k) | **9** (6–17) |
| **Forks** | **5,135** (2.2k–8.1k) | **835** (507–2.8k) | **5,602** (4.3k–16.5k) | **3,626** (1.5k–6.6k) | **1** (1–2) |
| **Description Length (chars)** | **104** (57–124) | **59.5** (46–89) | **62.5** (33–168) | **75** (46–119) | **135.5** (101–182) |
| **GitHub Topics Count** | **12.0** (5–14) | **5.5** (4–9) | **9.0** (4–13) | **8.0** (4–13) | **6.5** (0–12) |
| **README Lines** | **165** (106–230) | **221** (151–424) | **124.5** (36–203) | **168** (101–230) | **145.5** (134–384) |
| **README Words** | **879** (504–1,437) | **1,411** (647–3,275) | **716** (152–1,386) | **896** (503–1,627) | **1,432** (1,073–2,161) |
| **README Bytes** | **8,403** (4.8k–12.1k) | **13,340** (7.0k–31.3k) | **7,019** (2.3k–13.8k) | **8,403** (4.8k–14.9k) | **9,549** (7.8k–15.8k) |
| **Badge Count** (mean) | **4.0** (4.0) | **2.0** (2.9) | **4.0** (4.5) | **4.0** (3.7) | **4.5** (3.5) |
| **Non-Badge Images** (mean) | **4.0** (4.9) | **2.5** (11.9*) | **1.5** (1.7) | **2.0** (6.7) | **1.0** (2.7) |
| **Tables** (mean) | **0.0** (0.4) | **0.0** (1.4) | **0.0** (0.8) | **0.0** (0.9) | **3.0** (3.1) |
| **Code Blocks** (mean) | **1.0** (3.6) | **0.5** (3.6) | **0.0** (0.7) | **0.0** (3.0) | **3.5** (6.9) |

*\*Plugin mean image count is pulled upward by two visual catalogs: `catppuccin/catppuccin` (119 swatch/icon assets inside 41 `<details>` blocks) and `zsviczian/obsidian-excalidraw-plugin` (49 linked tutorial thumbnails); the median is 2.5.*

### 1.3 Deployment, Licensing & 2026 Ecosystem Signals

| Signal | `app` (25) | `plugin` (20) | `hardware` (12) | `contrast-low` (16) |
| :--- | :---: | :---: | :---: | :---: |
| **Live Demo / Sandbox Link** | **52%** (13/25) | 10% (2/20) | 0% (0/12) | **6%** (1/16) |
| **Docker / Compose Quickstart** | **52%** (13/25) | 0% (0/20) | 25% (3/12) | **6%** (1/16) |
| **App Store / Extension Store / Flathub Links** | 28% (7/25) | **45%** (9/20) | 0% (0/12) | **0%** (0/16) |
| **Sponsors / Donations Section** | **44%** (11/25) | **35%** (7/20) | **33%** (4/12) | **0%** (0/16) |
| **MCP / `llms.txt` Mentioned** | 12% (3/25) | 10% (2/20) | 0% (0/12) | **25%** (4/16) |
| **Star History Chart Embedded** | 4% (1/25) | 0% (0/20) | 8% (1/12) | 0% (0/16) |
| **Dominant License Family** | MIT (32%), AGPL-3 (24%), Apache-2 (20%) | MIT (45%), GPL-3 (20%), Apache-2 (20%) | **GPL-2/3 (58%)**, BSD/MIT/Apache (25%) | MIT (44%), **None (12.5%)** |

> **Notable 2026 signal:** Even mainstream non-AI apps (`excalidraw`, `usememos/memos`, `spacedriveapp/spacedrive`) now dedicate explicit README bullet points or sub-sections to their **MCP server** integration — and **25%** of newly active `contrast-low` repos already mention MCP, proving AI-agent interoperability is rapidly becoming a baseline feature in 2026 software. Meanwhile, **Star History charts** appear in only **2/57 (3.5%)** breakouts (`usememos/memos` uses compact rank badges; `MarlinFirmware/Marlin` uses the chart) — confirming star-history embeds are optional flair, not a breakout driver.

---

## 2. Forensic Delta Analysis: Breakout (n = 57) vs. Contrast-Low (n = 16)

Comparing 57 breakout repositories against 16 actively committed 5–40★ repositories (`contrast/sample-01` through `contrast/sample-16`, strictly anonymized) exposes **five structural gaps** that account for most of the presentation chasm:

| Rank | Gap Dimension | Breakout (n = 57) | Contrast-Low (n = 16) | Delta | Empirical Interpretation |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **1** | **Tables Inside README** | **33.3%** (med `0.0`) | **87.5%** (med `3.0`) | **−54.2pp** | Small repos dump CLI flags, config matrices, and file inventories straight into README instead of a docs site. |
| **2** | **External Docs Offloading** | **96.5%** | **43.8%** | **+52.7pp** | Breakouts split *conversion* (README) from *reference* (docs site). Small repos conflate both into one long page. |
| **3** | **Code Blocks Inside README** | **47.4%** (med `0.0`) | **87.5%** (med `3.5`) | **−40.1pp** | Breakouts show **0–1** copy-paste install command and link out; `contrast-low` averages **6.9** code blocks (up to 33). |
| **4** | **Homepage URL Configured** | **80.7%** (`app` 96%) | **50.0%** | **+30.7pp** | Half of under-discovered repos leave the GitHub "About" website link empty, forfeiting top-right conversion traffic. |
| **5** | **Above-Fold Visual Proof** | **91.2%** (`app` 100%) | **62.5%** | **+28.7pp** | **37.5%** of `contrast-low` repos show zero visuals on the first screen (text/code wall), vs. only **8.8%** of breakouts. |
| **6** | **GitHub Topics Configured** | **89.5%** (`app` 96%) | **62.5%** | **+27.0pp** | **37.5%** of `contrast-low` repos have **0 topics** (`contrast/sample-03`, `04`, `05`, `10`, `15`, `16`), making them invisible to topic search. |
| **7** | **Hero Centering & Brand Logo** | **61.4%** / **82.5%** | **37.5%** / **62.5%** | **+23.9pp / +20.0pp** | Breakouts establish instant visual identity in the first 25 lines; small repos often start with bare `# repo-name`. |
| **8** | **Description Tightness** | med **75 chars** | med **135.5 chars** | **−60.5 chars** | Small repos over-explain stack & implementation in the About field; breakouts state user outcome in one tight clause. |
| **9** | **README Word Discipline** | med **896 words** | med **1,432 words** | **−536 words** | `contrast-low` READMEs are **60% wordier** at the median while delivering **50% fewer** non-badge images (median `1.0` vs `2.0`, `4.0` in `app`). |
| **10** | **SPDX License & Zero-Friction Try** | **100%** lic / **52%** app demo | **87.5%** lic / **6%** demo | **+12.5pp / +46pp** | Missing licenses (`contrast/sample-05`, `16`) and absent live demos / store links kill first-visit trust and activation. |

### The Bimodal README Failure Trap in `contrast-low`

Direct inspection of the 16 anonymized contrast repositories shows that under-discovered repos fail in **two opposite ways** rather than a single "lazy README" pattern:

- **Failure Mode A — Under-Packaged Developer Note (6/16 = 37.5%, e.g. `contrast/sample-02`, `04`, `09`, `15`):** Zero non-badge images, zero above-the-fold visual, bare `# title` + paragraph or code block, and frequently 0 topics or no homepage. Even when the underlying engineering is substantial (>300 KB codebase), a first-time visitor cannot tell what the software *looks like* or *does* within 5 seconds.
- **Failure Mode B — Over-Dumped Spec Monolith (7/16 = 43.8%, e.g. `contrast/sample-03`, `07`, `08`, `11`, `12`, `14`):** High effort, wrong architecture — **1,669 to 5,546 words**, **3 to 8 tables**, **8 to 33 code blocks**, inline architecture specs, prerequisites, benchmarks, and API tables all stacked inside a single README with **0–1 `<details>` accordions** and (in over half the cases) **no external docs site**. Readers drown in operational detail before seeing why they should care.
- **Even the Counter-Intuitive "Comparison" Finding (+22.5pp higher in `contrast-low`) Fits This Pattern:** **31.2%** of `contrast-low` repos include inline comparison/benchmark tables vs. only **8.8%** of Group 2 breakouts (`app`: 8%, `plugin`: 5%, `hardware`: 17%). Unlike CLI tools (Group 1: 48%), mature apps and plugins rarely spend README real estate fighting feature-checklist wars — they let **screenshots, live demos, and crisp positioning** ("The Open Source Alternative to Notion") speak first, moving detailed comparisons to docs or landing pages.

### Deep Audit of AI Slop & Mermaid Across Group 2

- **Mermaid (`1/57 = 1.8%`):** The lone breakout Mermaid user in Group 2 is `spacedriveapp/spacedrive` (a clean 9-node `flowchart TB` architecture block showing `people/software -> operations -> daemon -> stores/local/remote/cloud/adapters`). Zero `plugin`, zero `hardware`, and zero `contrast-low` repos used Mermaid. Combined with Group 1 (**0/75**), **only 1 of 132 breakout GitHub repos (0.76%) embeds Mermaid in its README**.
- **AI Slop Audit (`10/57` raw → `8/57 = 14.0%` author-written, `0/57 = 0.0%` with 2+ hits):**
  - **2 false positives removed upon manual line inspection:** `refined-github/refined-github` (`"Next-generation Node.js and TypeScript ORM..."` appears inside a paid **Prisma sponsor blurb**, not the author's prose) and `zsviczian/obsidian-excalidraw-plugin` (`"enterprise-grade"` appears inside a **humility disclaimer**: *"is not an enterprise-grade product... it is a one-person hobby project"*).
  - The remaining 8 single-hit occurrences are mild, single-word idioms (`seamless` ×2 in `lapce` & `obsidian-excalidraw-plugin`, `next-generation` ×2 in `AFFiNE` & `clash-verge-rev`, `empower` in `syncthing`, `revolutionize` in `bruno`, `blazingly fast` in `marimo`, `supercharge` in `vscode-gitlens`, `state-of-the-art` in `Marlin`).
  - **Zero of 57 breakouts** used *"delve"*, *"tapestry"*, *"in today's fast-paced"*, *"look no further"*, *"harness the power"*, *"unlock the full potential"*, *"game-changer"*, *"cutting-edge"*, *"effortlessly"*, *"unleash"*, *"elevate your"*, *"streamline your"*, *"robust and scalable"*, *"comprehensive solution"*, *"all-in-one solution"*, or *"crafted with care"*.

---

## 3. Canonical H2 Section Sequences by Category

Mapping every `##` heading across all 57 breakout repos into canonical functional buckets shows how `app`, `plugin`, and `hardware` sequence reader attention. *(Median Rank `#1` = first H2; Median Relative Position `0.00` = start, `1.00` = final H2.)*

### 3.1 `app` — The Visual Product Storefront (25/25 have H2s)

| H2 Functional Bucket | Prevalence | Median Rank | Median Rel. Pos | Primary Job |
| :--- | :---: | :---: | :---: | :--- |
| **Overview / About / Why** | 36.0% (9/25) | #1.0 | 0.00 | Tight 3–4 bullet value proposition (`memos`, `ghostty`, `localsend`) |
| **Features / Capabilities** | 44.0% (11/25) | #2.0 | 0.11 | Visual or bold-lead capability scan (`excalidraw`, `uptime-kuma`, `glance`, `Stirling-PDF`) |
| **Screenshots / Demo / Preview** | 24.0% (6/25) | #2.5 | 0.18 | Live demo credentials (`immich`, `uptime-kuma`) or secondary UI views |
| **Install / Quickstart / Download** | **80.0%** (20/25) | #2.0 | 0.20 | 1-command `docker run` / `compose`, download table, or install docs link |
| **Usage / Configuration / Build** | 52.0% (13/25) | #4.0 | 0.38 | Collapsible config/build (`glance`), CLI companion (`excalidraw`, `bruno`), upgrade notes |
| **Documentation / Links / Support** | **56.0%** (14/25) | #4.5 | 0.43 | Clean gateway to `docs.*`, FAQ, Discord/Matrix, troubleshooting |
| **Contributing / Contributors** | **80.0%** (20/25) | #6.0 | 0.71 | `CONTRIBUTING.md` pointer + contributor/translation workflow |
| **Community / Sponsors / Credits** | 44.0% (11/25) | #6.0 | 0.73 | Sponsors (`excalidraw`, `uptime-kuma`, `memos`), Discord, ecosystem links |
| **Roadmap / Status / Releases** | 24.0% (6/25) | #5.5 | 0.76 | Status matrix (`ghostty`) or public roadmap link (`AppFlowy`) |
| **License / Legal / Safety** | 52.0% (13/25) | #8.0 | 1.00 | License footer (plus security/backup warnings in `paperless-ngx`, `homepage`) |

### 3.2 `plugin` — The Visual Proof + Config Catalog (18/20 have H2s; 2 use H3s)

| H2 Functional Bucket | Prevalence | Median Rank | Median Rel. Pos | Primary Job |
| :--- | :---: | :---: | :---: | :--- |
| **Screenshots / Demo / Preview** | 15.0% (3/20) | #1.0 | 0.00 | Immediate UI delta proof (often placed *above* first H2, so 90% still have visual above fold!) |
| **Install / Quickstart / Download** | **60.0%** (12/20) | #2.0 | 0.13 | Browser store buttons (`refined-github`, `uBlock`) or plugin-manager snippet (`telescope`, `lazy.nvim`) |
| **Features / Capabilities** | 40.0% (8/20) | #2.0 | 0.19 | Highlight grid (`refined-github`), theme variants (`tokyonight.nvim`), or query examples (`obsidian-dataview`) |
| **Usage / Configuration / Build** | **60.0%** (12/20) | #4.0 | 0.33 | Default `setup{}` block, keybindings, queries, `<details>` plugin/port tables |
| **Documentation / Links / Support** | **60.0%** (12/20) | #4.0 | 0.56 | Wiki / Publish / Docs site handoff + `:help` / troubleshooting |
| **Contributing / Contributors** | 45.0% (9/20) | #6.0 | 0.75 | Dev setup (`yarn dev` / `pnpm dev`) & PR rules |
| **Community / Sponsors / Credits** | 35.0% (7/20) | #6.0 | 1.00 | Maintainer sponsorship (`obsidian-tasks`, `refined-github`), acknowledgements |

### 3.3 `hardware` — The Router-or-Hub Split (10/12 have H2s)

Hardware splits cleanly into **5 minimal router READMEs** (`<= 200` words: `esphome` 57w, `klipper` 67w, `zmk` 102w, `meshtastic` 152w, `qmk` 191w) and **7 structured ecosystem hubs** (`652–2,005` words: `PX4` 652w, `flipperzero-firmware` 780w, `SlimeVR` 1,172w, `betaflight` 1,234w, `micropython` 1,386w, `Marlin` 1,657w, `Tasmota` 2,005w):

| H2 Functional Bucket | Prevalence | Median Rank | Median Rel. Pos | Primary Job |
| :--- | :---: | :---: | :---: | :--- |
| **Overview / About / Why** | 33.3% (4/12) | #1.0 | 0.00 | Supported chip families, architecture, design philosophy (`Tasmota`, `PX4`, `MicroPython`) |
| **Install / Quickstart / Download** | 41.7% (5/12) | #2.0 | 0.09 | WebInstaller (`Tasmota`), Docker SITL (`PX4`), or Releases link |
| **Features / Capabilities** | 33.3% (4/12) | #3.0 | 0.21 | Supported MCUs/boards/vehicles visual grid or capability matrix (`PX4`, `Marlin`, `Tasmota`) |
| **Usage / Configuration / Build** | **50.0%** (6/12) | #4.0 | 0.27 | Exact build/flash commands (`./fbt flash_usb`, `make px4_sitl`, Docker devcontainer) |
| **Documentation / Links / Support** | **50.0%** (6/12) | #7.0 | 0.57 | User Docs vs. Developer/Doxygen Docs split + hardware support boundaries (`betaflight`) |
| **Community / Sponsors / Credits** | 33.3% (4/12) | #7.0 | 0.58 | Discord, Weekly Dev Call, Citation BibTeX (`PX4`), Governance, Maintainer credits |
| **Contributing / Contributors** | **58.3%** (7/12) | #7.0 | 0.67 | PR rules, target-submission policy, repo directory map (`flipperzero`, `micropython`) |
| **License / Legal / Safety** | 16.7% (2/12) | #8.5 | 0.62 | Mains electrocution warning (`Tasmota`), *"Not for production"* branch warning (`Marlin`), GPL obligations |

---

## 4. Concrete Structural Blueprints from Standout Repositories

### 4.1 `app` Blueprint — Desktop, Web & Self-Hosted Applications

**Empirical Targets:** `500–1,400 words` (100–230 lines) · `0–6 badges` · `100%` above-the-fold visual · `100%` external docs link · `homepage` set · `8–15` GitHub topics · `60–115 char` repo description.

#### Variant A: Minimalist Self-Hosted Storefront *(modeled on `usememos/memos`, `Stirling-Tools/Stirling-PDF`, `immich-app/immich`, `paperless-ngx/paperless-ngx`)*

Best for Docker-first self-hosted web apps and privacy-first personal tools:

1. **Theme-Aware Brand Lockup + Tight Pitch (Lines 1–20):**
   - Centered `<picture>` SVG wordmark (`prefers-color-scheme: dark` + light fallback, `width="220"`–`"300"`).
   - 1-sentence value proposition + 1–2 sentence explanation (zero buzzwords).
   - Single inline link bar (`Demo · Install · Docs · Discord`) + **2–5 restrained badges** (Docker pulls, latest release, license, Discord).
2. **Hero UI Screenshot Above the Fold:**
   - Full-width product screenshot, ideally wrapped in `<picture>` with light + dark UI captures (`usememos/memos`, `paperless-ngx/paperless-ngx`, `excalidraw/excalidraw`).
3. **Optional Trust/Safety Alert (`> [!WARNING]` / `> [!NOTE]`):**
   - One crisp callout if user data is at risk (`immich`: 3-2-1 backup warning; `paperless-ngx`: untrusted host warning; `uptime-kuma`: NFS warning & anti-impersonation warning).
4. **Live Demo or Core Capabilities (4–6 Bold-Lead Bullets):**
   - If hosted demo exists, provide clickable URL + login credentials (`immich`, `paperless-ngx`, `uptime-kuma`).
   - 4–6 scannable `**Outcome.** Concrete detail.` bullets — then link to full feature list in docs.
5. **Single-Command Quick Start:**
   - One copy-paste `docker run` or `docker compose` snippet + localhost URL, followed by *"Other deployment options (Kubernetes, binary, Helm) -> [Deployment Guide]"*.
6. **Compact Footer:**
   - Ecosystem/Integrations (CLI, browser clipper, MCP server) -> Sponsors -> Contributing -> License.

#### Variant B: Rich Visual / Accordion Product Hub *(modeled on `excalidraw/excalidraw`, `glanceapp/glance`, `marimo-team/marimo`, `localsend/localsend`, `ghostty-org/ghostty`)*

Best for cross-platform desktop apps, developer IDEs/notebooks, and deeply configurable dashboards:

- **Full-Width Combined Hero Banner (`excalidraw`):** Merge brand logo + UI preview into one `<picture>` dark/light banner so users grasp the entire interface in <2 seconds.
- **GIF-per-Capability Narrative (`marimo`):** Pair each core workflow claim with a short focused GIF (`width="700px"`) and a 4-column interactive HTML card grid linking directly to live browser examples.
- **Progressive Disclosure via `<details>` (`glance`):** Keep the rendered page under 2 screens tall by collapsing long sample YAML configs, alternative install tracks (Docker manual, Linux binary, Windows, 3rd-party scripts), Common Issues, and FAQ inside `<details><summary><strong>...</strong></summary>`.
- **Multi-Channel Download & Compatibility Tables (`localsend`):** For 4+ OS desktop/mobile apps, put a single compact **OS × Package Manager** matrix (Winget/Scoop/Homebrew/Flathub/App Store/Play Store/F-Droid) plus a **Minimum OS Version** table.
- **Transparent Status / Commercial Split (`ghostty`, `excalidraw`, `bruno`):** If an app is open-core or has explicit non-goals, state the boundary plainly (*"Bruno is offline-only. There are no plans to add cloud-sync, ever."* / `excalidraw`'s clean `## Excalidraw+` tier section / `ghostty`'s `✅/❌` roadmap status table).

---

### 4.2 `plugin` Blueprint — Editor, Browser, PKM & Platform Extensions

**Empirical Targets:** `500–1,800 words` (expand up to ~3,500 only with `<details>` accordions or visual galleries) · `0–5 badges` (`35%` run 0 badges!) · `90%` above-the-fold visual · `50–85 char` description · `5–10` topics.

Plugins succeed by showing **the exact host-app delta immediately** (what changes inside VS Code, Neovim, Chrome, Firefox, or Obsidian) and making **installation into the host platform frictionless**:

1. **Compact Host-Context Header (Lines 1–25):**
   - Centered or inline icon (`width="45"`–`"128"`) + H1 + 1-line pitch explicitly naming the **host platform** (*"Task management for the Obsidian knowledge base"*, *"Browser extension that simplifies the GitHub interface"*, *"A modern plugin manager for Neovim"*).
   - Quick link bar (`Install · Configure · Docs`) and either **0 badges** (`tokyonight.nvim`, `obsidian-tasks`, `clash-verge-rev`) or **2–5 store/release badges**.
2. **Immediate Visual Delta Proof (Above the Fold):**
   - **Themes / Visual UI Plugins:** 2×2 HTML `<table>` comparing variants side-by-side (`tokyonight.nvim`: Moon / Storm / Night / Day; `clash-verge-rev`: Dark | Light; `uBlock`: Basic Mode | Advanced Mode).
   - **Interaction / Workflow Plugins:** 1 crisp hero screenshot (`lazy.nvim`), focused GIF (`telescope.nvim`), or 2-column `Highlights` before/after table (`refined-github`).
   - **Query / DSL Plugins:** Paired `code snippet -> rendered screenshot` examples (`obsidian-dataview`, `obsidian-tasks`).
3. **Host-Native Installation Block (Zero Ambiguity):**
   - **Browser extensions:** Prominent store buttons/table (`Chrome Web Store`, `Firefox Add-ons`, `Safari / Edge`, plus explicit browser/Manifest status like `uBlock`'s compatibility table).
   - **Editor plugins:** Explicit **Requirements** (minimum Neovim/VS Code version, LuaJIT, Nerd Font, `ripgrep`/`fd`) + copy-paste plugin-manager snippet (`lazy.nvim` spec) + verification command (`:checkhealth`).
   - **Obsidian / Raycast plugins:** Numbered 3-step in-app community browser install instructions (`obsidian-tasks`).
4. **Collapsible Deep Reference (`<details>`):**
   - Follow `folke/tokyonight.nvim` (7 `<details>`), `catppuccin/catppuccin` (41 `<details>`), and `folke/trouble.nvim` (3 `<details>`): **never** dump a 50-row supported-plugin list, default config blob, or palette table inline — wrap every reference list in `<details><summary>...</summary>`.
5. **Docs Handoff & Maintainer Sustainability:**
   - Link to dedicated docs (`lazy.folke.io`, Obsidian Publish, Wiki) and end with brief Development (`yarn dev`) + Sponsor/Acknowledgements footer.

---

### 4.3 `hardware` Blueprint — Embedded Firmware, IoT & Robotics

**Empirical Targets:** Choose intentionally between **Router Mode** (`50–200 words`, 15–40 lines) and **Ecosystem Hub Mode** (`650–1,700 words`, 120–220 lines) · **Dark/Light `<picture>` banner strongly recommended** (`41.7%` adoption — highest in Group 2!) · `100%` external docs link · `3–7 badges` · `8–15` topics · `50–90 char` description.

#### Variant A: Minimal Docs Router *(modeled on `esphome/esphome`, `meshtastic/firmware`, `qmk/qmk_firmware`, `zmkfirmware/zmk`)*
Use when an organization already operates a comprehensive web portal (`esphome.io`, `meshtastic.org`, `docs.qmk.fm`) where flashing tools, board selectors, and wiring guides live:
1. Theme-aware `<picture>` logo (`esphome`) + 3–6 crisp status badges (Release, CI, Discord, License).
2. 1–2 sentence identity statement naming target hardware/MCU families.
3. Clean horizontal hub links: `Documentation · Flasher / Downloads · Discussions · Issues`.
4. Foundation/Sponsor lockup (optional) — total length **15–40 lines**.

#### Variant B: Full Firmware / Robotics Hub *(modeled on `PX4/PX4-Autopilot`, `flipperdevices/flipperzero-firmware`, `arendst/Tasmota`, `MarlinFirmware/Marlin`, `betaflight/betaflight`, `micropython/micropython`)*
Use when developers and makers land on GitHub to check **board compatibility**, **compile/flash**, or **triage hardware vs. firmware bugs**:
1. **Theme-Aware Banner/Logo + Trust Badges:** `<picture>` dark/light banner (`flipperzero-firmware`, `esphome`) or SVG logo (`PX4`, `Tasmota`, `betaflight`) + Release / CI / OpenSSF / Discord badges.
2. **User vs. Developer Split Navigation (First 20 Lines):**
   - Explicitly separate **End-User Docs / Web Flasher** from **Developer / Doxygen / Build Docs** (`flipperzero-firmware`, `PX4`, `Tasmota`). Hardware repos serve two starkly different personas (makers flashing binaries vs. firmware C/C++ engineers).
3. **Supported Hardware / Platform Matrix:**
   - Visual icon row (`PX4`'s 4-column SVG airframe table: Multicopter / Fixed Wing / VTOL / Rover) OR concise MCU/Board table (`Marlin`'s Platform × MCU × Example Boards, `Tasmota`'s chip family list + capability table, `MicroPython`'s flash/RAM footprint + Support Tiers).
4. **Zero-Friction Try / Build / Flash Path:**
   - **Browser WebInstaller / Companion App** for non-coders (`Tasmota WebInstaller`, `Betaflight App PWA`).
   - **1-command Docker SITL / Devcontainer** for instant reproducible builds without toolchain pain (`PX4`: `docker run ... px4io/px4-sitl:latest`; `betaflight`: `.devcontainer`; `flipperzero`: `./fbt` & `./fbt flash_usb`).
5. **Explicit Safety, Bricking & Support Boundaries (Hardware-Specific Trust Multiplier):**
   - Electrical / physical safety disclaimer where applicable (`Tasmota`: mains electrocution warning).
   - Branch stability warning (`Marlin`: *"Not for production use. Use with caution!"*) and recovery/un-bricking link (`flipperzero`: `Hardware combos and Un-bricking`).
   - Clear **Hardware vs. Firmware Ownership** statement (`betaflight`: *"We fix Betaflight. Manufacturers support their hardware. Pilots own their builds."*).
6. **Repo Map + Academic/Governance Footer:**
   - 8–10 line directory map (`flipperzero`, `micropython`) so C/C++ contributors find `targets/`, `drivers/`, and `ports/` immediately.
   - Optional BibTeX + Zenodo DOI (`PX4`) for robotics/research hardware, plus explicit GPL/BSD licensing notes.

---

## 5. Actionable Rules & Calibrated Thresholds for `repo-craft`

Synthesizing Group 2's 57 breakouts against the 16 `contrast-low` repos yields concrete, empirically calibrated rules for `repo-craft`'s generator and auditor:

| Rule ID | Dimension | `app` Target | `plugin` Target | `hardware` Target | Anti-Pattern Trigger (Flag as Warning) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R1** | **README Length Budget** | `500–1,400 words` (hard ceiling `2,100w`) | `500–1,800 words` (use `<details>` if `>1,500w`) | Router: `50–200w` · Hub: `650–1,700w` | `>2,000 words` with **0 external docs links** and **0 `<details>`** ("Monolith Spec Dump"). |
| **R2** | **Docs Offloading** | Mandatory (`100%` of breakouts) | Strongly expected (`90%`) | Mandatory (`100%`) | Reference tables (`>=3`) or `>=8` code blocks inline without a docs/wiki link. |
| **R3** | **Above-the-Fold Proof** | Logo/banner + tagline + **UI screenshot** in top 45 lines (`100%`) | Icon/title naming **host app** + **UI delta visual** (`90%`) | Theme-aware logo/banner + **User vs. Dev links** (`75%+`) | Zero non-badge visuals in the first 45 lines of an `app` or UI `plugin`. |
| **R4** | **Theme-Aware Visuals** | Prefer `<picture>` `prefers-color-scheme` (`20%` vs `4%` fragment) | Use `<picture>` for logos/banners; 2×2 grid for themes | Strongly prefer `<picture>` (`41.7%` total theme adapt!) | Using `#gh-dark-mode-only` on new repos (deprecated in favor of `<picture>`), or transparent dark-text SVG logo with no dark variant. |
| **R5** | **Diagram Policy** | Custom SVG/PNG `<picture>` (Mermaid = `4%`) | Screenshots / GIFs / 2×2 HTML grids (Mermaid = `0%`) | SVG hardware/vehicle icons or static PNGs (Mermaid = `0%`) | Auto-generating sprawling Mermaid diagrams in README by default (**1.8%** real-world use). |
| **R6** | **Badge Restraint** | `0–6` badges (median `4`; `16%` use `0`) | `0–5` badges (median `2`; `35%` use `0`) | `0–7` badges (median `4`; `25%` use `0`) | `>=10` badges or multi-row vanity badge walls (hits `contrast-low` bloat pattern). |
| **R7** | **Table & Code Restraint** | `0–1` table, `1–3` code blocks (1-command Docker/install) | `0–2` tables, collapse long lists in `<details>` (`30%`) | `0–2` tables (MCU/board matrix), `1–4` build/flash blocks | `>=3` raw tables or `>=8` code blocks uncollapsed in an `app`/`hardware` README (`contrast-low` median is 3 tables / 3.5 code blocks). |
| **R8** | **GitHub Repo Metadata** | Homepage **required** (`96%`), **8–15 topics** (med `12`), desc **60–115c**, SPDX license | Homepage recommended (`65%`), **5–10 topics**, desc **45–85c**, SPDX license | Homepage expected (`75%`), **6–14 topics**, desc **45–95c**, SPDX license | Empty homepage on an `app`, **0 topics** (`37.5%` of `contrast-low`), missing SPDX license (`12.5%` of `contrast-low`), or `>140 char` keyword-stuffed description. |
| **R9** | **Conversion & Activation** | Include **Live Demo** (`52%`) and/or **Docker 1-liner** (`52%`) + OS download channels | Include **Direct Store/Marketplace links** (`45%`) or host plugin-manager snippet | Include **Web Flasher / SITL Docker** + **Supported MCU/Board** list + **Safety/Scope disclaimer** | Explaining architecture for 500 words before giving the user a way to run, install, or preview the project. |
| **R10** | **Anti-Slop Guard** | `0` banned buzzwords (audited multi-hit rate = `0.0%` across all 57 breakouts) | Same — concrete host-app verbs only | Same — exact chip, protocol & safety language only | Any `>=2` hits from the AI-slop lexicon (`delve`, `tapestry`, `unleash`, `supercharge`, `game-changer`, `cutting-edge`, `effortlessly`, `harness the power`, `comprehensive/all-in-one solution`). |
