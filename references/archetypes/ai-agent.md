# Archetype: AI Agent / Coding Agent / MCP & Skill / LLM Runtime

Multi-entry product launchpad. Route visitors into the right surface immediately (Cloud / CLI / Prompt / SDK / Docker), prove capability with concrete tasks, and state privacy/sandbox boundaries upfront.

## Empirical Targets (n = 25 Breakout AI-Agent Repos)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length Budget** | `100–350` lines (`500–1,600` words) | Median `187` lines / `963` words / `5` code blocks |
| **Badges** | `0–6` (**`0` is normal**) | Median `5` · **`28%` run `0` badges** (`ollama`, `codex`, `cline`, `vllm`) |
| **Repo Metadata** | Desc `45–140` chars · `8–15` topics | Median `61` chars · `9` topics · `92%` homepage · `96%` external docs |
| **First H2** | **`## Quickstart` leads** | `#1` first H2 in **`40%`** (`76%` total prevalence) |
| **Visuals & Tables** | Dark/light `<picture>` + matrices | **`36%` `<picture>`** · **`48%` tables** · **`24%` GH Alerts** · `0%` Mermaid |
| **2026 Signals** | MCP, Skills, `llms.txt` | **`48%` mention MCP** · **`24%` mention Skills** |

- **Topic Rule:** OpenAI/Anthropic megabrands skip topics (`24%` zero-topic in cohort), but indie/growth repos (`browser-use`, `dify`, `vllm`, `firecrawl`) pack `10–18` precise topics — **always set topics** on non-megabrand repos.
- **Recommended Presets:** Primary `craft-badge` (for skills, MCP servers, and compact tools) or `product-studio` (for full web/UI agent platforms); fallback `terminal-hacker` (terminal coding agents) or `editorial-docs` (agent SDKs and inference engines). See `references/visual-presets.md`.

## Above-the-Fold Formula (Lines 1–45)

1. Centered `<picture>` dark/light logo or banner (consider responsive mobile `<source media="(max-width: 600px)">` for wide diagrams).
2. One-sentence positioning stating **where the agent runs** (terminal, IDE, browser, local server, SDK) and **what it produces**.
3. Primary CTA bar (`Docs · Cloud/Demo · Discord`) + `0–6` badges + optional maintained bilingual bar (`opencode`, `dify`).
4. **One immediate comprehension artifact:** full-width UI screenshot (`opencode`, `dify`), **5–6 line ASCII execution loop** (`browser-use`), or 2×2 entry-surface selector (`cline`).

## Multi-Entry Quickstart, ASCII Mental Model & Agent-Readable Hooks

- **Branch `## Quickstart` by entry surface** when multiple runtimes exist:
  1. *Hosted Cloud* (zero local setup)
  2. *CLI* (zero-friction `curl | sh` or `uvx`)
  3. *Prompt-to-Install* (copy-paste prompt for Claude Code / Codex / Cursor)
  4. *Python / TS SDK* (minimal typed snippet)
  5. *Self-Hosted Docker Compose* (state exact CPU/RAM minimums, e.g. `2 vCPU, 4 GiB RAM`, plus secret generation and health-check command)
- **Use a 5–6 line ASCII loop over Mermaid** (`0%` Mermaid adoption in top 25 AI-agent repos):
  ```text
  task ──▶ model plans step ──▶ tool / sandbox executes ──▶ verify ──▶ result
  ```
- **Agent-Readable Callout (2026 pattern):** When exposing docs to coding agents, add a short pointer (`> **AI agents:** Docs index at \`https://docs.example.dev/llms.txt\` — pin exact versions with \`==\`.`).

## Canonical H2 Sequence

1. **`## Quickstart`** (`#1` first H2 at `40%`) — Multi-path install + explicit API-key / local-GPU / RAM prerequisites.
2. **`## What You Can Build` / `## Capabilities`** — 3–5 concrete task scenarios (*"Turn a ticket into a PR"*, *"Extract structured tables from PDFs"*) paired with `520–800px` dark/light `<picture>` screenshots or runnable typed snippets (`pydantic-ai` pattern).
3. **`## Models, Tools & Ecosystem`** (`48%` use tables) — Markdown table of supported LLM providers, MCP servers, Skills/plugins, or IDE surfaces.
4. **`## Documentation`** — External docs hub + `llms.txt` / MCP docs server links.
5. **`## Security, Privacy & Telemetry`** — Use `> [!IMPORTANT]` / `> [!NOTE]` (`24%` GH Alert rate) to state local vs. cloud execution, shell/filesystem sandbox boundaries, API-key handling, and telemetry/retention policy (`claude-code` pattern).
6. **`## Community`, `## Contributing`, `## Citation`** (for research runtimes like `vllm`/`browser-use`), **`## License`** (highlight Apache-2.0 / AGPL / custom enterprise terms).

## Anti-Hype-Wall Rules

- **No 15–40 badge "hype walls":** Avoid social-share strips, Trendshift/ProductHunt banners, and `> [!IMPORTANT] Star Us` prompts (`opencode` scales to `237k★` in `116` lines with `3` badges).
- **Zero autonomous buzzword slop:** `ai-agent` has **4×** the raw slop rate of `cli` (`24%` vs `4%`). Cut *"seamless"*, *"autonomous magic"*, and *"dive into"*; cite dated, linked eval scores (`browser-use`) or exact typed recipes.
- **Never hide operational reality:** Agents run shell commands and send context to LLMs. Omitting local-vs-cloud, model cost/keys, or data retention kills senior-dev trust.

## Structural Skeleton

````markdown
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="agentname — terminal coding agent" src="docs/assets/hero-light.svg" width="880">
</picture>

**`<Action-first positioning naming where it runs and what it outputs>`.**

[Docs](https://docs.example.dev) · [Quickstart](#quickstart) · [Discord](...)

</div>

```text
prompt ──▶ model selects tool ──▶ sandboxed runner ──▶ diff / output
```

> **AI agents & crawlers:** Full index at `https://docs.example.dev/llms.txt`.

## Quickstart
### Option A: CLI (`uvx` / `curl`)
### Option B: Python / TypeScript SDK
### Option C: Self-Host with Docker (`>= 2 vCPU, 4 GiB RAM`)

## What You Can Build
## Models, MCP & Ecosystem
| Surface / Provider | Support | Notes |
| :--- | :--- | :--- |
| Anthropic / OpenAI / Ollama | Native | Bring your own key or local endpoint |
| MCP Servers | Client + Server | `agentname mcp add <url>` |

## Security, Privacy & Telemetry
> [!IMPORTANT]
> Runs locally by default; only explicit prompt context is sent to your configured model endpoint. Telemetry is disabled (`AGENT_TELEMETRY=0`).

## Contributing
## License
````
