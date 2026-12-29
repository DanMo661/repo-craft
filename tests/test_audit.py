#!/usr/bin/env python3
"""Comprehensive unit and reverse-test suite for scripts/audit_readme.py."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_readme as auditor  # noqa: E402


VALID_DARK_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320" role="img">
  <title>DemoTool Dark Hero Banner</title>
  <rect x="0.5" y="0.5" width="1279" height="319" rx="16" fill="#151b23" stroke="#3d444d"/>
  <text x="64" y="160" fill="#f0f6fc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="48">demotool</text>
</svg>
"""

VALID_LIGHT_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 320" width="1280" height="320" role="img">
  <title>DemoTool Light Hero Banner</title>
  <rect x="0.5" y="0.5" width="1279" height="319" rx="16" fill="#f6f8fa" stroke="#d1d9e0"/>
  <text x="64" y="160" fill="#1f2328" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="48">demotool</text>
</svg>
"""

MIT_LICENSE_TEXT = """MIT License

Copyright (c) 2026 Example Author

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction.
"""

APACHE_LICENSE_TEXT = """Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/
"""


def _make_transparent_png(path: Path, ink_rgba: tuple[int, int, int, int], size: tuple[int, int] = (200, 100)) -> None:
    """Generate a transparent RGBA PNG with crisp lines/blocks in ink_rgba (~25% opaque, ~75% transparent)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    # Draw crisp lines & box so ~20-35% of pixels are opaque ink and ~65-80% transparent
    draw.rectangle([20, 20, size[0] - 20, size[1] - 20], outline=ink_rgba, width=6)
    draw.line([(30, size[1] // 2), (size[0] - 30, size[1] // 2)], fill=ink_rgba, width=8)
    im.save(path, format="PNG")


def _make_opaque_png(path: Path, bg_rgb: tuple[int, int, int], ink_rgb: tuple[int, int, int], size: tuple[int, int] = (1280, 640)) -> None:
    """Generate a 100% opaque PNG with solid background and contrasting foreground."""
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", size, bg_rgb)
    draw = ImageDraw.Draw(im)
    draw.rectangle([80, 80, size[0] - 80, size[1] - 80], outline=ink_rgb, width=6)
    im.save(path, format="PNG", optimize=True)


def _rule_ids(report: auditor.AuditReport) -> list[str]:
    return [f.rule_id for f in report.findings]


def _findings_for(report: auditor.AuditReport, rule_id: str) -> list[auditor.Finding]:
    return [f for f in report.findings if f.rule_id == rule_id]


class TestGoldStandardReadmes(unittest.TestCase):
    def test_gold_standard_english_readme_passes_perfectly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "docs" / "assets"
            assets.mkdir(parents=True)
            (assets / "hero-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
            (assets / "hero-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
            (root / "bench").mkdir()
            (root / "bench" / "run.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="demotool architecture header showing CLI pipeline" src="docs/assets/hero-light.svg" width="100%">
</picture>

# demotool

[![CI](https://img.shields.io/badge/ci-passing-brightgreen?style=flat)](https://example.org/ci)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat)](LICENSE)

`demotool` scans Git repositories and emits deterministic JSON reports in 18 ms with 0 runtime dependencies.

[Quick Start](#quick-start) · [Comparison](#comparison) · [Non-Goals](#non-goals)

```bash
demotool check --strict ./README.md
```

## Quick Start

Requires Python 3.10+. Run on any local repository:

```bash
python -B demotool.py README.md
```

## Comparison

`demotool` runs 2x faster than our previous prototype ([benchmark](bench/run.sh)).

| Dimension | demotool | ripgrep | Custom CI Script |
| :--- | :--- | :--- | :--- |
| Primary purpose | Markdown & asset checks | Full-text regex search | Ad-hoc repo rules |
| Scan speed (100k LOC) | 18 ms | **3 ms** (fastest) | ~120 ms |
| Arbitrary regex search | No | **Yes** | Yes |

## Architecture

```mermaid
flowchart LR
    A["README.md"] --> B["Parser"]
    B --> C["Rule Engine"]
    C --> D["JSON Report"]
```

## Non-Goals

- **Hosted SaaS dashboard:** Runs locally as a single script; this is not an enterprise-grade cloud platform.
- **Auto-translation:** Does not invoke external LLM APIs during static verification.

## License

Licensed under the [MIT License](LICENSE).
""",
                encoding="utf-8",
            )

            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="auto")
            self.assertEqual(report.lang, "en")
            self.assertEqual(report.findings, [], f"Unexpected findings: {report.findings}")
            self.assertTrue(report.summary["passed"])
            self.assertEqual(report.summary["score"], 100)

    def test_gold_standard_chinese_readme_passes_perfectly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            assets.mkdir(parents=True)
            (assets / "hero-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
            (assets / "hero-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg">
  <img alt="本地文档检索工具主视觉横幅" src="assets/hero-light.svg" width="100%">
</picture>

# docscan

`docscan` 是基于 SQLite FTS5 的本地 Markdown 检索工具——单文件 4.2 MB、零外部依赖，5 万篇笔记查询耗时低于 12 毫秒。

[快速开始](#快速开始) · [不适用场景](#不适用场景)

```bash
docscan index ./notes
docscan query "SQLite WAL"
```

## 快速开始

需要 Python 3.10 或更高版本。本工具并非一站式知识管理平台，只负责本地纯文本索引与关键词定位。

```bash
python -B docscan.py ./notes
```

## 不适用场景

- **多人实时协同**：仅面向单机本地目录，不提供云端同步或权限系统。
- **二进制多媒体转码**：不处理音视频文件解析。

## 开源协议

本项目遵循 [MIT License](LICENSE)。
""",
                encoding="utf-8",
            )

            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="auto")
            self.assertEqual(report.lang, "zh")
            self.assertEqual(report.findings, [], f"Unexpected findings: {report.findings}")
            self.assertTrue(report.summary["passed"])
            self.assertEqual(report.summary["score"], 100)


class TestVisualAndDarkLightRules(unittest.TestCase):
    def test_rc_vis_001_transparent_black_png_caught_and_picture_or_opaque_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            _make_transparent_png(assets / "dark-ink.png", ink_rgba=(15, 18, 22, 255), size=(900, 260))
            _make_transparent_png(assets / "white-ink.png", ink_rgba=(245, 248, 252, 255), size=(900, 260))
            _make_opaque_png(assets / "opaque-card.png", bg_rgb=(255, 255, 255), ink_rgb=(15, 18, 22), size=(900, 260))

            # 1) Standalone transparent black-text PNG -> MUST fail RC-VIS-001
            readme_bad = root / "README_bad.md"
            readme_bad.write_text(
                "# Tool\n\nCLI tool that audits markdown assets locally.\n\n"
                "![Architecture flow of parser pipeline](assets/dark-ink.png)\n",
                encoding="utf-8",
            )
            rep_bad = auditor.audit_readme(readme_bad, repo_root=root, archetype="cli")
            vis1 = _findings_for(rep_bad, "RC-VIS-001")
            self.assertEqual(len(vis1), 1)
            self.assertEqual(vis1[0].severity, "ERROR")
            self.assertIn("Dark Mode", vis1[0].message)
            self.assertFalse(rep_bad.summary["passed"])

            # 2) Standalone transparent white-text PNG -> MUST fail RC-VIS-001 (Light Mode)
            readme_white = root / "README_white.md"
            readme_white.write_text(
                "# Tool\n\nCLI tool that audits markdown assets locally.\n\n"
                "![White-line diagram of pipeline](assets/white-ink.png)\n",
                encoding="utf-8",
            )
            rep_white = auditor.audit_readme(readme_white, repo_root=root, archetype="cli")
            vis1_w = _findings_for(rep_white, "RC-VIS-001")
            self.assertEqual(len(vis1_w), 1)
            self.assertIn("Light Mode", vis1_w[0].message)

            # 3) Wrapped in <picture> with dark=white-ink & light/fallback=dark-ink -> MUST pass RC-VIS-001
            readme_pic = root / "README_pic.md"
            readme_pic.write_text(
                """# Tool

CLI tool that audits markdown assets locally.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/white-ink.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/dark-ink.png">
  <img alt="Theme-aware architecture diagram" src="assets/dark-ink.png" width="100%">
</picture>
""",
                encoding="utf-8",
            )
            rep_pic = auditor.audit_readme(readme_pic, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_pic, "RC-VIS-001"), [])
            self.assertTrue(rep_pic.summary["passed"])

            # 4) Opaque white-background PNG -> MUST pass RC-VIS-001
            readme_opaque = root / "README_opaque.md"
            readme_opaque.write_text(
                "# Tool\n\nCLI tool that audits markdown assets locally.\n\n"
                "![Opaque card architecture diagram](assets/opaque-card.png)\n",
                encoding="utf-8",
            )
            rep_opaque = auditor.audit_readme(readme_opaque, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_opaque, "RC-VIS-001"), [])
            self.assertTrue(rep_opaque.summary["passed"])

    def test_graceful_degradation_when_pillow_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_transparent_png(root / "arch.png", ink_rgba=(10, 10, 10, 255))
            readme = root / "README.md"
            readme.write_text(
                "# Tool\n\nCLI tool that inspects Markdown files locally.\n\n"
                "![Architecture diagram](arch.png)\n",
                encoding="utf-8",
            )
            with mock.patch.object(auditor, "HAS_PIL", False):
                report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            vis1 = _findings_for(report, "RC-VIS-001")
            self.assertEqual(len(vis1), 1)
            self.assertEqual(vis1[0].severity, "INFO")
            self.assertTrue(report.summary["passed"])

    def test_rc_vis_002_003_004_005(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_opaque_png(root / "d.png", (13, 17, 23), (240, 246, 252), size=(1280, 320))
            _make_opaque_png(root / "l.png", (255, 255, 255), (31, 35, 40), size=(1280, 640))
            _make_opaque_png(root / "small.png", (255, 255, 255), (31, 35, 40), size=(500, 200))

            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool for repository checks.

![Low-res hero banner](small.png)

![Legacy dark asset](d.png#gh-dark-mode-only)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="d.png">
  <img alt="Mismatched ratio asset" src="l.png">
</picture>
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            ids = set(_rule_ids(report))
            self.assertIn("RC-VIS-002", ids)
            self.assertIn("RC-VIS-003", ids)
            self.assertIn("RC-VIS-004", ids)
            self.assertIn("RC-VIS-005", ids)

    def test_rc_vis_006_social_preview_pass_and_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text("# Tool\n\nSimple CLI utility.\n\n```bash\ntool run\n```\n", encoding="utf-8")

            good_sp = root / "social-good.png"
            _make_opaque_png(good_sp, (21, 27, 35), (68, 147, 248), size=(1280, 640))
            rep_good = auditor.audit_readme(readme, repo_root=root, social_preview_path=good_sp)
            self.assertEqual(_findings_for(rep_good, "RC-VIS-006"), [])
            self.assertTrue(rep_good.summary["passed"])

            wrong_size_sp = root / "social-small.png"
            _make_opaque_png(wrong_size_sp, (21, 27, 35), (68, 147, 248), size=(800, 400))
            rep_size = auditor.audit_readme(readme, repo_root=root, social_preview_path=wrong_size_sp)
            self.assertTrue(_findings_for(rep_size, "RC-VIS-006"))
            self.assertFalse(rep_size.summary["passed"])

            transparent_sp = root / "social-alpha.png"
            _make_transparent_png(transparent_sp, ink_rgba=(240, 246, 252, 255), size=(1280, 640))
            rep_alpha = auditor.audit_readme(readme, repo_root=root, social_preview_path=transparent_sp)
            self.assertTrue(_findings_for(rep_alpha, "RC-VIS-006"))
            self.assertFalse(rep_alpha.summary["passed"])


class TestSvgRules(unittest.TestCase):
    def test_rc_svg_001_inline_svg_caught_and_code_block_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool description.

<svg width="100" height="40"><rect width="100" height="40"/></svg>

```html
<svg width="100" height="40"><rect width="100" height="40"/></svg>
```
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg1 = _findings_for(report, "RC-SVG-001")
            self.assertEqual(len(svg1), 1)
            self.assertEqual(svg1[0].line, 5)

    def test_rc_svg_002_003_004_005(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_svg = root / "bad.svg"
            bad_svg.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200">
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter');
    @keyframes spin { from { opacity: 0; } to { opacity: 1; } }
  </style>
  <foreignObject width="100" height="50"><div>Hi</div></foreignObject>
  <text font-family="Inter" onclick="alert(1)">Hello</text>
  <animate attributeName="opacity" from="0" to="1" dur="1s"/>
</svg>
""",
                encoding="utf-8",
            )
            readme = root / "README.md"
            readme.write_text(
                "# Tool\n\nCLI tool description.\n\n![System pipeline visual](bad.svg)\n",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            ids = set(_rule_ids(report))
            self.assertIn("RC-SVG-002", ids)  # foreignObject + onclick
            self.assertIn("RC-SVG-003", ids)  # @import + Inter without fallback
            self.assertIn("RC-SVG-004", ids)  # missing viewBox + missing <title>
            self.assertIn("RC-SVG-005", ids)  # animate + @keyframes


class TestGfmRules(unittest.TestCase):
    def test_rc_gfm_001_stripped_html_and_shields_style_query_no_false_positive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

<style>.x { color: red; }</style>
<p style="color:red" class="hero">Summary paragraph for the CLI tool.</p>
<a href="https://example.org" target="_blank">Docs</a>

<img alt="Build status" src="https://img.shields.io/badge/build-passing-green?style=flat">
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm1 = _findings_for(report, "RC-GFM-001")
            lines = [f.line for f in gfm1]
            self.assertIn(3, lines)  # <style>
            self.assertIn(4, lines)  # style= and class=
            self.assertIn(5, lines)  # target="_blank"
            self.assertNotIn(7, lines)  # ?style=flat inside src URL must NOT false-positive!

    def test_rc_gfm_002_video_local_vs_user_attachments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "demo.mp4").write_bytes(b"0000")
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool summary.

<video src="./demo.mp4" controls></video>
<video src="https://github.com/user-attachments/assets/12345678-1234-1234-1234-1234567890ab" controls></video>
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm2 = _findings_for(report, "RC-GFM-002")
            self.assertEqual(len(gfm2), 1)
            self.assertEqual(gfm2[0].line, 5)

    def test_rc_gfm_003_blank_line_trap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool summary.

<details>
<summary>Quick Start</summary>
**Install** with `pip install tool`.
</details>

<details>
<summary>Proper Folding</summary>

**Install** with `pip install tool`.

</details>
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm3 = _findings_for(report, "RC-GFM-003")
            self.assertEqual(len(gfm3), 1)
            self.assertEqual(gfm3[0].line, 7)

    def test_rc_gfm_004_alerts_nested_invalid_consecutive_excess(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool summary.

- Item
  > [!NOTE]
  > Nested inside list

> [!DANGER]
> Invalid tag

> [!NOTE]
> First valid

> [!TIP]
> Stacked right after first

Body text separating alerts.

> [!IMPORTANT]
> Third valid

Body text.

> [!WARNING]
> Fourth alert exceeds budget
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm4 = _findings_for(report, "RC-GFM-004")
            self.assertTrue(any(f.severity == "ERROR" and "indented or nested" in f.message for f in gfm4))
            self.assertTrue(any(f.severity == "ERROR" and "Unrecognized" in f.message for f in gfm4))
            self.assertTrue(any(f.severity == "WARN" and "Consecutive" in f.message for f in gfm4))
            self.assertTrue(any(f.severity == "WARN" and "Too many" in f.message for f in gfm4))

    def test_rc_gfm_005_dual_dollar_currency_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                r"""# Tool

Hosting costs $10/mo on small tier vs $50/mo on large tier.

Properly escaped costs \$10/mo vs \$50/mo and uses `$HOME` and `$PATH`.
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm5 = _findings_for(report, "RC-GFM-005")
            self.assertEqual(len(gfm5), 1)
            self.assertEqual(gfm5[0].line, 3)

    def test_rc_gfm_006_mermaid_theme_fill_and_node_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            edges = "\n".join(f"    N{i} --> N{i + 1}" for i in range(1, 21))
            readme = root / "README.md"
            readme.write_text(
                f"""# Tool

CLI tool summary.

```mermaid
%%{{init: {{'theme': 'dark'}}}}%%
flowchart LR
{edges}
    classDef bad fill:#eef2ff,stroke:#333;
```
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            gfm6 = _findings_for(report, "RC-GFM-006")
            self.assertTrue(any("hardcodes a theme" in f.message for f in gfm6))
            self.assertTrue(any("fill:" in f.message for f in gfm6))
            self.assertTrue(any("nodes (> 18)" in f.message for f in gfm6))


class TestLinksAndLayoutRules(unittest.TestCase):
    def test_rc_lnk_001_case_sensitive_on_windows_and_002_003_004(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            _make_opaque_png(root / "assets" / "logo.png", (255, 255, 255), (20, 20, 20), size=(900, 240))

            readme = root / "README.md"
            readme.write_text(
                r"""# Tool

Summary of the CLI tool.

![Case mismatch logo](Assets/Logo.png)
![Exact case logo](assets/logo.png)
![Ephemeral host image](https://cdn.discordapp.com/attachments/1/2/pic.png)

Jump to [Usage](#usage), [Second Usage](#usage-1), [快速开始](#快速开始), [Custom](#my-id), or [Broken](#missing-anchor).

Local leak: C:\Users\me\secret\config.json

## Usage

First usage block.

## Usage

Second usage block.

## 快速开始

<a id="my-id"></a>
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lnk1 = _findings_for(report, "RC-LNK-001")
            self.assertEqual(len(lnk1), 1)
            self.assertIn("Case-mismatched", lnk1[0].message)
            self.assertEqual(lnk1[0].line, 5)

            lnk2 = _findings_for(report, "RC-LNK-002")
            self.assertEqual(len(lnk2), 1)
            self.assertIn("#missing-anchor", lnk2[0].message)

            lnk3 = _findings_for(report, "RC-LNK-003")
            self.assertEqual(len(lnk3), 1)
            self.assertIn(r"C:\Users\me", lnk3[0].message)

            lnk4 = _findings_for(report, "RC-LNK-004")
            self.assertEqual(len(lnk4), 1)
            self.assertIn("cdn.discordapp.com", lnk4[0].message)

    def test_rc_lay_001_002_003_004_006_and_app_archetype(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_opaque_png(root / "demo.png", (255, 255, 255), (20, 20, 20), size=(900, 450))

            # App archetype without visual in top 45 lines -> RC-LAY-002 WARN
            app_readme = root / "README_app.md"
            app_readme.write_text(
                """# MyDesktopApp

Desktop note editor backed by plain Markdown files on disk.

```bash
npm run dev
```

## Details

More lines to cross threshold.
Line 12.
""",
                encoding="utf-8",
            )
            rep_app = auditor.audit_readme(app_readme, repo_root=root, archetype="app")
            lay2_app = _findings_for(rep_app, "RC-LAY-002")
            self.assertEqual(len(lay2_app), 1)
            self.assertIn("App archetype", lay2_app[0].message)

            rep_cli = auditor.audit_readme(app_readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_cli, "RC-LAY-002"), [])

            # Layout bloat, mixed badge styles, vanity badge, heading skip, wide table, generic alt
            badges = "\n".join(
                f"![b{i}](https://img.shields.io/badge/k{i}-v{i}-blue?style={'flat' if i % 2 == 0 else 'for-the-badge'})"
                for i in range(11)
            )
            messy = root / "README_messy.md"
            messy.write_text(
                f"""# First H1

{badges}
![Made with Love](https://img.shields.io/badge/Made_with-Love-red?style=flat)

Description of a desktop utility.

![screenshot](demo.png)

# Second H1

#### Skipped Heading

| C1 | C2 | C3 | C4 | C5 | C6 | C7 |
| --- | --- | --- | --- | --- | --- | --- |
| a | b | c | d | e | f | {"x" * 65} |
""",
                encoding="utf-8",
            )
            rep_messy = auditor.audit_readme(messy, repo_root=root, archetype="cli")
            ids = set(_rule_ids(rep_messy))
            self.assertIn("RC-LAY-001", ids)
            self.assertIn("RC-LAY-003", ids)
            self.assertIn("RC-LAY-004", ids)
            self.assertIn("RC-LAY-006", ids)
            # > 10 badges -> ERROR
            self.assertTrue(any(f.severity == "ERROR" for f in _findings_for(rep_messy, "RC-LAY-001")))

    def test_rc_lay_005_oversized_binary_and_st_t2_readme_bloat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # > 2 MB fake PNG (raw bytes for size test) & > 2 MB fake MP4
            big_img = root / "big.gif"
            big_img.write_bytes(b"GIF89a" + b"\x00" * (2 * 1024 * 1024 + 1024))
            big_vid = root / "demo.mp4"
            big_vid.write_bytes(b"\x00" * (2 * 1024 * 1024 + 1024))

            body = "\n".join(f"Line {i} documenting deterministic behavior." for i in range(1, 515))
            readme = root / "README.md"
            readme.write_text(
                f"# BigRepo\n\nCLI summary paragraph.\n\n"
                f"![Demo recording of CLI output](big.gif)\n"
                f"[Raw recording](demo.mp4)\n\n{body}\n",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lay5 = _findings_for(report, "RC-LAY-005")
            self.assertTrue(any(f.severity == "WARN" and "big.gif" in f.file for f in lay5))
            self.assertTrue(any(f.severity == "ERROR" and "demo.mp4" in f.file for f in lay5))
            self.assertTrue(_findings_for(report, "ST-T2-README-BLOAT"))

            # Adding <details> clears ST-T2-README-BLOAT
            readme.write_text(
                f"# BigRepo\n\nCLI summary paragraph.\n\n<details>\n<summary>Reference</summary>\n\n{body}\n\n</details>\n",
                encoding="utf-8",
            )
            rep_folded = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_folded, "ST-T2-README-BLOAT"), [])


class TestAntiSlopAndFalsePositives(unittest.TestCase):
    def test_en_and_zh_tier1_slop_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# SlopTool

A blazingly fast tool to unleash your workflow and seamlessly elevate your stack.
It is a cutting-edge comprehensive solution and a game-changer.
Let's dive right in, whether you're a beginner or a senior engineer.

打造一站式开发工具，全面赋能工作流，实现无缝衔接。
这款强大而优雅的组件应运而生，随着大模型的不断发展而迭代。
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="auto")
            ids = set(_rule_ids(report))
            for expected in (
                "EN-T1-SPEED",
                "EN-T1-POWER",
                "EN-T1-HARNESS",
                "EN-T1-SEAMLESS",
                "EN-T1-ELEVATE",
                "EN-T1-CUTTING",
                "EN-T1-SOLUTION",
                "EN-T1-DIVE",
                "EN-T1-WHETHER",
                "ZH-T1-ALLINONE",
                "ZH-T1-EMPOWER",
                "ZH-T1-SEAMLESS",
                "ZH-T1-ELEGANT",
                "ZH-T1-GRAND",
                "ZH-T1-OPENER",
            ):
                self.assertIn(expected, ids, f"Missing expected rule {expected}")

    def test_false_positive_discipline_code_negation_and_ignore_pragma(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# HonestTool

This is a single-file parser; it is not an enterprise-grade cluster and not enterprise-grade middleware.
本工具并非一站式平台，也不是什么开箱即用的极致体验。

Use `blazingly fast` and `seamlessly` inside inline code spans without triggering errors.

<!-- repo-craft:ignore EN-T1-SPEED (quoting a benchmark name) -->
Quoted legacy slogan: blazingly fast runner.

```markdown
A blazingly fast, seamlessly cutting-edge tool to unleash everything!
打造一站式全面赋能平台，应运而生。
```

~~~text
Another fenced block with blazingly fast and 一站式.
~~~
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="auto")
            tier1 = [f for f in report.findings if f.rule_id.startswith(("EN-T1-", "ZH-T1-"))]
            self.assertEqual(tier1, [], f"False-positive Tier-1 findings: {tier1}")
            self.assertTrue(report.summary["passed"])

    def test_tier2_structural_tells_and_metric_proximity_exemption(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# SlopStruct

A lightweight tool that works out of the box.
It is not just a linter — it's a companion. It is more than just a script — it's a framework.
First point — second point — third point — fourth point — fifth point.

## ✨ Features

- 🚀 **Modular Architecture**: Clean layout.
- 🧩 **Clean Code**: Easy to read.
- ⚡ **Speed**: Runs quickly.
- 🛡️ **Safety**: Safe defaults.

## 📦 Installation

Run it.

## 🚀 Usage

Use it.

## 🗺️ Roadmap

- [ ] Add more features

## Why SlopStruct

Because it is good.

Made with ❤️
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="en")
            ids = set(_rule_ids(report))
            for expected in (
                "ST-T2-EMOJI-BULLETS",
                "ST-T2-HEADING-EMOJIS",
                "ST-T2-FOLDER-PARAPHRASE",
                "ST-T2-FAKE-WHY",
                "ST-T2-TEMPLATE-ROT",
                "ST-T2-VAGUE-ADJECTIVES",
                "ST-T2-ANTITHESIS",
                "ST-T2-EMDASH-SPAM",
            ):
                self.assertIn(expected, ids, f"Missing expected Tier-2 rule {expected}")

            # Verify metric-proximity exemption prevents ST-T2-VAGUE-ADJECTIVES
            readme_metric = root / "README_metric.md"
            readme_metric.write_text(
                """# MetricTool

A lightweight CLI (3.8 MB binary, 0 runtime deps) that stays fast at 14 ms per scan.

```bash
metrictool check
```
""",
                encoding="utf-8",
            )
            rep_metric = auditor.audit_readme(readme_metric, repo_root=root, archetype="cli", lang="en")
            self.assertEqual(_findings_for(rep_metric, "ST-T2-VAGUE-ADJECTIVES"), [])

    def test_tier3_rigged_table_unbacked_bench_and_license_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text(APACHE_LICENSE_TEXT, encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """# HypeTool

HypeTool is 10x faster than legacy parsers.

```bash
hypetool run
```

## Comparison

| Feature | HypeTool | ripgrep | grep |
| :--- | :---: | :---: | :---: |
| Speed | ✅ | ❌ | ❌ |
| Indexing | ✅ | ❌ | ❌ |
| Filtering | ✅ | ❌ | ❌ |
| Alerts | ✅ | ❌ | ❌ |

## License

MIT License
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            ids = set(_rule_ids(report))
            self.assertIn("TD-T3-UNBACKED-BENCH", ids)
            self.assertIn("TD-T3-RIGGED-TABLE", ids)
            self.assertIn("TD-T3-LICENSE-MISMATCH", ids)
            self.assertFalse(report.summary["passed"])

            # Now back the 10x claim with a benchmark table within +-15 lines & fix license + table
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
            readme_ok = root / "README_ok.md"
            readme_ok.write_text(
                """# HonestBench

HonestBench is 10x faster than the legacy Python script on 100k JSON lines.

| Tool | 100k JSON lines | Memory |
| :--- | ---: | ---: |
| HonestBench | 18 ms | 12 MB |
| Legacy script | 185 ms | 94 MB |

## License

Licensed under the MIT License.
""",
                encoding="utf-8",
            )
            rep_ok = auditor.audit_readme(readme_ok, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_ok, "TD-T3-UNBACKED-BENCH"), [])
            self.assertEqual(_findings_for(rep_ok, "TD-T3-RIGGED-TABLE"), [])
            self.assertEqual(_findings_for(rep_ok, "TD-T3-LICENSE-MISMATCH"), [])
            self.assertTrue(rep_ok.summary["passed"])

            # Missing LICENSE file when README claims MIT -> TD-T3-LICENSE-MISMATCH
            (root / "LICENSE").unlink()
            rep_missing_lic = auditor.audit_readme(readme_ok, repo_root=root, archetype="cli")
            lic_findings = _findings_for(rep_missing_lic, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_findings), 1)
            self.assertIn("no LICENSE file exists", lic_findings[0].message)


class TestCliIntegration(unittest.TestCase):
    def test_cli_json_text_and_strict_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# CliDemo

Deterministic static checker for local documentation.

```bash
clidemo README.md
```

#### Skipped Heading Level
""",
                encoding="utf-8",
            )
            script = str(SCRIPTS_DIR / "audit_readme.py")

            # Normal mode: 1 WARN (RC-LAY-003), 0 ERROR, score 95 -> exit 0
            res_json = subprocess.run(
                [sys.executable, "-B", script, str(readme), "--format", "json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_json.returncode, 0, res_json.stderr + res_json.stdout)
            payload = json.loads(res_json.stdout)
            self.assertEqual(payload["summary"]["errors"], 0)
            self.assertEqual(payload["summary"]["warnings"], 1)
            self.assertTrue(payload["summary"]["passed"])
            self.assertIn("metrics", payload)
            self.assertEqual(payload["findings"][0]["rule_id"], "RC-LAY-003")

            # Strict mode: 1 WARN -> exit 1
            res_strict = subprocess.run(
                [sys.executable, "-B", script, str(readme), "--strict", "--format", "text"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_strict.returncode, 1)
            self.assertIn("[RC-LAY-003]", res_strict.stdout)
            self.assertIn("Scorecard: FAIL", res_strict.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
