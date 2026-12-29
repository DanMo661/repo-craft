# GitHub Metadata, Bilingual Sync & 2-Minute Launch Kit

Discovery happens **before** anyone opens `README.md` — in GitHub Search, Topic feeds, Google snippets, and X/Discord link unfurls. Across the full `n = 148` dataset, under-discovered `contrast-low` repos trail breakouts (`n = 132`: `81.1%` homepage, `87.1%` topics, `97.7%` license, `61` chars median desc) by **`-31.1pp`** on homepage URL, **`-24.6pp`** on topics, **`-10.2pp`** on license presence, and write **`2.2×` longer** descriptions (`135.5c` vs. `61c` median).

## 1. GitHub `About` Description Formula

- **Limits & Targets:** Hard GitHub limit `350c`; search cards and Google truncate at `~120–160c`. **Target `50–100` chars** (soft cap `120c`).
- **Formula:** `[Front-Loaded Concrete Category/Noun] + [Core Action] + [Key Constraint / Runtime / Differentiator]`
- **Rules:** Plain text only (Markdown renders literally; max `0–1` emoji shortcode); never start with the repo name or `"A tool that..."`; zero Tier 1 slop words.

| Archetype | Empirical Desc Target | Topics Target | Homepage URL | External Docs |
| :--- | :--- | :--- | :--- | :--- |
| **`cli`** | `35–60c` (med `44c`) | `6–10` (med `6`) | Optional (`52%`) | High (`84%`) |
| **`library`** | `45–90c` (med `66c`) | `8–12` (med `9`) | **Mandatory (`100%`)** | **Mandatory (`100%`)** |
| **`ai-agent`** | `45–140c` (med `61c`) | `8–15` (med `9`) | **Expected (`92%`)** | **Mandatory (`96%`)** |
| **`app`** | `60–115c` (med `104c`) | `8–15` (med `12`) | **Mandatory (`96%`)** | **Mandatory (`100%`)** |
| **`plugin`** | `50–85c` (med `59.5c`) | `5–10` (med `5.5`) | Recommended (`65%`) | High (`90%`) |
| **`hardware`** | `50–90c` (med `62.5c`) | `8–15` (med `9`) | Expected (`75%`) | **Mandatory (`100%`)** |

| Archetype | Weak `About` (Avoid) | Strong `About` (`50–100` chars) |
| :--- | :--- | :--- |
| **CLI** | `🚀 A blazingly fast next-gen log tool for modern devs` | `Terminal JSON log viewer with SQL filtering and zero runtime dependencies` (`73c`) |
| **Library** | `AwesomeRepo - making caching effortless in Python` | `Async SQLite-backed HTTP cache for Python httpx with TTL and ETag support` (`73c`) |
| **App** | `An all-in-one AI solution for knowledge management` | `Self-hosted video knowledge base with scene-level OCR and timestamp search` (`74c`) |
| **Skill** | `Supercharge your GitHub READMEs with AI magic ✨` | `Agent skill for code-verified GitHub READMEs, dark/light visuals, and anti-slop linting` (`87c`) |

## 2. Four-Slot `Topics` Taxonomy (`5–10` Tags)

- **Constraints:** Max `20` topics, `<= 50c` each, `^[a-z0-9][a-z0-9-]{0,49}$` (lowercase ASCII + hyphens; **always public**, even on private repos). Never leave `0` topics (`37.5%` of `contrast-low` repos) and never duplicate the repo name.
- **4-Slot Allocation:**
  1. **Category / Archetype (`1–2`):** `cli`, `tui`, `library`, `self-hosted`, `agent-skills`, `github-action`, `firmware`
  2. **Language / Runtime (`1–2`):** `rust`, `typescript`, `python`, `go`, `cpp`, `lua`
  3. **Problem / Domain (`2–3`):** `readme-generator`, `markdown-linter`, `sqlite`, `log-viewer`, `static-analysis`
  4. **Ecosystem / Host (`1–3`):** `github`, `claude-code`, `cursor`, `docker`, `neovim`, `obsidian`, `esp32`
- Use GitHub's canonical slugs (`cli` over `command-line-interface-tool`; `agent-skills` over `my-skill-2026`).

## 3. Homepage, Sidebar Hygiene & Cross-Surface Coherence

