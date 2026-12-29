# Archetype: Hardware / Embedded Firmware / IoT / Robotics

Hardware repositories serve two distinct personas — **makers flashing binaries** and **C/C++ firmware engineers**. Split their navigation inside the top 20 lines, state board compatibility and physical safety upfront, and choose intentionally between Router Mode and Ecosystem Hub Mode.

## Empirical Targets (n = 12 Breakout Hardware Repos)

| Dimension | Target Range | Benchmark Evidence |
| :--- | :--- | :--- |
| **Length (Bimodal)** | **Router:** `50–200` words (`15–40` lines)<br>**Hub:** `650–1,700` words (`120–220` lines) | `41.7%` ultra-thin routers (`esphome`, `klipper`, `zmk`, `meshtastic`, `qmk`) · `58.3%` ecosystem hubs (`PX4`, `Tasmota`, `Marlin`, `flipperzero`, `betaflight`) |
| **Badges** | `3–7` (Release, CI, OpenSSF, Discord, License) | Median `4` (`25%` use `0`, e.g. `flipperzero-firmware`) |
| **Repo Metadata** | Desc `50–90` chars · `8–15` topics | Median `62.5c` · `9` topics · **`100%` external docs** · `75%` homepage |
| **Theme Adaptation** | **Strongly recommend `<picture>`** | **`41.7%` theme-adapted** (highest in Group 2: `25%` `<picture>`, `16.7%` legacy fragment — always use `<picture>` on new repos) |
| **Tables, Code & License** | `0–2` tables · `1–4` build/flash blocks · `0` Mermaid | `0%` Mermaid · `100%` SPDX license (`58%` GPL-2/3, `25%` BSD/MIT/Apache) |

- **Recommended Presets:** Primary `editorial-docs` (Ecosystem Hub); Fallback `minimal-mono` (Docs Router). See `references/visual-presets.md`.

## Mode Selection: Router vs. Ecosystem Hub

- **Variant A — Minimal Docs Router (`15–40` lines, `esphome`/`meshtastic`/`qmk`):** Use when a dedicated web portal already hosts the web flasher, board selector, and wiring guides. Ship `<picture>` logo + `3–6` badges + 1–2 sentence hardware/MCU identity + horizontal hub links (`Docs · Web Flasher · Discussions · Issues`) + optional foundation/sponsor footer.
- **Variant B — Full Ecosystem Hub (`120–220` lines, `PX4`/`flipperzero`/`Tasmota`/`Marlin`/`betaflight`):** Use when visitors land on GitHub to verify **MCU/board support**, **build/flash**, or **triage hardware vs. firmware issues**.

## Essential Sections (Ecosystem Hub)

1. **Theme-Aware Banner + User vs. Developer Split (Lines 1–20):** Separate **End-User Docs & Web Flasher** from **Developer / Doxygen / Build Docs** immediately below the pitch (`flipperzero`, `PX4`, `Tasmota`).
2. **Supported Hardware / Platform Matrix:** Concise visual airframe/device row (`PX4` 4-col SVG grid) or structured MCU × Board × Flash/RAM footprint table (`Marlin`, `Tasmota`, `MicroPython` support tiers).
3. **Dual-Track Install, Build & Flash:**
   - **Non-coders / Makers:** Browser WebInstaller or companion PWA (`Tasmota WebInstaller`, `Betaflight App`) + Releases link.
   - **Firmware Engineers:** 1-command **Docker SITL / `.devcontainer`** or reproducible build tool (`docker run ... px4io/px4-sitl:latest`, `./fbt flash_usb`) to eliminate local toolchain pain.
4. **Mandatory Safety, Bricking & Ownership Disclaimers:**
   - **Electrical / Physical Safety (`> [!CAUTION]`):** Required for mains-voltage IoT, lithium chargers, motors, drones, or laser/CNC firmware (`Tasmota` mains electrocution warning).
   - **Branch Stability & Recovery (`> [!WARNING]`):** Flag dev/bugfix branches (*"Not for production use"*, `Marlin`) and link hardware recovery / **un-bricking** instructions (`flipperzero`).
   - **Hardware vs. Firmware Ownership:** State issue scope plainly (`betaflight`: *"We fix `<Firmware>`. Manufacturers support their hardware. Builders own their assemblies."*).
5. **Repo Directory Map (`8–10` lines):** Map `targets/`, `drivers/`, `ports/`, `boards/`, and `docs/` so C/C++ contributors navigate immediately (`flipperzero`, `micropython`).
6. **Community, Academic Citation & License:** Weekly dev call / Discord, optional BibTeX + Zenodo DOI (`PX4`), and explicit GPL/BSD obligations for commercial board vendors.

## Hardware-Specific Anti-Patterns

- Mixing end-user flashing guides with cross-compiler toolchain setup in the same linear wall.
- Using `#gh-dark-mode-only` or transparent black-text schematics without `<picture>` dark/light pairs.
- Omitting mains/mechanical safety warnings, un-bricking recovery steps, or supported MCU families.

## Structural Skeleton (Ecosystem Hub)

````markdown
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="firmware-name — open-source embedded firmware" src="docs/assets/banner-light.svg" width="880">
</picture>

**Open-source `<target domain>` firmware for `<MCU families, e.g. ESP32-S3 / STM32H7>`.**

[![Release](...)][rel] [![CI](...)][ci] [![License](...)][lic]

**Users:** [Web Flasher](https://flash.example.org) · [User Docs](https://docs.example.org) | **Developers:** [Build Guide](#build--flash) · [API / Doxygen](https://docs.example.org/dev)

</div>

> [!CAUTION]
> Disconnect mains power / remove propellers before flashing or probing hardware. See [Safety & Un-bricking](https://docs.example.org/recovery).

## Supported Hardware
| Family | Example Boards | Min Flash / RAM | Status |
| :--- | :--- | :--- | :--- |
| STM32H7 | Board-A, Board-B | 1 MB / 512 KB | Tier 1 (CI) |
| ESP32-S3 | DevKitC-1 | 4 MB / 512 KB | Tier 1 (CI) |

## Build & Flash
```bash
# Reproducible devcontainer / Docker SITL
docker run --rm -it ghcr.io/owner/firmware-sim:latest

# Build and flash over USB
./scripts/build.sh --target board-a --flash-usb
```

## Repository Map
- `targets/` — Board definitions, pin maps, and linker scripts
- `drivers/` — Sensor, bus (SPI/I2C/CAN), and radio drivers
- `core/` — Scheduler, telemetry, and state machine

## Support Scope & Contributing
We maintain `<firmware-name>` firmware. Board manufacturers support hardware defects; builders own custom wiring and assemblies.

## License
````
