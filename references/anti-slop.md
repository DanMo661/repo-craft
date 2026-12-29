# Anti-Slop Copywriting & Reader Conversion Guardrails (EN + ZH)

Operational guardrails mirroring `scripts/audit_readme.py` (54 automated rules). Every generated or audited README must pass with **`0` errors** (`T1 = 0`, `T3 = 0`, and `0` GFM/VIS/SVG/LNK/LAY errors) and **`Score >= 85/100`** (`max(0, 100 - 25*T3_errors - 15*other_errors - 5*warnings)`; `--strict` requires `0` warnings).

## 1. The 10-Second Open-Source Conversion Funnel

| Stage | Window | Reader's Mental Question | Win Condition | Fatal Bounce Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **0. Pre-Click** | `0s` | Worth clicking from HN / X / Search? | Plain `About` (`50–100c`) + `1280×640` Social Preview | Cryptic name + empty About or default GitHub avatar card |
| **1. Orientation** | `0–3s` | What category is this, and what's the delta? | "`<Name>` is a `<category>` that `<action>` without `<pain>`." | Adjective soup ("next-gen modular toolkit") or jumping straight to `npm i` |
| **2. Show Me** | `3–10s` | What does it look or feel like in practice? | Hero screenshot, VHS GIF, `$ cmd` output, or 5–10L domain-agnostic code | Wall of prose, meta self-referential AST snippet, or decorative AI mascot |
| **3. Trust** | `10–30s` | Real engineering or weekend AI slop? | Non-Goals, honest trade-offs, measured numbers, sane deps, `LICENSE` | Unsourced `"10x faster"`, `> 6` badges, emoji headings, hype verbs |
| **4. Activation** | `30s+` | Can I run it in `< 30s` without yak-shaving? | Exact prerequisites + 1–3 verified commands + expected stdout | Unpublished registry install or invented CLI flags |

## 2. Pre-Processing & Exemption Rules

- **Masked zones (ignored by Tier 1/2 lexical scans):** Fenced code blocks, inline code spans, URLs, HTML tag attributes, and attributed external blockquotes.
- **Metric-proximity exemption:** Tier 2 vague adjectives (`fast`, `lightweight`, `高性能`, `轻量级`) pass when the **same sentence** contains a concrete metric (`ms`, `µs`, `MB`, `KB`, `req/s`, `LOC`, `0 deps`, `零外部依赖`).
- **Benchmark citation exemption:** Tier 3 multipliers (`10x faster`, `50% smaller`, `快 5 倍`) pass only if a Markdown table, benchmark script link, or hardware/dataset note appears within `±15` lines.
- **Auditable pragma:** `<!-- repo-craft:ignore <rule_id> reason -->` suppresses the next non-blank line when genuinely quoting a third-party term.

## 3. Three-Tier Anti-Slop Ruleset

### Tier 1 — Banned Clichés (`ERROR` · `-15 pts` each · Hard Gate: `0`)

| Rule ID | Language | Banned Phrases & Clichés |
| :--- | :---: | :--- |
| `EN-T1-SPEED` | EN | `blazing(ly) fast`, `lightning-fast` |
| `EN-T1-POWER` | EN | `unleash`, `supercharge`, `turbocharge`, `revolutionize`, `empower` |
| `EN-T1-HARNESS` | EN | `harness the power`, `unlock the full potential`, `game-changer`, `paradigm shift` |
| `EN-T1-SEAMLESS` | EN | `seamless(ly)`, `effortless(ly)`, `automagic(ally)`, `frictionless(ly)` |
| `EN-T1-ELEVATE` | EN | `elevate your`, `take your X to the next level`, `redefine the way`, `say goodbye to`, `look no further` |
| `EN-T1-CUTTING` | EN | `cutting-edge`, `groundbreaking`, `next-gen(eration)`, `world-class`, `best-in-class`, `enterprise-grade` |
| `EN-T1-SOLUTION` | EN | `comprehensive solution`, `all-in-one solution`, `robust and scalable`, `crafted with precision/care/love` |
| `EN-T1-DIVE` | EN | `dive (right) into`, `delve into`, `in today's fast-paced/modern...`, `it's worth noting that`, `serves as a testament to` |
| `EN-T1-WHETHER` | EN | `whether you're a X or a Y` |
| `ZH-T1-ALLINONE` | ZH | `一站式`、`全链路`、`全方位`、`全栈赋能`、`生态闭环` |
| `ZH-T1-EMPOWER` | ZH | `全面赋能`、`深度赋能`、`AI 赋能`、`赋能…(开发/工作流/业务/效率)`、`助力开发者` |
| `ZH-T1-SEAMLESS` | ZH | `无缝衔接`、`无缝集成`、`无缝对接`、`开箱即用的极致体验`、`极致体验`、`丝滑体验` |
| `ZH-T1-ELEGANT` | ZH | `强大而优雅`、`优雅而强大`、`简洁而不简单`、`小而美`、`不可或缺的利器`、`得力助手` |
| `ZH-T1-GRAND` | ZH | `应运而生`、`保驾护航`、`颠覆性`、`颠覆传统`、`降本增效`、`重新定义`、`划时代`、`开启…新时代`、`释放…潜能` |
| `ZH-T1-OPENER` | ZH | `在…(飞速/迅猛/快速)发展的今天`、`随着…不断发展`、`痛点直击`、`告别繁琐` |

