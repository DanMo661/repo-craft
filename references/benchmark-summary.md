# Empirical GitHub Presentation Benchmark (n = 148)

> **Source dataset:** [`research/data/combined_148_repos.json`](../research/data/combined_148_repos.json) · **Reproducible merge:** [`research/scripts/merge_benchmarks.py`](../research/scripts/merge_benchmarks.py)
> **Sample:** **132 global breakout open-source repositories** across 6 archetypes (`25 cli`, `25 library`, `25 ai-agent`, `25 app`, `20 plugin`, `12 hardware`; median **38,802★**) contrasted against **16 actively maintained under-discovered repositories** (`5–40★`, `size > 250 KB`, anonymized as `contrast/sample-01`..`16`).

---

## 1. Unified Cross-Archetype Metrics

| Metric | `cli` (25) | `library` (25) | `ai-agent` (25) | `app` (25) | `plugin` (20) | `hardware` (12) | **Breakout All (132)** | `contrast-low` (16) | **Delta (Brk − Low)** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Median Stars** | 36,910 | 37,972 | 93,277 | 65,537 | 14,241 | 12,870 | **38,802** | 9 | — |
| **Median README Lines** | 402 | 131 | 187 | 165 | 221 | 124.5 | **190** | 145.5 | +44.5 |
| **Median README Words** | 1,338 | 569 | 963 | 879 | 1,411 | 716 | **976** | 1,432 | **−456 (−32%)** |
| **Median About Chars** | 44 | 66 | 61 | 104 | 59.5 | 62.5 | **61** | 135.5 | **−74.5 (2.2× tighter)** |
| **External Docs Link** | 84.0% | 100.0% | 96.0% | 100.0% | 90.0% | 100.0% | **94.7%** | 43.8% | **+50.9pp** |
| **Tables in README** | 52.0% | 24.0% | 48.0% | 24.0% | 45.0% | 33.3% | **37.9%** | 87.5% | **−49.6pp** |
| **Homepage URL Set** | 52.0% | 100.0% | 92.0% | 96.0% | 65.0% | 75.0% | **81.1%** | 50.0% | **+31.1pp** |
| **Hero Centered** | 64.0% | 68.0% | 76.0% | 80.0% | 55.0% | 33.3% | **65.9%** | 37.5% | **+28.4pp** |
| **Above-Fold Visual** | 92.0% | 88.0% | 88.0% | 100.0% | 90.0% | 75.0% | **90.2%** | 62.5% | **+27.7pp** |
| **GitHub Topics (`>=1`)** | 88.0% | 92.0% | 76.0% | 96.0% | 85.0% | 83.3% | **87.1%** | 62.5% | **+24.6pp** |
| **Logo or Banner** | 88.0% | 88.0% | 88.0% | 88.0% | 80.0% | 75.0% | **85.6%** | 62.5% | **+23.1pp** |
| **Dark/Light `<picture>`** | 20.0% | 32.0% | 36.0% | 20.0% | 10.0% | 25.0% | **24.2%** | 12.5% | +11.7pp |
| **`#gh-dark/light` Legacy** | 0.0% | 4.0% | 0.0% | 4.0% | 0.0% | 16.7% | **3.0%** | 0.0% | — |
| **Median Badges (`0`-badge %)** | 4 (4%) | 4 (16%) | 5 (28%) | 4 (16%) | 2 (35%) | 4 (25%) | **4 (19.7%)** | 4.5 (25%) | — |
| **GIF or Native Video** | 40.0% | 8.0% | 12.0% | 20.0% | 30.0% | 0.0% | **19.7%** | 12.5% | +7.2pp |
| **Non-Badge SVG** | 44.0% | 60.0% | 36.0% | 52.0% | 25.0% | 41.7% | **43.9%** | 31.2% | +12.7pp |
| **Mermaid Diagram** | 0.0% | 0.0% | 0.0% | 4.0% | 0.0% | 0.0% | **0.8%** (1/132) | 0.0% | +0.8pp |
| **`<details>` Accordions** | 28.0% | 16.0% | 24.0% | 8.0% | 30.0% | 0.0% | **18.9%** | 6.2% | +12.7pp |
| **GitHub Alerts** | 20.0% | 8.0% | 24.0% | 24.0% | 20.0% | 8.3% | **18.2%** | 6.2% | +12.0pp |
| **License Present\*** | 100.0% | 100.0% | 88.0% | 100.0% | 100.0% | 100.0% | **97.7%** | 87.5% | +10.2pp |

*\*Among breakout repos with a detected license (`97.7%`), `87.1%` carry standard SPDX IDs and `10.6%` use custom/"Other" licenses.*

---

## 2. Seven Evidence-Backed Rules Driving `repo-craft`

1. **Conversion vs. Reference Split (`+50.9pp` docs offloading, `−49.6pp` inline tables):** Breakout repos treat `README.md` as a 15-second storefront (median `976` words, `0` tables) and move deep config/API matrices to `docs/` or `<details>`. Under-discovered repos fail bimodally: **37.5%** ship zero visuals, while **43.8%** dump `1,669–5,546`-word spec monoliths with 3–8 tables inline.
2. **Above-the-Fold Visual Proof (`90.2%` overall, `100%` apps, `92%` CLIs):** Almost every breakout repo proves what it looks like or does inside the top 45 lines—UI screenshots (`app`), terminal recordings/benchmarks (`cli`), or SVG wordmark + runnable 6–15 line API taste (`library`).
3. **HTML5 `<picture>` Beat Legacy `#gh-dark-mode-only` 8-to-1 (`24.2%` vs. `3.0%`):** Always ship light/dark assets via `<picture><source media="(prefers-color-scheme: dark)">` with opaque rounded cards so text stays readable even if a viewer's GitHub theme overrides their OS theme.
4. **Mermaid Is Practically Absent in Top READMEs (`0.8%`, 1/132):** Only `spacedriveapp/spacedrive` embeds Mermaid. Top repos prefer custom light/dark `<picture>` SVGs/PNGs or 5–8 line ASCII mental-model loops over cramped Mermaid graphs.
5. **Tighter Metadata Wins Discovery:** Breakout `About` descriptions are **2.2× shorter** (`61` vs. `135.5` chars), **87.1%** set curated topics (median `8`), **81.1%** set a homepage URL, and **97.7%** include a license (`87.1%` standard SPDX, `10.6%` custom/"Other").
6. **Badge Restraint & Near-Zero AI Slop:** Median badge count is **4** (`19.7%` use **0 badges**, rising to `28%` in `ai-agent` and `35%` in `plugin`). Zero of 132 repos use *"unleash"*, *"supercharge"*, *"game-changer"*, *"harness the power"*, *"one-stop"*, *"comprehensive solution"*, or *"cutting-edge"*.
7. **2026 Agent-Native Signals:** **48%** of top `ai-agent` repos expose MCP instructions, **24%** mention Agent Skills, and leading libraries/agents (`browser-use`, `pydantic`, `polars`) now surface `llms.txt` or copy-paste agent install prompts right in the hero.
