---
name: repo-craft
description: >
  Turn a raw code repository into a high-converting, dark-mode-safe global GitHub
  storefront: code-verified README.md (and optional bilingual README.zh-CN.md / README_ZH.md),
  zero-Figma light/dark SVG banners, pure-SVG terminal cards, 1280x640 Social Preview PNG,
  deterministic EN+ZH anti-slop & GFM/dark-mode auditing, local Light/Dark GitHub render preview,
  and copy-paste Repo SEO metadata (About, Topics, 2-minute launch checklist).
  Backed by an empirical study of 148 GitHub repositories across 6 archetypes.
  Use when asked to write, redesign, polish, or audit a GitHub README / project homepage /
  intro page / repo presentation / Social Preview, or "写项目简介/优化README/美化项目主页/
  给README去AI味/体检README/生成Social Preview/准备开源发布门面".
  Do NOT use for personal GitHub Profile (<user>/<user>) pages, full multi-page docs sites
  (Docusaurus/VitePress), or unverified marketing landing copy detached from real code.
license: MIT
compatibility: >
  Works with any coding agent supporting file read/write and Python 3.10+ shell execution
  (Claude Code, Codex, Cursor, Antigravity, DeepSeek Harness, OpenCode, ZCode).
  Optional Pillow enables PNG dark-mode contrast checks; optional local Chrome/Edge enables
  crisp 1280x640 PNG Social Preview and Light/Dark render screenshots.
metadata:
  author: DanMo661
  version: "0.2.0"
---

# repo-craft — Evidence-First GitHub Storefront Engine

Most good open-source projects lose visitors in the first 10 seconds: either a bare draft with zero visuals, a 3,000-word spec dump, or unedited AI copy stuffed with `🚀 Blazingly Fast` and transparent PNGs that vanish in GitHub Dark Mode.

**Core principle:** Ground every word in verified repository code, match layout to project archetype (backed by a 148-repo empirical benchmark), pair copy with dark/light-safe visual assets, and pass deterministic anti-slop + GitHub rendering audits before shipping.

**Language rule:** Converse with the user in the language they invoked the skill with. Default generated repository copy is **global English (`README.md`)** unless the user requests Chinese-primary or bilingual (`README.md` + `README.zh-CN.md`; preserve `README_ZH.md` if it already exists).

---

## Modes (Pick Before Starting)

- **`craft` (default):** Full 4-phase storefront build or redesign (`README.md` + visual assets + audit + preview + Repo SEO checklist).
- **`audit`:** Read-only inspection. Run Phase 0 + `scripts/audit_readme.py`, output the scorecard and prioritized fixes, and **do not edit any repository files**.
- **`polish`:** Surgical upgrade of an existing solid README: strip AI slop, fix dark/light & GFM traps, tighten above-the-fold framing, and preserve the author's voice, custom screenshots, and anchor links.
- **`assets`:** Generate or refresh visual assets only (Light/Dark `<picture>` SVG banner, pure-SVG terminal card, `1280×640` Social Preview PNG).

---

## Six Non-Negotiable Invariants

1. **Code Truth Only:** Every command, CLI flag, dependency, runtime version, config key, and benchmark figure in README must come from actual source files, manifests, or real command output. Never fabricate `npm install` / `pip install` for unpublished packages; never invent flags or fake Roadmaps.
2. **Zero Tier-1 Slop:** Never emit banned EN/ZH hype clichés (`blazingly fast`, `seamless`, `unleash`, `supercharge`, `game-changer`, `harness the power`, `comprehensive solution`, `一站式`, `全面赋能`, `无缝衔接`, `应运而生`, `保驾护航`) or uniform `🚀 **Bold**:` emoji bullet walls.
3. **Dark/Light Safety by Default:** Always use HTML5 `<picture>` with `prefers-color-scheme: dark` and `light` sources plus a fallback `<img>`; never deprecated `#gh-dark-mode-only`. Never ship bare black/white ink on transparent PNGs/SVGs; wrap generated banners/cards in opaque rounded containers (`rx="16"`, 1px border) so they survive OS-vs-GitHub theme desync.
4. **GitHub Sanitizer Fidelity:** Never emit `<style>`, `style="..."`, `class="..."`, `target="_blank"`, inline `<svg>`, `<foreignObject>`, Google Fonts inside SVG, or relative `<video>` paths. Always leave blank lines inside `<details>` / `<div align="center">` before Markdown syntax.
5. **Anti-Cookie-Cutter Restraint:** Select one of the 5 distinct visual presets (`minimal-mono`, `product-studio`, `terminal-hacker`, `editorial-docs`, `craft-badge`) rather than one generic gradient template. Keep header badges `0–6` (median in top repos is `4`; `0` badges is often cleaner). Default away from sprawling Mermaid diagrams (used by only `0.8%` of breakout repos).
6. **Honest Trade-Offs:** When comparing against incumbents, concede 1–2 genuine wins to real competitors. Include concise **Non-Goals / Limitations** when scope boundaries matter. Never run `gh repo edit` or push to remote without explicit user consent.

