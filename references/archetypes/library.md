# Archetype: Library / SDK / Runtime / Framework

High-speed docs gateway. Prove API ergonomics in under 10 seconds with a runnable snippet, then hand off deep reference to an external docs site.

## Empirical Targets (n = 25 Breakout Libraries)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length Budget** | `70–220` lines (`300–900` words) | Median `131` lines / `569` words / `2` code blocks |
| **Badges** | `0–5` (`flat` or `flat-square`) | Median `4` (`16%` use `0`; CI, registry version, license, bundle size, `llms.txt`) |
| **Repo Metadata** | Desc `45–90` chars · `8–12` topics | Median `66` chars · `9` topics · **`100%` homepage** · **`100%` external docs** |
| **Visuals & Code** | SVG wordmark + early API taste | `60%` non-badge SVG · `32%` `<picture>` · `44%` above-fold code snippet |
| **Motion & Diagrams** | Skip GIFs/videos & Mermaid | `92%` no GIF/video · `0%` Mermaid across all 25 libraries |

- **About Description Formula:** Name runtime/language + core primitive + key constraint (e.g., *"TypeScript-first schema validation with static type inference"*).
- **Recommended Presets:** Primary `minimal-mono` (core libraries, runtimes, algorithms) or `editorial-docs` (multi-module SDKs, frameworks, data/ML toolkits). See `references/visual-presets.md`.

## Gateway vs. Pure Portal & Visual-Library Exception

- **Default — Self-Sufficient Gateway (`80–220` lines, `zod`/`hono`):** Standard for all installable packages. Combines SVG wordmark, 6–15 line API taste, hard technical specs, install command, minimal usage tour, and prominent external docs link.
- **Pure Portal (`< 50` lines, `shadcn/ui`):** Use **only** when an interactive web docs site *is* the distribution channel with independent organic traffic. Never strip a new/growing package down to a bare portal.
- **Visual-Library Exception (`textual`/`rich`/`trpc`):** If the library renders terminal/web UI, charts, or IDE type autocomplete, show the rendered visual **directly beside** the minimal source code (`<img align="right">` or 2-column HTML `<table>` widget gallery) plus a zero-install demo command (`uvx` / `npx`).

## Above-the-Fold Formula (Lines 1–45)

1. Centered `<picture>` dark/light SVG wordmark or compact typographic header (`60%` non-badge SVG adoption).
2. Crisp 1–2 line positioning naming the language/runtime and primary abstraction.
3. Compact badge strip (`<= 5`) + centered navigation bar (`Docs · Playground · Discord`), plus 2026 **`llms.txt` / Agent Skill / MCP** link where applicable (`pydantic`, `polars`).
4. **6–15 line runnable "Taste of API" snippet** directly above the fold (`hono`, `zod`, `duckdb`, `httpx`), OR a `<picture>` benchmark chart for speed-first tools (`ruff`).

## Canonical H2 Sequence

1. **`## Features` / `## What is <Lib>?`** — 5–8 scannable specs with verifiable numbers (`2 kB` gzipped core, `0` dependencies, supported runtimes/versions, spec compliance).
2. **`## Installation`** — 1–2 copy-paste package-manager commands (`npm i`, `uv add`, `cargo add`).
3. **`## Quick Start` / `## Basic Usage`** — 1–3 focused snippets covering happy path + error handling or type-inference payoff; stop before mirroring the docs site.
4. **`## Documentation`** — Prominent handoff to hosted docs, API reference, live playground, and optional `llms.txt` / Skill.
5. **`## Adopters` / `## Testimonials` / `## Sponsors`** (`48%`) — Include **only** real, linked, verifiable production users or public quotes; omit if none exist yet.
6. **`## Contributing` & `## License`**.

## Library-Specific Anti-Patterns

- **Duplicating the docs site inside README:** Pushing past 400–500 lines creates drift; `100%` of breakout libraries keep README as a conversion gateway to hosted docs.
- **Burying the code snippet:** Developers judge libraries by API ergonomics in `< 10` seconds. Put idiomatic code in the top 45 lines.
- **"Meta" or self-referential examples:** Demonstrate on plain domain objects (`User`, `Order`, `hello.txt`), never on the library's own internal AST.
- **Unverifiable social proof or buzzwords:** Replace vague adjectives with bundle size, dep count, and runtime compatibility.

## Structural Skeleton

````markdown
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.svg">
  <img alt="libname" src="docs/assets/logo-light.svg" width="260">
</picture>

**`<Core primitive>` for `<runtime/language>` — `<hard spec: e.g. 2 kB gzipped, zero dependencies>`.**

[![CI](...)][ci] [![Version](...)][pkg] [![License](...)][lic]

[Docs](https://docs.example.dev) · [Playground](https://play.example.dev) · [llms.txt](https://docs.example.dev/llms.txt)

</div>

```ts
import { createClient } from 'libname'

const res = await createClient().get('/users/1')
console.log(res.data.name)
```

## Features
- **Zero runtime dependencies** (`2.1 kB` minified + gzipped).
- **Runs everywhere:** Node `>= 20`, Deno, Bun, Cloudflare Workers.

## Installation
```bash
npm install libname
```

## Basic Usage
## Documentation
Full API reference, guides, and migration notes live at **[docs.example.dev](https://docs.example.dev)**.

## Contributing
## License
````