### Tier 2 — Structural AI Tells (`WARNING` · `-5 pts` each · `>= 3` requires revision)

| Rule ID | Tell | Trigger Threshold & Fix |
| :--- | :--- | :--- |
| `ST-T2-EMOJI-BULLETS` | Uniform `🚀 **Bold**:` list | `>= 4` consecutive emoji-bold items → strip decorative emojis or use a compact table. |
| `ST-T2-HEADING-EMOJIS` | Emoji-stuffed headings | `>= 4` headings or `> 40%` of H2/H3s contain emojis → use plain typographic headings. |
| `ST-T2-FOLDER-PARAPHRASE` | Hygiene-only Features | `>= 2` bullets like `Modular Architecture`, `Clean Code`, `Easy Configuration`, `易于扩展` → keep user-visible behavior only. |
| `ST-T2-FAKE-WHY` | Tautological "Why X?" | `< 120` chars or zero comparison nouns (`unlike`, `instead of`, `相比`) / pain metrics → concretize or delete. |
| `ST-T2-TEMPLATE-ROT` | Boilerplate residue | `Made with ❤️`, `Happy coding!`, `- [ ] Add more features`, generic `Fork the Project` block → delete. |
| `ST-T2-VAGUE-ADJECTIVES` | Unquantified claims | `fast`, `lightweight`, `minimal`, `tiny`, `high-performance`, `轻量级`, `高性能`, `极速`, `开箱即用` without a same-sentence metric. |
| `ST-T2-ANTITHESIS` | Formulaic contrast | `>= 2`× `not just X — it's Y` / `不只是…更是…` → write one direct declarative sentence. |
| `ST-T2-EMDASH-SPAM` | Em-dash cadence | `—` count `> max(3, word_count / 120)` → use periods, colons, or parentheses. |
| `ST-T2-README-BLOAT` | Unstructured wall | Root README `> 500` lines with zero `docs/` links and zero `<details>` folding. |

### Tier 3 — Trust Destroyers (`ERROR` · `-25 pts` for `TD-T3-*` · `-15 pts` for `RC-*` · Hard Gate: `0`)

1. **`TD-T3-UNBACKED-BENCH`:** Multiplier (`10x faster`, `50% smaller`, `快 5 倍`) with no table, benchmark script link, or hardware note within `±15` lines.
2. **`RC-LNK-003` (Placeholders / Leaks):** Unresolved `yourusername`, `your-repo`, `example.com/your`, `path/to/image`, `[insert ...]`, `TODO`/`TBD`/`FIXME`, `localhost` links, or OS absolute paths.
3. **`RC-LNK-001` (Broken Local Paths):** Any relative link or image failing a **case-sensitive** existence check.
4. **`TD-T3-UNVERIFIED-CMD` *(Agent Code-Truth Gate — manual/agent check, not static regex)*:** CLI flags or `npm`/`pip`/`cargo` install commands verified against manifests / `--help` / registry (default to source install if unpublished).
5. **`RC-LAY-001` (Badge Wall):** `> 6` badges (`WARN`; `> 10` is `ERROR`) in top `<= 50` lines, mixed styles, or vanity badges (`PRs Welcome`, `Made with`, `Maintained`).
6. **`TD-T3-LICENSE-MISMATCH`:** README declares a license when no root `LICENSE*` exists, or conflicts with root `LICENSE*` / manifest (`package.json`, `pyproject.toml`, `Cargo.toml`).
7. **`TD-T3-RIGGED-TABLE`:** Comparison table (`>= 3` cols, `>= 3` feature rows) with self = `100%` ✅ and every competitor `< 35%` ✅.
8. **`RC-VIS-001` (Dark-Mode Hazards):** Transparent dark/light-ink PNG/WebP without `<picture>` dark/light pairing or opaque card surface (paired with `RC-VIS-002..005` and `RC-SVG-*`).

*Automated rule count in `scripts/audit_readme.py`: `54` (`9` `EN-T1-*` + `6` `ZH-T1-*` + `9` `ST-T2-*` + `3` `TD-T3-*` + `27` `RC-GFM/VIS/SVG/LNK/LAY-*`); `TD-T3-UNVERIFIED-CMD` is enforced at the Agent code-truth verification gate.*

## 4. Non-Goals & Honest Comparison Rules