---

## 4-Phase Workflow

### Phase 0 — Silent Reconnaissance (0 Questions Asked)

*(Here `<skill_dir>` refers to the directory containing this `SKILL.md` file.)*

Inspect the target repository thoroughly **before** asking the user anything:

1. **Read project truth:** manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `SKILL.md`, `Dockerfile`), primary entrypoints, CLI parser or `--help`, `.github/workflows/`, `LICENSE*`, `docs/`, existing `README*.md`, and `git remote -v` / recent `git log -n 10 --oneline`.
2. **Baseline existing README (if present):**
   ```bash
   python -B <skill_dir>/scripts/audit_readme.py README.md --repo-root . --format text
   ```
3. **Classify Archetype & Visual Preset** using the routing table below:

| Repo Archetype | Load Blueprint | Default Preset (Fallback) | Hero Priority (Lines 1–45) |
| :--- | :--- | :--- | :--- |
| **CLI / TUI / Dev Binary** | `references/archetypes/cli.md` | `terminal-hacker` (`minimal-mono`) | Terminal SVG card / VHS GIF / benchmark `<picture>` + 1-line pitch |
| **Library / SDK / Framework** | `references/archetypes/library.md` | `minimal-mono` (`editorial-docs`) | Crisp `<picture>` wordmark + 6–15 line runnable API snippet + docs link |
| **AI Agent / MCP / Skill** | `references/archetypes/ai-agent.md` | `craft-badge` (`product-studio`) | Product visual or 5-line ASCII loop + multi-entry Quickstart + `llms.txt`/MCP |
| **Desktop / Web / Self-Hosted App** | `references/archetypes/app.md` | `product-studio` (`minimal-mono`) | Centered `<picture>` banner + framed UI screenshot + Live Demo / Docker |
| **Editor / Browser / PKM Plugin** | `references/archetypes/plugin.md` | `craft-badge` (`product-studio`) | Host-app name in pitch + UI delta visual/2×2 grid + store/manager install |
| **Hardware / Embedded / Robotics** | `references/archetypes/hardware.md` | `editorial-docs` (`minimal-mono`) | `<picture>` banner + User/Dev split + MCU matrix + safety disclaimer |

*If `mode == audit`, output the audit scorecard and top prioritized fixes now and stop.*

---

### Phase 1 — 10-Second Hypothesis Card (Single Confirmation Gate)

Skip Phase 1 if the user explicitly requested a zero-confirmation fast path (e.g., *"just rewrite README in EN+ZH and generate assets"*). Otherwise, send **one compact confirmation card** (never a multi-turn survey):

```markdown
I inspected `<repo-name>` (`<archetype>` · `<language/runtime>` · preset: `<preset>`). Working brief:

- **Positioning & delta:** <1-sentence concrete positioning inferred from code>
- **Verified proof & quickstart:** <verified install path + visual/demo plan + flags/commands confirmed from source>
- **Planned upgrades:** <concrete gaps to fix, e.g. dark/light banner, 1280×640 Social Preview, strip N slop hits, add Non-Goals>

Reply **"go"** to proceed with defaults, or tweak:
1. **Key differentiator vs `<incumbent A / B>`?** *(Default: keep inferred positioning above.)*
2. **Language & publish state?** *(Default: `README.md` (EN) [or EN + `README.zh-CN.md`]; source install unless confirmed published on npm/PyPI/crates.)*
```

**Hard cap:** At most **2 short delta questions**, each with a clear default.

---

### Phase 2 — Autonomous Build, Asset Generation & Self-Audit

Load **only** the required reference modules before writing:
- Always: the single matched `references/archetypes/<archetype>.md` + `references/anti-slop.md`
- When generating or checking visuals: `references/visual-presets.md`
- For final metadata & bilingual handoff: `references/metadata-launch.md`

Execute in order:

1. **Generate Visual Assets** (when missing or refreshing, save to `assets/` or `docs/assets/` matching repo conventions):
   ```bash
   # Light + Dark <picture> SVG banner (opaque card, system fonts, zero external deps)
   python -B <skill_dir>/scripts/gen_assets.py banner \
     --title "<Name>" --tagline "<Short tagline <=72c>" \
     --preset <preset> --out-dir assets

   # Optional: Pure-SVG terminal card for CLIs (real captured output, never fabricated)
   python -B <skill_dir>/scripts/gen_assets.py terminal \
     --title "<shell — name>" --cmd "<verified cmd>" \
     --output-file <captured_stdout.txt> --out assets/terminal-demo.svg

   # 1280x640 opaque PNG Social Preview (<1 MB, safe-zone compliant)
   python -B <skill_dir>/scripts/gen_assets.py social \
     --title "<Name>" --tagline "<Short tagline>" --repo "<owner/repo>" \
     --preset <preset> --out assets/social-preview.png
   ```
   *For interactive GUI apps in headless environments without live screenshots, do NOT generate fake AI UI mockups; emit a crisp capture spec (Light + Dark, `1600–1920px` 2× Retina) in the handoff checklist.*

2. **Draft / Upgrade `README.md`** (and `README.zh-CN.md` / `README_ZH.md` if bilingual):
   - Follow the matched archetype's line budget, above-the-fold formula, and section sequence.
   - Move deep reference tables/specs into `docs/` or `<details><summary>...</summary>` (with blank lines after `</summary>`).
   - If bilingual, transcreate idiomatically (never machine-translate into Chinese PPT-slop); place a flag-free language switcher (`**English** · [简体中文](README.zh-CN.md)`) in the header.

3. **Run Deterministic Audit Gate (MUST PASS, Exit 0):**
   ```bash
   python -B <skill_dir>/scripts/audit_readme.py README.md \
     --repo-root . --archetype <archetype> \
     --check-social-preview assets/social-preview.png
   ```
   If bilingual, run `audit_readme.py` on the Chinese README too (`--lang zh`). Fix **every `ERROR`** and re-run until `PASS` (`exit 0`, score `>= 85`, `0` Tier-1 slop hits, `0` broken case-sensitive paths, `0` dark-mode hazards).

4. **Run Local GitHub Dual-Theme Render Preview:**
   ```bash
   python -B <skill_dir>/scripts/preview_render.py README.md \
     --out-dir .repo-craft-preview --themes light,dark,desync --screenshot
   ```
   Inspect `preview-light.png`, `preview-dark.png`, and `preview-desync.png` (or check sanitized HTML if headless browser is absent) for clipped banner text, contrast bugs, broken tables, or awkward above-the-fold spacing. Delete `.repo-craft-preview/` afterward (or ensure it is gitignored) so scratch files never pollute the repo.

---

### Phase 3 — Crisp Delivery & 2-Minute GitHub Handoff

Return one clean summary containing:
1. **Files Created / Updated:** Exact paths for Markdown and visual assets.
2. **Verification Scorecard:** Exact `audit_readme.py` score, error/warning counts, verified commands/paths, and Light/Dark/Desync render check outcome.
3. **Repo Metadata & 2-Minute Launch Checklist** (from `references/metadata-launch.md`):
   - Recommended `About` description (`50–100 chars`), `Topics` (`5–10` curated slugs), and `Homepage` suggestion.
   - Copy-pasteable `gh repo edit` command (never executed silently).
   - 4-step manual upload path for `assets/social-preview.png` (`Settings → General → Social preview`).
   - Optional Show HN / community launch title + 3-part maker first-comment outline (omit for private/internal repos).

---

## Supporting Files (Load On Demand)

| Path | Purpose |
| :--- | :--- |
| `references/benchmark-summary.md` | Unified 148-repo empirical stats (132 breakouts vs. 16 contrast-low) |
| `references/archetypes/` (`cli`, `library`, `ai-agent`, `app`, `plugin`, `hardware`) | Archetype-specific section order, budgets, visual proof, and skeletons |
| `references/visual-presets.md` | 5 aesthetic presets, Primer v8+ tokens, GFM sanitizer & dark/light laws |
| `references/anti-slop.md` | EN + ZH banned clichés, structural tells, Non-Goals & comparison rules, 10 rewrites |
| `references/metadata-launch.md` | About formula, Topics taxonomy, bilingual sync, 2-min GitHub & Show HN checklist |
| `scripts/audit_readme.py` | Deterministic GFM, dark-mode RGBA, SVG, link/anchor, layout & EN/ZH anti-slop auditor |
| `scripts/gen_assets.py` | Zero-Figma `<picture>` SVG banner, pure-SVG terminal card & `1280×640` Social Preview generator |
| `scripts/preview_render.py` | GitHub-sanitized Primer v8+ Light / Dark / Desync renderer & headless screenshot tool |
