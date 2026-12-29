# `repo-craft` — Competitive Landscape, Reader Psychology, Anti-Slop & UX Specification

> **Document Scope:** Research synthesis and engineering specification for `repo-craft`, an open-source Agent Skill (`SKILL.md`) for global single-project GitHub presentation (README copy + visual assets + repository metadata).  
> **Audience:** Skill authors, linter/script implementers, and copywriting prompt designers.  
> **Ground-Truth Policy:** Competitor facts and community norms verified against public GitHub repositories, Hacker News ("Show HN") discussions, Reddit/V2EX/Zhihu developer threads, Wikipedia `WP:AISIGNS`, and the `skills.sh` ecosystem (as of Dec 2026).

---

## 1. Competitive Landscape & Differentiation Matrix

### 1.1 Existing Tools, Templates & Agent Skills

The GitHub presentation ecosystem is split into four disconnected silos: **static templates**, **text-only generators**, **point visual/release utilities**, and **early single-purpose Agent Skills**.

| Tool / Project | Category | Footprint (Approx.) | Core Capability | Critical Blind Spots |
| :--- | :--- | :--- | :--- | :--- |
| **[`octokatherine/readme.so`](https://github.com/octokatherine/readme.so)** | Web WYSIWYG Builder | ~4.6k ★ | Drag-and-drop modular sections with live Markdown preview. | Manual copy-paste; zero codebase awareness; encourages boilerplate bloat; no visual creation or dark-mode QA. |
| **[`kefranabg/readme-md-generator`](https://github.com/kefranabg/readme-md-generator)** | Interactive CLI | ~11.1k ★ | Reads `package.json`, runs a ~15-question CLI wizard to scaffold a README. | JS/Node-centric; high interview friction; static template output; no code verification, visuals, or anti-slop guardrails. |
| **[`othneildrew/Best-README-Template`](https://github.com/othneildrew/Best-README-Template)** | Static Template Repo | ~16.5k ★ | Widely forked "complete" boilerplate (logo, badges, Roadmap, Contributing, Acknowledgements). | #1 source of placeholder rot (`yourusername/yourrepo`, empty Roadmaps, boilerplate Contributing walls on tiny tools). |
| **[`RichardLitt/standard-readme`](https://github.com/RichardLitt/standard-readme)** | Specification | ~6.4k ★ | Strict section-order standard and compliance badge for predictable library docs. | Purely structural; solves uniformity for libraries, not conversion, visual proof, or product positioning. |
| **[`matiassingers/awesome-readme`](https://github.com/matiassingers/awesome-readme)** | Curated Gallery | ~21.9k ★ | Curated examples of high-craft READMEs for manual inspiration. | Reference list only; zero automation or linting. |
| **[`eli64s/readme-ai`](https://github.com/eli64s/readme-ai)** | Standalone LLM CLI | ~2.9k ★ | Parses repository tree & manifests via LLM to generate full README + tech badges. | Heavy "AI slop" fingerprint (generic bullets, emoji headers, folder-paraphrasing, badge walls); no visual capture or dark-mode check. |
| **[`wei/socialify`](https://github.com/wei/socialify)** | Visual Point Tool | ~2.2k ★ | Generates clean Open Graph (`1280×640`) social preview & header cards via web UI/URL. | Only makes text/badge cards; cannot capture app UI, CLI output, or architecture diagrams; not integrated into repo workflows. |
| **[`charmbracelet/vhs`](https://github.com/charmbracelet/vhs)** | Visual Point Tool | ~21.6k ★ | Declarative `.tape` scripts that render crisp terminal GIF/WebM demos for CLIs/TUIs. | Standalone CLI utility; author must hand-write tapes, tune timing, and manually wire into Markdown. |
| **[`orhun/git-cliff`](https://github.com/orhun/git-cliff)** | Release Point Tool | ~12.5k ★ | Generates `CHANGELOG.md` from Conventional Commits. | Release history only; does not cover README, visuals, or repo discovery metadata. |
| **[`pekral/github-readme-generator`](https://github.com/pekral/github-readme-generator)** | Agent Skill (`SKILL.md`) | Emerging | Audits/writes `README.md` by mapping claims strictly to verified repo files. | Closest copy-side peer, but text-only: no visual asset pipeline, no dark/light render QA, no bilingual sync, no deterministic anti-slop linter, no metadata/launch kit. |
| **[`github/awesome-copilot`](https://github.com/github/awesome-copilot)** (`create-readme`, `readme-blueprint-generator`) & **[`glincker/claude-code-marketplace`](https://github.com/glincker/claude-code-marketplace)** / **[`normieg/Readme-gen`](https://github.com/normieg/Readme-gen)** | Agent Skills (`SKILL.md`) | Emerging | Scans manifests/directory trees to scaffold standard GFM sections inside Copilot/Claude Code/Codex. | Template-driven scaffolding without anti-slop scoring, visual asset generation, dark-mode auditing, or Show HN / discovery metadata. |
| **[`blader/humanizer`](https://github.com/blader/humanizer)** & **[`hardikpandya/stop-slop`](https://github.com/hardikpandya/stop-slop)** | Anti-Slop Writing Skills | Popular | Strips LLM writing clichés (based on `WP:AISIGNS`) and rhythmic tells from general prose. | General prose editors only: English-centric, zero codebase truth-checking, zero Markdown/README structural rules, zero visual/metadata scope. |

### 1.2 Feature & Capability Matrix

| Capability | Static Templates (`Best-README`, `readme.so`) | CLI Generators (`readme-md-gen`, `readme-ai`) | Point Visual Tools (`socialify`, `vhs`) | Existing README Skills (`pekral`, `awesome-copilot`) | Anti-Slop Skills (`stop-slop`, `humanizer`) | **`repo-craft` (Target)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Code-Truth Verification** (real flags, deps, entrypoints, license) | ❌ | ⚠️ Partial | ❌ | ✅ | ❌ | **✅ Strict** |
| **Archetype-Adaptive Layout** (CLI vs Lib vs Web App vs Skill) | ❌ | ⚠️ Weak | ❌ | ⚠️ Basic | ❌ | **✅ Native** |
| **Visual Asset Pipeline** (hero, diagrams, VHS recipes, `1280×640` OG) | ❌ | ❌ | ✅ Single-purpose | ❌ | ❌ | **✅ Unified** |
| **Dark & Light Mode QA** (`<picture>` + dual-theme visual check) | ❌ | ❌ | ⚠️ Manual | ❌ | ❌ | **✅ Built-in** |
| **Deterministic Anti-Slop Gate** (EN + ZH regex/AST linter + rules) | ❌ | ❌ (often creates slop) | ❌ | ❌ | ⚠️ Prompt-only (EN) | **✅ Hybrid (LLM + Python)** |
| **Repo Discovery & Launch Kit** (`About`, `Topics`, Show HN, `gh` cmd) | ❌ | ❌ | ⚠️ OG only | ❌ | ❌ | **✅ Complete** |
| **Bilingual EN/ZH Sync** (anti-drift, idiomatic transcreation) | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ Built-in** |
| **Low-Friction UX** (codebase-first inference, 10s confirmation) | ❌ | ❌ (15-Q quiz) | ⚠️ Manual | ⚠️ Varies | ✅ | **✅ 1-step confirm** |

### 1.3 Why Developers Still Ship Ugly or Untrustworthy READMEs

Even with 20k-star templates and LLMs everywhere, most GitHub repos still fail first-impression inspection for six systemic reasons:

1. **Template Bloat & Placeholder Rot:** Copying `Best-README-Template` onto a 400-line utility saddles it with a 10-item Table of Contents, a generic "Built With" badge wall, an unedited `Roadmap: [ ] Add more features`, and boilerplate Git fork instructions that waste 40% of the page.
2. **Zero Code-Truth Verification:** Templates and careless LLM prompts invent flags (`--verbose` when only `-v` exists), print unpublished `npm install` / `pip install` commands, or omit required env vars. On HN/Reddit, a single broken copy-paste command causes immediate tab-close.
3. **Siloed Text vs. Visual Workflows:** Text tools emit Markdown; visual tools (`vhs`, `socialify`, screenshot editors) live in separate workflows. Authors either skip visuals completely (wall of text) or paste AI-generated cyberpunk logos that scream "wrapper project."
4. **Dark-Mode Blindness:** Roughly half of GitHub developers browse in Dark Mode. Transparent PNGs/SVGs with dark lines disappear on `#0d1117`, and raw bright screenshots clash violently without `<picture>` theme switching.
5. **Severe AI Slop Fatigue (2024–2026 Backlash):** Developers on HN, Reddit (`r/programming`, `r/golang`, `r/rust`), and V2EX have developed hair-trigger pattern recognition for LLM READMEs (`🚀 **Blazingly Fast**: Seamlessly supercharge...` / `一站式全面赋能`). Unedited AI copy now actively **destroys** trust — some subreddits explicitly ban low-effort AI-slop project posts.
6. **Ignoring the Repo Shell & Ecosystem Trust:** Tools stop at `README.md`, ignoring the `About` description, `Topics`, `1280×640` Social Preview, and GitHub Release state — even though social cards and search snippets determine whether a visitor clicks in the first place. *(Note: Following the Dec 2026 `skills.sh` "LeaderboardCoup" supply-chain incident involving malicious install-time scripts, developers also heavily scrutinize Agent Skills themselves. `repo-craft` must be strictly transparent: readable `SKILL.md`, auditable local Python scripts, zero silent remote fetches or hidden shell execution.)*

### 1.4 `repo-craft`'s Unique Positioning & Moat

> **Positioning:** `repo-craft` is the first **end-to-end single-project GitHub presentation pipeline** built as a transparent Agent Skill — uniting **code-verified technical copy**, **dark/light-aware visual assets**, **bilingual EN/ZH deterministic anti-slop linting**, and **repository discovery metadata** under a 10-second codebase-first UX.

**Defensible Moat (5 Pillars):**
1. **Closed-Loop Code Truth + Anti-Slop Gate:** Every command, flag, dependency, and link is checked against the working tree, and every sentence passes a deterministic Python slop linter (EN + ZH) before delivery.
2. **Visuals Are First-Class, Not an Afterthought:** Pairs Markdown generation with dark/light `<picture>` assets, `1280×640` Social Preview generation, Mermaid/SVG architecture diagrams, and declarative VHS `.tape` recipes for CLIs.
3. **Archetype Intelligence:** Adapts structure strictly to what the repo *is* (a CLI gets a terminal demo + install matrix; a library gets a 5-line API snippet + non-goals; a self-hosted web app gets screenshots + Docker Compose; an Agent Skill gets `npx skills add` + trigger examples).
4. **Global + Bilingual Native:** Built from day one for both English global reach (HN/Reddit/GitHub Search) and idiomatic Chinese open-source communities (V2EX/Juejin/HelloGitHub) — eliminating both English hype-slop and Chinese PPT-slop (`赋能`/`一站式`).
5. **10-Second Author UX:** Reads the repo first, proposes a 3-bullet hypothesis, confirms once, and ships — zero 15-question interrogation.

---

## 2. Open-Source Reader Psychology (The 10-Second Conversion Funnel)

Developers arriving from **Hacker News ("Show HN")**, **Reddit**, **X/Twitter**, or **GitHub Search/Trending** do not read READMEs top-to-bottom. They execute a ruthless, staged triage funnel to decide whether to **close the tab**, **star for later**, or **try it now**.

```text
[Pre-Click: 0s]       Repo Name + About + OG Social Card (1280×640)
        │             "Is this relevant to a problem I recognize?"
        ▼
[Stage 1: 0–3s]       H1 + 1–2 Sentence Hook (Above the Fold)
        │             "What category is this, and what's the concrete delta?"
        ▼
[Stage 2: 3–10s]      Hero Visual / GIF / 5-Line Code Snippet
        │             "Show me it actually working — no marketing prose."
        ▼
[Stage 3: 10–30s]     Proof, Non-Goals, Honest Comparison, Dependencies
        │             "Is this author pragmatic and honest, or selling hype?"
        ▼
[Stage 4: 30s+]       Copy-Paste Quickstart (<30s to first success)
                      "Can I run this right now without yak-shaving?"
```

### 2.1 Funnel Breakdown & Failure Modes

#### Stage 0 — Pre-Click (Outside the README)
* **What readers see:** Repo slug, GitHub `About` description, social preview card (X/Discord/Slack), star count, and last commit date.
* **Win condition:** Instant plain-English classification.
* **Instant bounce:** Cryptic project name (`NexusAI`) paired with an empty `About` field or generic auto-generated GitHub avatar card.

#### Stage 1 — 0–3 Seconds: Orientation ("What is it?")
* **Reader's mental question:** *"What category of software is this, and how is it concretely different from what I already use?"*
* **Win condition:** A plain-English opening sentence naming the **category**, **mechanism/constraint**, and **concrete delta**.
  * *Pattern:* "`<Name>` is a `<category>` that `<specific action>` without `<common pain point>`."
* **Fatal failure mode — The "Mystery Meat" Intro:** Starting with adjectives (*"A blazing-fast, modular, next-gen developer toolkit..."*) or diving directly into `npm install` before explaining what the project does. HN readers consistently cite this as their #1 README pet peeve.

#### Stage 2 — 3–10 Seconds: Show Me! (Immediate Tangible Proof)
* **Reader's mental question:** *"What does it actually look or feel like in practice?"*
* **Win condition:** Place the highest-signal proof artifact directly below the 1–2 sentence hook (still above or near the fold):
  * **GUI / Web / Desktop / TUI:** Crisp screenshot (dark/light aware) or short 5–10s GIF/WebM showing a real task, not a login screen.
  * **CLI Tool:** Terminal recording (`vhs` GIF) or a 6-line literal `$ command` → output block.
  * **Library / SDK:** A 5–10 line idiomatic, **domain-agnostic** code example (`User`, `Order`, `hello.txt`) showing inputs and outputs.
* **Fatal failure modes:**
  * Wall of text with zero visuals or code above the fold.
  * **"Meta" code examples** (a parser/linter demonstrating itself on its own internal compiler AST — cognitively exhausting for newcomers).
  * AI-generated decorative artwork/mascots consuming the entire first viewport instead of showing the actual tool.

#### Stage 3 — 10–30 Seconds: Trust Calibration ("Do I trust it?")
* **Reader's mental question:** *"Is this real engineering or weekend AI slop? Will it waste my afternoon?"*
* **High-trust signals:**
  1. **Honest Trade-offs / Non-Goals / "When NOT to use this"** (see §2.2).
  2. **Honest Comparison Table** against well-known incumbents (see §2.3).
  3. **Verifiable numbers** (binary size, dependency count, reproducible benchmark with hardware + script link) instead of unbacked adjectives.
  4. **Sane install & dependency footprint** (claiming "lightweight" while requiring Docker + Redis + 6 API keys instantly breaks trust).
  5. **Clean repo hygiene:** Real `LICENSE` file, passing CI badge (only if CI actually exists), sane file tree.
* **Instant trust killers:** Unsourced `"10x faster"` claims, walls of 10+ shields.io badges, placeholder URLs, emoji-stuffed headings, and defensive marketing language.

#### Stage 4 — 30 Seconds+: Zero-Friction Activation ("How do I try it right now?")
* **Reader's mental question:** *"What is the shortest path to seeing it work on my machine?"*
* **Win condition:** A **copy-pasteable Quickstart** that succeeds in `<30 seconds` on a clean environment:
  * State exact prerequisites upfront (e.g., `Node.js >= 20`, `Python >= 3.11`, `macOS / Linux`).
  * Show the 1–3 exact commands + expected terminal output.
  * Push deep configuration matrices, full CLI flag tables, and architecture internals into linked `docs/` files or `<details>` disclosures so the main README stays scannable (`~150–350 lines` sweet spot for most single projects).

### 2.2 Why "Non-Goals" / "When NOT to Use This" Multiplies Credibility

On Hacker News and engineering subreddits, explicitly stating what a tool **refuses to do** is the single highest-leverage credibility signal available to an unknown author:

1. **Preempts the HN "Gotcha" Reflex:** Cynical readers actively hunt for hidden limits. When the author admits upfront (*"Single-node SQLite only; do not use for multi-region HA"*), commenters shift from hostile debunking to constructive architectural discussion.
2. **Proves Domain Mastery:** Every experienced engineer knows that real software is defined by trade-offs. Naming boundaries demonstrates that the author chose constraints intentionally rather than stumbling into missing features.
3. **Filters Wrong-Fit Issues:** Users who need an excluded feature self-select out immediately instead of opening angry GitHub Issues.

**Authoring Rules for Non-Goals:**
* Write **3–5 crisp, concrete boundaries**, ideally naming the better alternative for each excluded case (*"Need distributed consensus? Use etcd."*).
* **Never write humblebrags** (❌ *"Non-goal: being bloated and slow like legacy tools"*). Every non-goal must be a legitimate capability users might reasonably want that you deliberately trade away.

### 2.3 Honest Comparison Tables (Anti-SaaS-Matrix Rule)

Developers immediately distrust the classic SaaS landing-page comparison table where the author's column is all `✅` and every competitor is `❌`.

**Rules for Credible Comparison Tables:**
1. **Concede real wins to incumbents:** At least **1–2 rows** must explicitly show where established alternatives are stronger (ecosystem maturity, plugin count, enterprise auth, Windows support, lower learning curve).
2. **Compare concrete properties, not vibes:** Replace subjective rows (*"Developer Experience: ✅ vs ❌"*) with verifiable facts (*"Runtime dependency"*, *"Config format"*, *"Cold start time"*, *"Max tested dataset"*, *"License"*).
3. **Name the real incumbents:** Compare against what developers *actually* use (`ripgrep`, `SQLite`, `ruff`, `jq`), not strawmen.
4. **Skip the table if there is no meaningful rival:** Don't force a comparison table on a bespoke utility or niche academic prototype — a 2-sentence *"Prior Art / Inspiration"* note is cleaner and more honest.

---

## 3. Global Anti-Slop Lexicon & Detection Spec (EN + ZH)

> **Implementation Note:** The draft linter filename `scripts/lint_slop.py` in this design spec was unified into [`scripts/audit_readme.py`](../scripts/audit_readme.py) in implementation (54 rules, scored via `max(0, 100 - 25*T3_errors - 15*other_errors - 5*warnings)`, passing on `0` errors and `Score >= 85`).

This specification serves two roles simultaneously:
1. **Copywriting Guardrails** loaded by the agent during drafting (`SKILL.md` / `references/anti-slop.md`).
2. **Deterministic Python Linter Spec** (`scripts/lint_slop.py`) executed automatically after drafting to enforce hard gates before showing output to the user.

### 3.1 Pre-Processing & False-Positive Suppression Rules

To keep false positives near zero (`< 1%`), the Python linter **must** parse Markdown structurally before running regexes:

1. **Strip / Mask Ignored Zones (for lexical Tier 1 & Tier 2 prose scans):**
   * Fenced code blocks (`` ```...``` `` and `~~~...~~~`)
   * Inline code spans (`` `...` ``)
   * Blockquotes (`> ...`) when explicitly attributing external quotes
   * URLs (`https?://\S+`) and HTML tag attributes (`src="..."`, `href="..."`, `alt="..."`)
   * Inline suppression pragmas: `<!-- repo-craft:ignore <rule_id> -->` (applies to the next non-blank line; requires a brief reason comment for auditability)
2. **Preserve Raw AST / Lines** for Tier 2 & Tier 3 structural checks (headings, bullet lists, badge images, relative links, tables, fenced shell blocks for CLI command verification).
3. **Metric-Proximity Exemption (for Tier 2 vague adjectives):** Words like `fast`, `lightweight`, `tiny`, `minimal`, `low-memory` are **exempt** if the *same sentence* contains a concrete metric (`\b\d+(\.\d+)?\s*(ms|µs|us|ns|s|sec|MB|KB|GB|B|MB/s|GB/s|req/s|ops/s|LOC|lines|deps|dependencies)\b` or ZH `\d+(\.\d+)?\s*(毫秒|秒|MB|KB|GB|行|个依赖|零外部依赖)`).
4. **Citation Exemption (for Tier 3 benchmark claims):** Multipliers (`10x faster`, `50% smaller`, `快 5 倍`) pass **only** if within `±15 lines` there is either a Markdown table (`|...|`), a link to a benchmark file/methodology (`bench`, `benchmark`, `perf`, `.py`, `.sh`, `.rs`), or an inline hardware/dataset parenthetical.

---

### 3.2 Tier 1 — Hard Slop Clichés (Lexical Blacklist)

**Severity:** `ERROR` (`-15 pts` per unique match; target `0` matches). These phrases add zero technical information and carry near-100% AI-slop / marketing-fluff signal.

#### English (`EN-T1`) — Python `re` Patterns (`re.IGNORECASE`)

| Rule ID | Category | Regex Pattern (Python `re`) | Why It Fails |
| :--- | :--- | :--- | :--- |
| `EN-T1-SPEED` | Hype speed | `\b(blazing(ly)?|lightning)[- ]fast\b` | Peak LLM cliché; mocked across HN/Reddit. State actual latency or throughput. |
| `EN-T1-POWER` | Hype power verbs | `\b(unleash(es|ed|ing)?\|supercharge[ds]?\|turbocharge[ds]?\|revolutioniz(e[ds]?\|ing)\|empower(s\|ed\|ing)?)\b` | Marketing verbs that obscure what the code actually does. |
| `EN-T1-HARNESS` | Power idioms | `\b(harness(\s+the)?\s+power(\s+of)?\|unlock\s+the\s+(full\s+)?potential(\s+of)?\|game[- ]chang(er\|ing)\|paradigm\s+shift)\b` | Pure press-release fluff. |
| `EN-T1-SEAMLESS` | Frictionless magic | `\b(seamless(ly)?\|effortless(ly)?\|automagic(ally)?\|frictionless(ly)?)\b` | Engineers distrust "magic"; explain the integration mechanism instead. |
| `EN-T1-ELEVATE` | Generic uplift | `\b(elevate\s+your\|take\s+your\s+\w+\s+to\s+the\s+next\s+level\|redefin(e[ds]?\|ing)\s+the\s+way\|say\s+goodbye\s+to\|look\s+no\s+further)\b` | Ad-copy framing that triggers immediate skepticism. |
| `EN-T1-CUTTING` | Empty prestige | `\b(cutting[- ]edge\|groundbreaking\|next[- ]gen(eration)?\|world[- ]class\|best[- ]in[- ]class\|enterprise[- ]grade)\b` | Unverifiable prestige adjectives. |
| `EN-T1-SOLUTION` | Corporate nouns | `\b(comprehensive\s+solution\|all[- ]in[- ]one\s+solution\|robust\s+and\s+scalable\|scalable\s+and\s+robust\|crafted\s+with\s+(precision\|care\|love))\b` | Filler phrasing that says nothing about architecture. |
| `EN-T1-DIVE` | LLM openers | `\b(dive\s+(right\s+)?in(to)?\|delve(\s+into)?\|in\s+today'?s\s+(fast[- ]paced\|modern\|ever[- ]evolving)\|it'?s\s+worth\s+noting\s+that\|serves?\s+as\s+a\s+testament\s+to)\b` | Classic `WP:AISIGNS` throat-clearing and LLM transitions. |
| `EN-T1-WHETHER` | Inclusive filler | `\bwhether\s+you'?re\s+a\s+[^.,;\n]{3,45}\s+or\s+a\s+` | Generic ChatGPT audience padding. |

*(Note: In actual Python raw strings, write alternation pipes `|` without backslashes; escaped pipes `\|` above are solely for Markdown table rendering.)*

#### Chinese (`ZH-T1`) — Python `re` Patterns

| Rule ID | Category | Regex Pattern (Python `re`) | Why It Fails |
| :--- | :--- | :--- | :--- |
| `ZH-T1-ALLINONE` | 万能套壳黑话 | `(一站式\|全链路\|全方位\|全栈赋能\|生态闭环)` | 掘金/V2EX 头号吐槽对象；往往暗示缝合怪或空壳。直接写具体包含哪几个模块。 |
| `ZH-T1-EMPOWER` | 赋能话术 | `(全面赋能\|深度赋能\|AI\s*赋能\|赋能.{0,6}(开发\|工作流\|业务\|团队\|生态\|效率)\|助力开发者)` | 大厂 PPT 味极重；改成具体动词（生成、校验、压缩、调度）。 |
| `ZH-T1-SEAMLESS` | 无缝/极致吹嘘 | `(无缝衔接\|无缝集成\|无缝对接\|开箱即用的极致体验\|极致体验\|丝滑体验)` | 空洞承诺；改为写清前置条件、依赖数和实际步骤。 |
| `ZH-T1-ELEGANT` | AI 抒情形容 | `(强大而优雅\|优雅而强大\|简洁而不简单\|小而美\|不可或缺的利器\|得力助手)` | 典型大模型翻译腔/润色腔；毫无技术信息量。 |
| `ZH-T1-GRAND` | 宏大叙事 | `(应运而生\|保驾护航\|颠覆性\|颠覆传统\|降本增效\|重新定义\|划时代\|开启.{0,6}新时代\|释放.{0,6}潜能)` | 公众号/融资 BP 话术，开源社区极度反感。 |
| `ZH-T1-OPENER` | 废话开头 | `(在.{0,14}(飞速\|迅猛\|快速\|蓬勃)发展的今天\|随着.{0,12}的不断发展\|痛点直击\|告别繁琐)` | 典型 ChatGPT 开头模板；直接切入具体问题。 |

---

### 3.3 Tier 2 — Structural AI Tells (Pattern & Heuristic Detectors)

**Severity:** `WARNING` (`-5 pts` per triggered heuristic; `>= 3` triggers escalates to revision required).

| Rule ID | Structural Tell | Deterministic Detection Heuristic (Python) | Fix Rule |
| :--- | :--- | :--- | :--- |
| `ST-T2-EMOJI-BULLETS` | Uniform `🚀 **Bold**: ...` bullet list | `>= 4` consecutive list items matching `^\s*[-*]\s*[\U0001F300-\U0001FAFF\u2600-\u27BF]\s*\*\*[^*]+\*\*\s*[:：]` | Strip decorative leading emojis; vary structure or convert to a compact table / plain bold-lead list (`<= 5` items). |
| `ST-T2-HEADING-EMOJIS` | Emoji-stuffed headings | `>= 4` headings (`H2`/`H3`) contain emoji codepoints `[\U0001F300-\U0001FAFF\u2600-\u27BF]`, OR `> 40%` of headings contain emojis | Use plain typographic headings (`## Installation`, `## Non-Goals`). Allow at most 0–1 subtle emblem in H1 if part of brand identity. |
| `ST-T2-FOLDER-PARAPHRASE` | "Key Features" just paraphrasing directories/hygiene | Under a `Features` / `特性` heading, `>= 2` bullets start with generic hygiene labels (`Modular Architecture`, `Clean Code`, `TypeScript Support`, `Easy Configuration`, `Error Handling`, `Cross-Platform`, `Well Documented`, `模块化架构`, `代码清晰`, `易于扩展`, `高度可配置`) without concrete user-visible behavior | Delete hygiene filler; keep only features that change what the *user* can accomplish or measure. |
| `ST-T2-FAKE-WHY` | Tautological "Why X?" section | `## Why <Name>` exists, `< 120` chars or contains zero comparison nouns (`unlike`, `instead of`, `whereas`, `相比`, `不同于`) and zero concrete pain metrics | Either articulate the concrete failure of existing tools or remove the section. |
| `ST-T2-TEMPLATE-ROT` | Boilerplate placeholder leftovers | Matches `(Built\|Made)\s+with\s+(❤️\|❤\|:heart:)`, `Happy\s+coding!`, `-\s*\[\s*\]\s*(Add\s+more\s+features\|Improve\s+documentation\|Write\s+more\s+tests)`, or `Fork the Project[\s\S]{0,120}Create your Feature Branch` | Delete generic template residue. Only include a Roadmap if it lists concrete, scoped upcoming engineering items. |
| `ST-T2-VAGUE-ADJECTIVES` | Unquantified performance/size claims | Matches `\b(fast\|lightweight\|minimal\|tiny\|high[- ]performance\|zero[- ]overhead\|out\s+of\s+the\s+box)\b` or ZH `(轻量级\|高性能\|极速\|开箱即用)` in H1/intro/features **without** a concrete number/unit or zero-dep proof in the same sentence | Replace adjective with a measured fact (`4.2 MB static binary`, `0 runtime deps`, `parses 100k lines in 18 ms`). |
| `ST-T2-ANTITHESIS` | Formulaic AI contrast rhythm | `>= 2` occurrences of `(not\s+just\|isn'?t\s+just\|more\s+than\s+just)\s+[^.\n]{2,45}[,—–-]\s*(it'?s\|but)` or ZH `(不只是\|不仅是).{2,25}(更是\|而是)` | Rewrite directly as a single declarative statement of what the tool is. |
| `ST-T2-EMDASH-SPAM` | Excessive em-dash cadence | Count of `—` (`\u2014`) exceeds `max(3, word_count / 120)` in English prose | Replace stacked em-dashes with periods, colons, or parentheses. |
| `ST-T2-README-BLOAT` | Unstructured wall of text | Single-project root `README.md` exceeds `500` lines without linking out to `docs/` or using `<details>` for long reference tables | Move deep API/config references to `docs/` and keep root README focused on the 10-second funnel. |

---

### 3.4 Tier 3 — Trust Destroyers (Hard Blockers — MUST Fail Lint)

**Severity:** `BLOCKER` (Exit code `1`; `repo-craft` MUST NOT present a README as "done" while any Tier 3 rule triggers).

| Rule ID | Trust Destroyer | Deterministic Detection Check | Required Remediation |
| :--- | :--- | :--- | :--- |
| `TD-T3-UNBACKED-BENCH` | Unsourced multiplier claim | Matches `\b\d+(\.\d+)?x\s+(faster\|slower\|smaller\|lighter\|less\s+memory)` or `\b\d+%\s+(faster\|smaller\|less\s+memory\|reduction)` or ZH `(快\|小\|低)\s*\d+(\.\d+)?\s*倍` / `(提升\|降低)\s*\d+%` with **no** table/benchmark link/hardware note within `±15` lines | Add reproducible benchmark command + hardware/dataset footnote, or delete the multiplier claim. |
| `TD-T3-PLACEHOLDER` | Placeholder URLs / tokens | Matches `(yourusername\|your-username\|your_username\|yourrepo\|your-repo\|example\.com/your\|path/to/(image\|screenshot\|demo)\|\[insert\s+[^\]]+\]\|\b(TODO\|TBD\|FIXME)\b)` (outside fenced code blocks teaching placeholders) | Replace with actual repo owner/slug or real asset path. |
| `TD-T3-BROKEN-LOCAL-PATH` | Dead relative links or images | Extract all Markdown/HTML local paths (`./...`, `assets/...`, `docs/...`, `README.*.md`); verify `os.path.exists(repo_root / path)` | Fix path or generate the missing asset before shipping. |
| `TD-T3-UNVERIFIED-CMD` | Fabricated CLI flags or install commands | Cross-check CLI flags (`--[a-z0-9-]+`) and package install commands (`npm i`, `pip install`, `cargo install`, `npx`, `uvx`) in README shell blocks against repo manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`) and actual CLI parser / `--help` output | Only document verified flags and confirmed registry package names; use source/git install if unpublished. |
| `TD-T3-BADGE-WALL` | Badge wall overload | `> 6` image badges (`shields.io`, `badgen.net`, `badge.svg`, `actions/workflows/.../badge.svg`) in the header (first 40 lines), OR vanity badges (`PRs Welcome`, `Made with`, `Maintained`, `Open Source Love`) | Trim to `0–5` dynamic, high-signal badges (CI, Registry Version, License, Downloads/Coverage if real). |
| `TD-T3-LICENSE-MISMATCH` | Missing or conflicting `LICENSE` | README references a license (e.g., MIT) when no `LICENSE*` file exists in repo root, OR README license string disagrees with `LICENSE` / manifest | Align README with actual `LICENSE`, or prompt author to add `LICENSE`. |
| `TD-T3-RIGGED-TABLE` | Dishonest SaaS comparison matrix | A comparison table with `>= 3` columns and `>= 4` feature rows where the project's column has `100%` checkmarks (`✅`/`Yes`/`✓`) and every competitor column has `< 35%` checkmarks | Add 1–2 genuine axes where competitors excel, or replace checkmarks with factual descriptors. |
| `TD-T3-DARKMODE-HAZARD` | Unverified theme-sensitive visuals | Local `.svg` or `.png` logo/diagram referenced in header without `<picture>` dark/light `<source>` tags (warning on photos/screenshots; blocker on transparent line-art SVGs/diagrams without explicit background) | Wrap diagrams/logos in `<picture>` with `prefers-color-scheme: dark` and `light` sources, or ensure self-contained opaque framing. |

### 3.5 Linter Scoring & Exit Contract (`scripts/lint_slop.py`)

```text
Score = max(0, 100 - (15 * tier1_count) - (5 * tier2_count) - (40 * tier3_count))

PASS criteria:
  - tier3_count == 0 (Hard Gate — zero trust destroyers allowed)
  - tier1_count == 0 (Hard Gate — zero Tier 1 clichés allowed)
  - Score >= 85 (at most 3 minor Tier 2 warnings)

CLI Interface:
  python scripts/lint_slop.py README.md --repo-root . --lang auto --format json|text
  Exit 0: PASS | Exit 1: FAIL (Tier 1 or Tier 3 violation, or Score < 85)
```

---

### 3.6 Concrete Before → After Rewrite Examples (10 Pairs, EN + ZH)

#### 1. Tagline (EN)
* **Before (Slop):** `🚀 A blazingly fast, next-gen, AI-powered CLI that seamlessly supercharges your Git commit workflow!`
* **After (Sharp):** `CLI that generates Conventional Commit messages from staged git diffs using a local Ollama model.`

#### 2. Tagline (ZH)
* **Before (Slop):** `🚀 一站式 AI 赋能的智能 Git 提交工具，为你带来开箱即用的极致开发体验，全面降本增效！`
* **After (Sharp):** `基于本地 Ollama 模型读取暂存区 git diff、自动生成 Conventional Commits 提交信息的命令行工具。`

#### 3. Hero Description (EN)
* **Before (Slop):**
  > In today's fast-paced software engineering landscape, managing environment variables across microservices is a major challenge. EnvVault is a comprehensive, robust, and scalable solution crafted with precision to elevate your DevOps pipeline and let you say goodbye to config drift forever.
* **After (Sharp):**
  > `envvault` encrypts `.env` files with age keys so teams can commit secrets directly into Git and decrypt them in CI with a single private key. No external vault server, SaaS account, or daemon required.

#### 4. Hero Description (ZH)
* **Before (Slop):**
  > 随着大语言模型的迅猛发展，本地知识库管理面临前所未有的挑战。VideoKB 应运而生，致力于为开发者打造强大而优雅的一站式多模态知识管理平台，无缝衔接视频与文档检索，为你的科研与工作保驾护航。
* **After (Sharp):**
  > `VideoKB` 将本地教学与会议视频按画面场景与字幕证据切块建立索引，支持按关键词直接定位到具体时间点回放。全程本地运行（SQLite + Whisper），不上传原始视频到云端。

#### 5. Feature List (EN)
* **Before (Slop):**
  > - 🚀 **Blazingly Fast**: Built with Rust for lightning-fast performance.
  > - 🧩 **Modular Architecture**: Clean, well-structured codebase that is easy to extend.
  > - ✨ **Seamless Experience**: Intuitive CLI that works effortlessly out of the box.
  > - 🛡️ **Enterprise-Grade Security**: Keeps your data safe and secure at all times.
* **After (Sharp):**
  > - **Single 3.8 MB static binary** (Rust, zero runtime dependencies); scans a 50,000-file monorepo in ~140 ms on M2 MacBook Pro (`bench/run.sh`).
  > - **Strict read-only mode by default** — prints unified diffs to stdout; requires `--write` to touch disk.
  > - **Respects `.gitignore` and nested `.rgignore`** without extra config.
  > - **Offline execution** — makes zero network calls; verified by integration tests under `--unshare-net`.

#### 6. Feature List (ZH)
* **Before (Slop):**
  > - ⚡ **极速响应**：采用 Go 语言打造，极致性能体验。
  > - 🛠️ **高度可配置**：支持灵活配置，全方位满足不同业务痛点。
  > - 🌈 **开箱即用**：零学习成本，无缝融入现有工作流。
* **After (Sharp):**
  > - **单文件分发**：编译产物为 6.1 MB 静态二进制，无需安装 Python/Node 运行时。
  > - **增量断点续传**：导出状态写入本地 SQLite，中断后重跑自动跳过已完成分片。
  > - **显式配置校验**：启动前先校验 `config.toml` 字段与权限，缺项直接报精确行号而非运行中途崩溃。

#### 7. Honest Comparison Table (EN)
* **Before (Rigged SaaS Matrix):**
  | Feature | OurTool | ripgrep | grep |
  | :--- | :---: | :---: | :---: |
  | Blazingly Fast | ✅ | ❌ | ❌ |
  | Smart Search | ✅ | ❌ | ❌ |
  | Modern UX | ✅ | ❌ | ❌ |
* **After (Credible Engineering Trade-offs):**
  | Dimension | `astgrep-mini` | `ripgrep` | `tree-sitter CLI` |
  | :--- | :--- | :--- | :--- |
  | Match granularity | Syntax-tree nodes | Regex over raw bytes | Syntax-tree queries |
  | Speed on 100k LOC | ~420 ms (parses AST) | **~35 ms** (fastest) | ~500 ms |
  | Supported languages | 4 (TS, Py, Go, Rust) | **Any text file** | **100+ grammars** |
  | Config overhead | Zero (inline pattern) | Zero | Requires `.scm` query syntax |
  | Best when | Refactoring code structurally without learning Scheme queries | Searching text/logs across any repo at max speed | Writing custom multi-language static analysis |

#### 8. Installation & Quickstart (EN)
* **Before (Broken "Out of the Box"):**
  > ### 📦 Installation
  > Works effortlessly out of the box!
  > ```bash
  > npm install -g my-cool-tool
  > my-cool-tool --magic
  > ```
* **After (Verified, Explicit Prerequisites & Output):**
  > ## Quick Start
  >
  > Requires **Node.js >= 20** and **git** on `PATH`. *(Not yet published to npm; install from source below.)*
  >
  > ```bash
  > git clone https://github.com/owner/diffcheck.git
  > cd diffcheck && npm ci && npm run build
  > node dist/cli.js --staged --strict
  > ```
  >
  > Example output on a repo with one unreferenced export:
  > ```text
  > src/utils/format.ts:42  unused-export  formatLegacyDate
  > 1 issue found in 0.18s (exit 1)
  > ```

#### 9. Non-Goals / When NOT to Use (EN)
* **Before (Missing / Defensive):**
  > *(No section — or: "We aim to support every database and workflow in the future!")*
* **After (High-Credibility Boundaries):**
  > ## Non-Goals (When NOT to Use This)
  >
  > - **Multi-node distributed queueing:** `liteq` is backed by a single SQLite file in WAL mode. If you need multi-region replication or >5,000 jobs/sec, use Redis/BullMQ or Temporal.
  > - **Web admin dashboard:** `liteq` exposes CLI inspection commands and Prometheus metrics only; there is no bundled UI.
  > - **Windows support:** Relies on POSIX advisory file locks; tested on Linux and macOS only.

#### 10. Non-Goals & Trade-offs (ZH)
* **Before (空洞画饼):**
  > 我们致力于打造全能的本地文档同步神器，后续版本将逐步覆盖所有云盘与笔记软件。
* **After (坦诚边界):**
  > ## 不适用场景（Non-Goals）
  >
  > - **多人实时协同编辑**：本工具基于单机 Markdown 文件做单向同步，不处理 CRDT 冲突合并；需要多人协作请直接使用 Notion 或飞书文档。
  > - **百 GB 级媒体库同步**：附件以完整文件哈希校验，不做分块差分；超大视频归档建议使用 `rclone` 或 `restic`。
  > - **自动绕过登录验证码**：仅支持读取用户手动导出的 Cookie 或官方 OAuth Token，不内置任何验证码破解逻辑。

---

## 4. Repo Discovery & Metadata Craft (Global Reach)

Half of open-source discovery happens **before** anyone opens `README.md` — inside GitHub Search, Google results, X/Discord link unfurls, and GitHub Topic feeds. `repo-craft` treats repository metadata as a first-class deliverable alongside the README.

### 4.1 GitHub `About` Description Formula

* **Platform Limit:** GitHub accepts up to **350 characters** in the repository `About` field, but search cards, mobile views, and Google meta descriptions truncate around **120–160 characters**.
* **Target Length:** **50–100 characters** (hard ceiling `120` chars).
* **Formula:**
  ```text
  [Front-Loaded Concrete Noun/Category] + [Core Action] + [Key Constraint / Runtime / Differentiator]
  ```
* **Rules:**
  1. Never begin with the repository's own name, `"A tool that..."`, `"This repo..."`, or emojis.
  2. Front-load the exact keyword a developer would search (`SQLite job queue`, `Rust CLI`, `Agent Skill`, `VS Code extension`).
  3. Zero Tier 1 slop words.

| Archetype | Weak `About` (Avoid) | Strong `About` (50–100 chars) |
| :--- | :--- | :--- |
| **CLI Tool** | `🚀 A blazingly fast next-gen log tool for modern devs` | `Terminal JSON log viewer with SQL filtering and zero runtime dependencies` (73 chars) |
| **Library** | `AwesomeRepo - making caching effortless in Python` | `Async SQLite-backed HTTP cache for Python httpx with TTL and ETag support` (73 chars) |
| **Web App** | `An all-in-one AI solution for knowledge management` | `Self-hosted video knowledge base with scene-level OCR and timestamp search` (74 chars) |
| **Agent Skill** | `Supercharge your GitHub READMEs with AI magic ✨` | `Agent skill for code-verified GitHub READMEs, dark/light visuals, and anti-slop linting` (87 chars) |

### 4.2 GitHub `Topics` Strategy

* **Platform Limits:** Up to **20 topics** per repo; each `<= 50` chars; lowercase ASCII `[a-z0-9-]` only.
* **Optimal Count:** **5–10 high-precision topics** (filling all 20 with tangentially related tags looks spammy and dilutes discovery).
* **4-Slot Taxonomy:**
  1. **Category / Archetype (1–2):** `cli`, `tui`, `library`, `self-hosted`, `agent-skills`, `github-action`
  2. **Language / Runtime (1–2):** `rust`, `typescript`, `python`, `go`
  3. **Problem / Domain Keywords (2–3):** `readme-generator`, `markdown-linter`, `sqlite`, `log-viewer`, `static-analysis`
  4. **Ecosystem / Integration (1–3):** `github`, `claude-code`, `cursor`, `docker`, `neovim`
* **Hygiene Rules:** Prefer GitHub's canonical curated topic slugs (e.g., `cli` rather than `command-line-interface-tool`; `agent-skills` rather than `my-agent-skill-2026`). Never duplicate the repo name as a topic.

### 4.3 Global Bilingual Strategy (`README.md` vs. `README.zh-CN.md`)

#### Decision Matrix

| Project Profile | Recommended Setup | Rationale |
| :--- | :--- | :--- |
| **Global dev tool / library / Agent Skill**, no China-specific integrations, small docs surface | **English-only (`README.md`)** | Zero drift cost; global developers default to English. |
| **Global tool with strong Chinese audience** (author promotes on HN + V2EX/Juejin/HelloGitHub, or supports Chinese LLMs/workflows) | **Bilingual: `README.md` (EN) + `README.zh-CN.md` (ZH)** | Maximizes both global GitHub/HN reach and domestic adoption without alienating either audience. |
| **China-only ecosystem tool** (e.g., WeChat, Xuexitong, domestic academic/gov portals) | **Chinese-primary (`README.md` in ZH)** + optional concise `README.en.md` | Serve the actual user base first instead of forcing awkward English onto a local tool. |

#### Naming, Header Switcher & Anti-Drift Rules

1. **Filename Standard:** Prefer BCP 47 **`README.zh-CN.md`** for new repos (distinguishes Simplified vs. Traditional `README.zh-TW.md`). **Respect existing conventions:** if a repository already ships `README_ZH.md` with inbound links, keep `README_ZH.md` rather than breaking bookmarks.
2. **Root Placement:** Always place both files in the repository root so relative asset paths (`./assets/demo-dark.png`, `./docs/...`) resolve identically with zero path rewriting or duplicated images.
3. **Clean Header Switcher (No National Flags):**
   * Place directly under the H1 / logo block (or top-right).
   * Use native script names (`English` / `简体中文`). **Never use national flags** (🇺🇸/🇨🇳 — languages are not countries).
   * Render the *current* file's language as bold plain text (not a circular self-link) and link the other file.

   ```markdown
   <!-- In README.md -->
   <p align="center">
     <strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a>
   </p>

   <!-- In README.zh-CN.md -->
   <p align="center">
     <a href="./README.md">English</a> · <strong>简体中文</strong>
   </p>
   ```

4. **Anti-Drift & Idiomatic Transcreation:**
   * Designate `README.md` as structural source-of-truth (same section count, same verified commands/flags/numbers, same image references).
   * Embed a subtle sync marker at the bottom of the secondary file: `<!-- repo-craft:sync-source README.md -->`.
   * **Transcreate, never machine-translate:** Run the Chinese linter (`ZH-T1` + `ST-T2`) independently on `README.zh-CN.md` so English conciseness does not get inflated into Chinese PPT fluff during translation.

### 4.4 Pre-Launch & "Show HN" 2-Minute Hygiene Checklist

Local file edits cannot configure GitHub web settings. At the end of every run, `repo-craft` prints this actionable **2-minute manual checklist** (plus an optional copy-pasteable `gh repo edit` command — never executed silently without permission):

```markdown
## 2-Minute GitHub Pre-Launch Checklist

1. **Apply Repo Metadata (30s)** — Run via GitHub CLI or paste in GitHub → About (⚙️):
   ```bash
   gh repo edit --description "<50-100 char About>" \
     --add-topic <t1>,<t2>,<t3>,<t4>,<t5>
   ```
   - Uncheck unused right-sidebar tabs (*Wikis*, *Projects*, *Packages*) if empty.
2. **Upload Social Preview (20s)** — `Settings → General → Social preview → Edit → Upload`
   - File: `assets/social-preview.png` (`1280×640`, `< 1 MB`).
3. **Dual-Theme Live Render Check (30s)** — Push and inspect `README.md` on `github.com` in **both Light and Dark themes**:
   - Confirm `<picture>` banners/diagrams swap cleanly with readable contrast.
   - Confirm GIF/WebM loads fast (`< 10 MB`) and zero relative links 404.
4. **Publish Initial Release (20s)** — Tag `v0.1.0` (or `v1.0.0`) with crisp changelog notes so the sidebar shows a real release instead of "No releases published."
5. **Show HN / Community Launch Prep (Optional, 20s)**
   - **Title:** `Show HN: <Name> – <plain 50–70 char description>` (no hype words, no `!`).
   - **URL:** Link directly to the GitHub repo or live tryable demo — never a waitlist/signup wall.
   - **Maker First Comment (draft ready):** (a) Why I built it, (b) How it works under the hood, (c) Known limitations & what it doesn't do yet.
   - **Launch rules:** Block 2–3 hours to answer technical critiques candidly; never solicit upvotes.
```

---

## 5. Interactive Agent UX Design (Low-Friction Author Interview)

### 5.1 Core Principle: Codebase-First Inference, Never Interrogation

Traditional README generators fail UX because they interrogate the author with 10–15 sequential questions (*"What is your project name? What license? What's the install command? Describe your features..."*) whose answers are **already sitting on disk**. Developers abandon or mash Enter through long questionnaires.

`repo-craft` flips the model: **Read everything first → Form a tight hypothesis → Ask for a 10-second confirmation ONLY on intent/taste that code cannot prove.**

### 5.2 The 4-Phase Interaction Protocol

```text
Phase 0: Silent Reconnaissance (Autonomous — 0 questions asked)
   │  Reads manifests, entrypoints, CLI parser, tests, CI, LICENSE, git log, existing README/assets.
   │  Infers archetype, audience, verified commands, trust gaps, and draft positioning.
   ▼
Phase 1: 10-Second Hypothesis Card (Single Confirmation Gate)
   │  Presents 3 inferred bullets + max 2 non-inferable delta questions with sensible defaults.
   │  Author replies "go" (or corrects 1 line) → Done interviewing!
   ▼
Phase 2: Autonomous Build, Visuals & Self-Audit (Autonomous)
   │  Generates README(s) + visual assets/recipes → runs lint_slop.py + path/command verifier
   │  → auto-fixes all Tier 1/3 violations and dark/light visual defects silently.
   ▼
Phase 3: Crisp Delivery & 2-Minute Handoff
      Summary of edited files + Audit Scorecard + Copy-paste Metadata & Launch Checklist.
```

### 5.3 What Phase 0 Infers Automatically (Never Ask the User)

| Signal | Where the Agent Reads It |
| :--- | :--- |
| Project name, version, author, repo URL | `git remote -v`, `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod` |
| Archetype (CLI / Lib / Web App / Self-Hosted / Skill) | Entrypoints (`bin`, `console_scripts`, `src/main.*`, `Dockerfile`, `SKILL.md`, `index.html`) |
| Exact prerequisites & runtime versions | `engines`, `requires-python`, `rust-version`, `go` directive, `.nvmrc`, CI matrix |
| Exact CLI subcommands & flags | CLI parser source (`clap`, `cobra`, `argparse`, `click`, `commander`) or `--help` output |
| License & CI status | Root `LICENSE*`, `.github/workflows/*.yml` |
| Existing assets & bilingual state | `assets/`, `docs/`, existing `README*.md`, `.tape` files |
| Current trust gaps & slop issues | Runs `lint_slop.py` on existing `README.md` (if present) during Phase 0 |

### 5.4 Exact Phase 1 UX Template (The 10-Second Hypothesis Card)

The agent prints **one compact message** — never a multi-turn survey:

```markdown
I inspected `<repo-name>` (`<archetype>`, `<language/runtime>`). Here is my working brief:

- **What it is & delta:** <1-sentence concrete positioning inferred from code>
- **Verified proof & quickstart:** <detected install method + demo type, e.g. VHS CLI demo + 3-line quickstart; 2 flags verified from src/cli.py>
- **Gaps I'll fix:** <e.g. replace 6 AI-slop phrases, remove 4 vanity badges, add dark/light `<picture>` banner + `1280×640` Social Preview, add Non-Goals>

Quick check before I write (reply **"go"** to accept defaults):
1. **Why this over `<inferred incumbent A / B>`?** *(Default: keep inferred delta above + add an honest trade-off table.)*
2. **Scope & Language:** *(Default: `README.md` (EN) only / or `README.md` + `README.zh-CN.md` if ZH signals detected; install from source since package isn't on npm/PyPI yet — confirm if already published.)*
```

**Strict UX Rules for Phase 1:**
* **Hard cap: 2 questions maximum** (and only ask Question #2 if language choice or registry publication status is genuinely ambiguous).
* **Every question carries an explicit default** so `"go"` / `"ok"` / `"确认"` is always a valid complete answer.
* **No jargon or meta-chatter:** Never explain your internal pipeline steps to the user during the prompt; just show the inferred brief.

### 5.5 Mode & Edge-Case Matrix

| Scenario | Agent Behavior |
| :--- | :--- |
| **Greenfield / Empty README** | Full 4-phase flow; scaffolds archetype-appropriate README + visual assets + metadata kit. |
| **Existing Good README (Upgrade / Audit Mode)** | Runs `lint_slop.py` + truth audit first; preserves author's authentic voice, existing custom screenshots, sponsor blocks, and inbound anchor links; proposes surgical upgrades rather than destructive rewrites. |
| **Unpublished Package** | **Never** fabricates `npm install <pkg>` or `pip install <pkg>` without verification (registry check or user confirmation). Defaults to verified git/source install and flags registry publishing in the launch checklist. |
| **Headless / No-GUI Capture Environment** | Generates SVG/PNG dark+light architecture diagrams and `1280×640` Social Preview locally; for interactive GUI apps that can't be auto-captured, emits a clean placeholder checklist item + exact crop dimensions (`1280×720` or `1440×900`, Light + Dark) rather than inserting fake/AI-generated UI mockups. |
| **Internal / Private Repo** | If `git remote` or user indicates private/internal usage, omits Show HN launch kit, public star badges, and social preview, focusing purely on teammate onboarding speed and runbook clarity. |
| **Zero-Confirmation Fast Path** | If the user explicitly invokes *"polish my README, EN+ZH, don't ask questions"*, skip Phase 1 completely, run Phase 0 → Phase 2 → Phase 3, and surface any low-confidence assumptions clearly in the final handoff note. |

### 5.6 Phase 3 Delivery Output Contract

The final response to the author must stay concise and verifiable:

1. **Files Written / Updated:** Exact list of modified Markdown and generated visual assets.
2. **Verification Scorecard:**
   * `Anti-Slop Lint`: `PASS (Score: 96/100 | T1: 0, T2: 1, T3: 0)`
   * `Code-Truth Audit`: `All 4 commands, 6 flags, and 3 relative asset paths verified`
   * `Dual-Theme Visuals`: `Light + Dark <picture> assets verified`
3. **Copy-Paste GitHub Metadata & 2-Minute Launch Checklist** (§4.4) — ready to apply immediately.