- **Homepage URL:** Point to docs site, live demo, or package registry — **leave blank** rather than self-linking `https://github.com/<owner>/<repo>`.
- **Sidebar Cleanup:** In GitHub **About (⚙️)**, uncheck empty unused sections (*Wikis*, *Projects*, *Packages*, *Deployments*). Ensure root `LICENSE` exists (`100%` of breakouts vs. `87.5%` of `contrast-low`).
- **4-Surface Coherence Check:** Verify alignment across (1) `About` description, (2) README opening 1-sentence pitch, (3) `1280×640` Social Preview preset/palette, and (4) verified install commands + latest release version.
- **Edge Cases:** Never fabricate `npm i` / `pip install` for unpublished packages (default to source install and note registry publishing in the checklist). For **private/internal repos**, skip Show HN, public star badges, and Social Preview.

## 4. Global Bilingual Strategy (`README.md` + `README.zh-CN.md`)

| Project Profile | Recommended Setup | Rationale |
| :--- | :--- | :--- |
| Global dev tool / library / Skill (no CN-only hooks) | **EN-only (`README.md`)** | Zero drift cost; global developers default to English. |
| Global tool targeting both HN/GitHub and V2EX/Juejin/HelloGitHub | **`README.md` (EN) + `README.zh-CN.md` (ZH)** | Maximizes both global and domestic reach cleanly. |
| China-only ecosystem tool (WeChat, Xuexitong, domestic APIs) | **`README.md` (ZH)** + optional concise `README.en.md` | Serves actual users first without forced awkward English. |

- **Naming & Root Placement:** Default to BCP 47 **`README.zh-CN.md`** for new repos (`zh-CN` vs. `zh-TW`). **Preserve existing `README_ZH.md`** if inbound links already exist. Always keep both files in the **repo root** so relative asset paths (`./assets/...` or `./docs/assets/...`) resolve identically.
- **Flag-Free Switcher:** Place below H1/logo with native script names (**never** 🇺🇸/🇨🇳 flags); bold plain text for current file (no self-link):
  ```html
  <!-- README.md -->
  <p align="center"><strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a></p>
  <!-- README.zh-CN.md -->
  <p align="center"><a href="./README.md">English</a> · <strong>简体中文</strong></p>
  ```
- **Anti-Drift & Transcreation:** Treat `README.md` as structural source-of-truth (same H2s, verified commands, numbers, images). Add `<!-- repo-craft:sync-source README.md -->` at the bottom of the secondary file. **Transcreate idiomatically** — never machine-translate — and run `ZH-T1` + `ST-T2` anti-slop lint independently on the Chinese file.

## 5. Exact 2-Minute GitHub + Show HN Launch Checklist

Emit verbatim at Phase 3 delivery (never execute `gh repo edit` silently without user permission):

````markdown
## 2-Minute GitHub Pre-Launch Checklist

1. **Apply Repo Metadata (30s)** — Run via GitHub CLI or paste in **About (⚙️)**:
   ```bash
   gh repo edit --description "<50-100 char About>" \
     --homepage "<https://docs-or-demo-url>" \
     --add-topic <t1>,<t2>,<t3>,<t4>,<t5>,<t6>
   ```
   - Uncheck empty sidebar sections (*Wikis*, *Projects*, *Packages*, *Deployments*).
2. **Upload Social Preview (20s)** — *(No GitHub REST/GraphQL API exists; manual upload required)*:
   - Open `https://github.com/<owner>/<repo>/settings` → **General** → **Social preview** → **Edit** → **Upload an image...**
   - Upload `assets/social-preview.png` (or `docs/assets/social-preview.png` matching repo convention; `1280×640`, opaque PNG, `< 1 MB`). Test X/Twitter cache refresh with `?v=2`.
3. **Dual-Theme Live Render Check (30s)** — Push and inspect `README.md` on `github.com` in **Light** and **Dark Default**:
   - Confirm `<picture>` assets swap cleanly with legible contrast, media loads fast, and zero relative links 404.
4. **Publish Initial Release (20s)** — Tag `v0.1.0` (or `v1.0.0`) with concise changelog notes so the sidebar displays a real release.
5. **Show HN / Community Launch Prep (Optional, 20s):**
   - **Title:** `Show HN: <Name> – <plain 50–70 char description>` (zero hype words, no `!`).
   - **URL:** Link directly to the GitHub repo or immediately tryable live demo — never a waitlist/signup wall.
   - **Maker First Comment (draft ready):** (a) why I built it, (b) how it works under the hood, (c) known limitations & non-goals. Block 2–3 hours for candid Q&A; never solicit upvotes.
````