- **Non-Goals ("When NOT to Use This"):** State **3–5 concrete trade-offs** a reasonable user might want that you deliberately exclude, and name the better tool for each excluded case (*"Need multi-region consensus? Use etcd."*). **Never write humblebrags** (❌ *"Non-goal: being bloated like legacy tools"*).
- **Honest Comparison Tables:** Concede **1–2 genuine wins** to named real incumbents (`ripgrep`, `SQLite`, `ruff`, `tree-sitter`); compare verifiable properties (*Speed*, *Runtime deps*, *Config overhead*, *License*), never subjective vibes (*"Modern UX"*). Skip the table if no real rival exists (write 2 lines of *Prior Art* instead).

## 5. Ten Before → After Rewrites (EN + ZH)

1. **Tagline (EN):**
   - ❌ `🚀 A blazingly fast, next-gen, AI-powered CLI that seamlessly supercharges your Git commit workflow!`
   - ✅ `CLI that generates Conventional Commit messages from staged git diffs using a local Ollama model.`
2. **Tagline (ZH):**
   - ❌ `🚀 一站式 AI 赋能的智能 Git 提交工具，为你带来开箱即用的极致开发体验，全面降本增效！`
   - ✅ `基于本地 Ollama 模型读取暂存区 git diff、自动生成 Conventional Commits 提交信息的命令行工具。`
3. **Hero Description (EN):**
   - ❌ `In today's fast-paced landscape, EnvVault is a comprehensive, robust, and scalable solution crafted with precision to say goodbye to config drift.`
   - ✅ `` `envvault` encrypts `.env` files with age keys so teams commit secrets into Git and decrypt them in CI with one private key. No vault server, SaaS account, or daemon required. ``
4. **Hero Description (ZH):**
   - ❌ `随着大语言模型的迅猛发展，VideoKB 应运而生，打造强大而优雅的一站式多模态知识平台，为科研保驾护航。`
   - ✅ `` `VideoKB` 将本地教学与会议视频按画面场景与字幕证据切块建立索引，支持按关键词直接定位到具体时间点回放。全程本地运行（SQLite + Whisper），不上传原始视频到云端。 ``
5. **Feature List (EN):**
   - ❌ `- 🚀 **Blazingly Fast**: Built with Rust. / - 🧩 **Modular Architecture**: Easy to extend. / - ✨ **Seamless**: Out of the box.`
   - ✅ `- **Single 3.8 MB static binary** (Rust, 0 runtime deps); scans 50k files in ~140 ms on M2 ([bench](bench/run.sh)).`
   - ✅ `- **Strict read-only default** — prints diffs to stdout; requires \`--write\` to touch disk. **Offline** — zero network calls (\`--unshare-net\`).`
6. **Feature List (ZH):**
   - ❌ `- ⚡ **极速响应**：Go 打造极致性能。/ - 🛠️ **高度可配置**：全方位满足痛点。/ - 🌈 **开箱即用**：无缝融入工作流。`
   - ✅ `- **单文件分发**：6.1 MB 静态二进制，无需 Python/Node 运行时。/ - **增量断点续传**：状态写入本地 SQLite，中断后自动跳过已完成分片。/ - **显式配置校验**：启动前校验 \`config.toml\`，缺项报精确行号。`
7. **Honest Comparison Table (EN)** *(replaces `OurTool ✅✅✅` vs `ripgrep ❌❌❌`)*:

   | Dimension | `astgrep-mini` | `ripgrep` | `tree-sitter CLI` |
   | :--- | :--- | :--- | :--- |
   | Match granularity | Syntax-tree nodes | Regex over raw bytes | Syntax-tree queries |
   | Speed on 100k LOC | ~420 ms (parses AST) | **~35 ms** *(fastest)* | ~500 ms |
   | Supported languages | 4 (TS, Py, Go, Rust) | **Any text file** | **100+ grammars** |
   | Config overhead | Zero (inline pattern) | Zero | Requires `.scm` queries |
8. **Verified Quickstart (EN):**
   - ❌ `Works effortlessly out of the box! npm install -g my-cool-tool && my-cool-tool --magic`
   - ✅ `Requires Node.js >= 20 and git. (Not yet published to npm; install from source.)` → `git clone ... && npm ci && npm run build && node dist/cli.js --staged --strict` + literal stdout (`1 issue found in 0.18s (exit 1)`).
9. **Non-Goals (EN):**
   - ❌ *"We aim to support every database and workflow in the future!"*
   - ✅ `- **Multi-node queueing:** Single SQLite WAL file; for >5,000 jobs/sec or HA, use BullMQ or Temporal. / - **Web UI:** CLI + Prometheus metrics only. / - **Windows:** POSIX advisory locks (Linux/macOS only).`
10. **Non-Goals (ZH):**
    - ❌ `致力于打造全能本地文档同步神器，后续逐步覆盖所有云盘与笔记软件。`
    - ✅ `- **多人实时协同**：单机 Markdown 单向同步，不处理 CRDT 冲突；多人协作请用 Notion 或飞书。/ - **百 GB 媒体库**：整文件哈希校验不做分块差分；超大视频归档建议用 \`rclone\` 或 \`restic\`。`
