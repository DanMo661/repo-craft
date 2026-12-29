# Archetype: App (Desktop, Web & Self-Hosted)

Visual product storefront. Show the live UI above the fold (`100%` of winners), provide a 1-command deploy or live demo, and offload deep reference to an external docs site.

## Empirical Targets (n = 25 Breakout Apps)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length Budget** | `500–1,400` words (`100–230` lines) | Median `879w / 165L` · **`0%` over `2,500w`** (hard ceiling `2,100w`) |
| **Badges** | `0–6` (`flat`) | Median `4` (`16%` use `0`; Docker pulls, release, license, Discord) |
| **Repo Metadata** | Desc `60–115` chars · `8–15` topics | Median `104c` · `12` topics (`96%`) · **`96%` homepage** · **`100%` external docs** |
| **Visual Proof** | **Mandatory above the fold** | **`100%` above-fold UI visual** · `88%` logo/banner · `80%` centered hero |
| **Activation** | Live demo + Docker 1-liner | **`52%` live demo** · **`52%` Docker quickstart** · `28%` app stores/Flathub |
| **Restraint** | `0–1` table · `1–3` code blocks | `24%` GH Alerts · `24%` dark/light · `4%` Mermaid · `100%` SPDX license |

- **Recommended Preset:** Primary `product-studio`; fallback `minimal-mono` (or `craft-badge` for compact desktop utilities). See `references/visual-presets.md`.

## Choose Your Structural Variant

### Variant A: Minimalist Self-Hosted Storefront (`memos`, `immich`, `paperless-ngx`, `Stirling-PDF`)
Best for Docker-first self-hosted web apps and privacy-first personal tools:
1. Centered `<picture>` SVG wordmark (`width="220–300"`) + 1-sentence pitch + inline link bar (`Demo · Install · Docs · Discord`) + `2–5` restrained badges.
2. Full-width hero UI screenshot above the fold — wrap light + dark UI captures in `<picture>`.
3. Optional single data-safety alert (`> [!WARNING]` / `> [!CAUTION]`) if user data or hosting hygiene is critical.
4. Live Demo link (+ demo credentials if public) + 4–6 bold-lead capability bullets (`**Outcome.** Concrete detail.`).
5. Single copy-paste `docker run` or `docker compose` block + localhost URL, linking K8s/Helm/binary installs to docs.

### Variant B: Rich Visual / Accordion Product Hub (`excalidraw`, `glance`, `marimo`, `localsend`, `ghostty`)
Best for cross-platform desktop apps, dashboards, and interactive studios:
- **Combined Hero Banner (`excalidraw`):** Merge brand mark + UI preview into one `<picture>` dark/light visual so visitors grasp the app in `< 2` seconds.
- **GIF-per-Capability (`marimo`):** Pair key workflows with short focused GIFs (`width="700"`) or interactive browser demo links.
- **`<details>` Progressive Disclosure (`glance`):** Collapse long sample YAML configs, alt install paths, and FAQs inside `<details>` so the default rendered page stays under 2 screens tall.
- **OS Download Matrix (`localsend`):** Use one compact OS × Package Manager table (Homebrew, Winget, Scoop, Flathub, App Store, F-Droid) + minimum OS version note.

## Canonical H2 Sequence

1. **`## Features` / `## Overview`** — 4–6 concrete outcome bullets, then link full feature matrix to docs.
2. **`## Live Demo` / `## Screenshots`** — Public sandbox URL + credentials, or secondary workflow views.
3. **`## Quick Start` / `## Installation`** (`92%` prevalence) — 1-command Docker/Compose or OS download table.
4. **`## Configuration` / `## Integrations`** — Folded via `<details>` + optional CLI, browser clipper, or MCP server companion (`excalidraw`, `memos`, `spacedrive`).
5. **`## Documentation` & `## Support`** (`100%` link externally) — Gateway to `docs.*`, FAQ, Discord/Matrix.
6. **`## Non-Goals` / `## Commercial Tier`** — State open-core tiers (`Excalidraw+`), roadmap status (`ghostty`), or offline-only commitments (`bruno`) plainly.
7. **`## Contributing` (`80%`), `## Sponsors` (`44%`), `## License`**.

## App-Specific Guardrails & Anti-Patterns

- **Data-safety alerts build trust:** Call out backup policies (`immich` 3-2-1 warning), untrusted host risks (`paperless-ngx`), or filesystem caveats (`uptime-kuma` NFS) using `> [!WARNING]`.
- **Frame every screenshot:** Unbordered light captures dissolve into `#ffffff`; dark captures dissolve into `#0d1117`. Use `1px` neutral borders (`#cfd8e3` / `#2f3b49`) and `<picture>` light/dark pairs.
- **Avoid the Monolith Spec Dump:** Under-discovered `contrast-low` repos average `1,432` words, `3` tables, and `6.9` code blocks without external docs. Offload reference tables to `docs.*` or fold in `<details>`.
- **Skip feature-checklist wars:** Only `8%` of breakout apps include comparison tables (vs. `31%` in `contrast-low`). Lead with screenshots, live demos, and crisp positioning instead.

## Structural Skeleton

````markdown
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.svg">
  <img alt="AppName" src="docs/assets/logo-light.svg" width="240">
</picture>

**`<Plain-English positioning: e.g. Self-hosted note server with instant full-text search>`.**

[![Release](...)][rel] [![Docker](...)][dkr] [![License](...)][lic]

[Live Demo](https://demo.example.app) · [Quick Start](#quick-start) · [Docs](https://docs.example.app) · [Discord](...)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/ui-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/ui-light.png">
  <img alt="AppName main workspace" src="docs/assets/ui-light.png" width="100%">
</picture>

</div>

> [!WARNING]
> Back up `/data` before upgrading major versions; see the [Backup Guide](https://docs.example.app/backups).

## Features
- **Local-first storage:** Single SQLite database; zero external cache or broker required.

## Quick Start
```bash
docker run -d --name appname -p 8080:8080 -v app_data:/data ghcr.io/owner/appname:latest
```
Open `http://localhost:8080`. For Kubernetes, Helm, or binary installs, see [Deployment Docs](https://docs.example.app/deploy).

<details>
<summary>Environment variables & Docker Compose example</summary>

```yaml
# docker-compose.yml
```

</details>

## Non-Goals
## Contributing
## License
````
