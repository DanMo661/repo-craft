# Archetype: Plugin / Extension / Theme (Editor, Browser, PKM, Platform)

Show the exact **host-app delta** above the fold, make installation inside the host platform frictionless, and collapse long reference catalogs into `<details>`.

## Empirical Targets (n = 20 Breakout Plugins)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length Budget** | `500–1,800` words | Median `1,411w / 221L` · expand `> 1,500w` **only** via `<details>` or galleries |
| **Badges** | `0–5` (**`0` is very common**) | Median `2` · **`35%` run `0` badges** (`tokyonight.nvim`, `obsidian-tasks`) |
| **Repo Metadata** | Desc `50–85` chars · `5–10` topics | Median `59.5c` · `5.5` topics · `65%` homepage · `90%` external docs |
| **Visual Delta** | Mandatory above the fold | **`90%` above-fold visual** · `20%` video · `15%` GIF · `0%` Mermaid |
| **Conversion & Folding** | Direct store links + `<details>` | **`45%` direct marketplace/store links** · **`30%` `<details>`** (highest of all groups) |

- **Recommended Presets:** Primary `craft-badge` (IDE plugins, Obsidian/Raycast extensions, GitHub Actions, userscripts); Fallback `product-studio` (visual browser extensions or themes with multi-view galleries). See `references/visual-presets.md`.

## Above-the-Fold Formula (Lines 1–45)

1. **Host-Context Header:** Compact icon (`45–128px`) + H1 + 1-line pitch **explicitly naming the host app** (*"Task management for Obsidian"*, *"Browser extension that simplifies GitHub"*, *"Plugin manager for Neovim"*), inline nav (`Install · Configure · Docs`), and `0–5` store/release badges.
2. **Immediate Visual Delta Proof** (pick the format matching the plugin type):
   - **Themes / Modes:** **2×2 HTML `<table>` grid** showing variants side-by-side (`tokyonight.nvim`: Moon/Storm/Night/Day; `uBlock`: Basic/Advanced; `clash-verge-rev`: Dark/Light).
   - **Interaction / UI Plugins:** Crisp hero screenshot (`lazy.nvim`), focused workflow GIF (`telescope.nvim`), or 2-column `Highlights` before/after table (`refined-github`).
   - **Query / DSL Plugins:** Paired `code snippet -> rendered screenshot` (`obsidian-dataview`, `obsidian-tasks`).

## Host-Native Installation & Prerequisites

Never make readers guess how to install into their host app:
- **Browser Extensions:** Direct store buttons/table (`Chrome Web Store`, `Firefox Add-ons`, `Edge / Safari`) + explicit browser & Manifest V2/V3 compatibility row (`uBlock` pattern).
- **Editor Plugins (Neovim / VS Code):** State explicit **Requirements** (min Neovim/VS Code version, LuaJIT, Nerd Font, `ripgrep`/`fd`) → copy-paste plugin-manager block (`lazy.nvim` spec or `code --install-extension`) → verification command (`:checkhealth <plugin>`).
- **PKM / Launcher Plugins (Obsidian / Raycast):** Numbered 3-step in-app community browser instructions (`Settings -> Community plugins -> Browse -> Install`).

## Canonical H2 Sequence & `<details>` Disclosure Rule

1. **`## Installation`** (incl. Requirements + verification check).
2. **`## Features` / `## Highlights`** (visual delta pairs or concise query examples).
3. **`## Usage` & `## Configuration`** (minimal `setup{}` block + keybindings).
4. **`## Supported Plugins / Themes / Reference`** — **Hard `<details>` rule:** Follow `tokyonight.nvim` (7 `<details>`) and `catppuccin` (41 `<details>`). Never dump a 50-row supported-plugin list, full default config blob, or color palette inline — wrap every catalog in `<details><summary>...</summary>` with blank lines inside.
5. **`## Documentation` & `## Troubleshooting`** (Wiki / Publish / `:help <plugin>`).
6. **`## Contributing`** (`pnpm dev` / build test loop), **`## Sponsors` (`35%`), `## License`**.

## Plugin-Specific Anti-Patterns

- **Omitting the host app:** Failing to name the host platform (`Neovim`, `Obsidian`, `Chrome`, `VS Code`) in the H1/tagline and GitHub `About`.
- **Hidden prerequisites:** Omitting required binary dependencies (`rg`, `fd`, Node version, Nerd Font) or host version floors causes broken first runs.
- **Uncollapsed reference walls:** Inline 200-line default config JSON/Lua blocks or 40-row palette tables destroy scannability; always fold into `<details>`.

## Structural Skeleton

````markdown
<div align="center">

<img alt="plugin-name icon" src="docs/assets/icon.svg" width="64">

# plugin-name

**`<What it adds/changes>` for `<Host App>` (`>= vX.Y`).**

[Install](#installation) · [Configuration](#configuration) · [Docs](https://docs.example.dev)

</div>

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/assets/before.png" alt="Default host UI" width="100%"><br><sub>Before (default)</sub></td>
    <td align="center" width="50%"><img src="docs/assets/after.png" alt="With plugin-name enabled" width="100%"><br><sub>After (plugin-name)</sub></td>
  </tr>
</table>

## Requirements
- Neovim `>= 0.10` · `ripgrep` on `PATH`

## Installation
```lua
-- lazy.nvim
{ "owner/plugin-name", opts = {} }
```
Verify setup with `:checkhealth plugin-name`.

## Configuration
<details>
<summary>Default options & keybindings</summary>

```lua
require("plugin-name").setup({ /* defaults */ })
```

</details>

## Documentation
## Contributing
## License
````
