#!/usr/bin/env python3
"""Comprehensive unit and reverse-test suite for scripts/audit_readme.py."""

from __future__ import annotations

import json
import os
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
            root = Path(tmp) / "repo"
            root.mkdir()
            readme = root / "README.md"
            readme.write_text("# Tool\n\nSimple CLI utility.\n\n```bash\ntool run\n```\n", encoding="utf-8")

            good_sp = root / "social-good.png"
            _make_opaque_png(good_sp, (21, 27, 35), (68, 147, 248), size=(1280, 640))
            rep_good = auditor.audit_readme(readme, repo_root=root, social_preview_path=good_sp)
            self.assertEqual(_findings_for(rep_good, "RC-VIS-006"), [])
            self.assertTrue(rep_good.summary["passed"])

            missing_sp = root / "assets" / "missing-social.png"
            rep_missing = auditor.audit_readme(readme, repo_root=root, social_preview_path=missing_sp)
            vis6_missing = _findings_for(rep_missing, "RC-VIS-006")
            self.assertEqual(len(vis6_missing), 1)
            self.assertEqual(vis6_missing[0].severity, "ERROR")
            self.assertIn("not found", vis6_missing[0].message)
            self.assertIn("assets/social-preview.png", vis6_missing[0].fix_hint)
            self.assertNotIn("docs/assets/social-preview.png", vis6_missing[0].fix_hint)
            self.assertFalse(rep_missing.summary["passed"])

            wrong_ext_sp = root / "social-bad.webp"
            im_webp = Image.new("RGB", (1280, 640), (21, 27, 35))
            im_webp.save(wrong_ext_sp, format="WEBP")
            rep_ext = auditor.audit_readme(readme, repo_root=root, social_preview_path=wrong_ext_sp)
            vis6_ext = _findings_for(rep_ext, "RC-VIS-006")
            self.assertEqual(len(vis6_ext), 2)
            self.assertTrue(all(f.severity == "ERROR" for f in vis6_ext))
            self.assertTrue(any("PNG or JPG" in f.message for f in vis6_ext))
            self.assertTrue(any("format must be PNG or JPEG" in f.message for f in vis6_ext))

            wrong_size_sp = root / "social-small.png"
            _make_opaque_png(wrong_size_sp, (21, 27, 35), (68, 147, 248), size=(800, 400))
            rep_size = auditor.audit_readme(readme, repo_root=root, social_preview_path=wrong_size_sp)
            vis6_size = _findings_for(rep_size, "RC-VIS-006")
            self.assertEqual(len(vis6_size), 1)
            self.assertEqual(vis6_size[0].severity, "ERROR")
            self.assertIn("1280x640", vis6_size[0].message)
            self.assertFalse(rep_size.summary["passed"])

            transparent_sp = root / "social-alpha.png"
            _make_transparent_png(transparent_sp, ink_rgba=(240, 246, 252, 255), size=(1280, 640))
            rep_alpha = auditor.audit_readme(readme, repo_root=root, social_preview_path=transparent_sp)
            vis6_alpha = _findings_for(rep_alpha, "RC-VIS-006")
            self.assertEqual(len(vis6_alpha), 1)
            self.assertEqual(vis6_alpha[0].severity, "ERROR")
            self.assertIn("transparent pixels", vis6_alpha[0].message)
            self.assertFalse(rep_alpha.summary["passed"])

            oversize_sp = root / "social-huge.png"
            oversize_im = Image.frombytes("RGB", (1280, 640), os.urandom(1280 * 640 * 3))
            oversize_im.save(oversize_sp, format="PNG", compress_level=0)
            self.assertGreaterEqual(oversize_sp.stat().st_size, 1_048_576)
            rep_big = auditor.audit_readme(readme, repo_root=root, social_preview_path=oversize_sp)
            vis6_big = _findings_for(rep_big, "RC-VIS-006")
            self.assertEqual(len(vis6_big), 1)
            self.assertEqual(vis6_big[0].severity, "ERROR")
            self.assertIn("strictly < 1 MB", vis6_big[0].message)

            ext_dir = Path(tmp) / "external_secret_dir"
            ext_dir.mkdir()
            corrupt_sp = ext_dir / "corrupt-social.png"
            corrupt_sp.write_bytes(b"not-a-valid-png")
            rep_corrupt = auditor.audit_readme(readme, repo_root=root, social_preview_path=corrupt_sp)
            vis6_corrupt = _findings_for(rep_corrupt, "RC-VIS-006")
            self.assertEqual(len(vis6_corrupt), 1)
            self.assertEqual(vis6_corrupt[0].severity, "ERROR")
            self.assertIn("Could not decode social preview image", vis6_corrupt[0].message)
            self.assertEqual(vis6_corrupt[0].file, "corrupt-social.png")
            self.assertNotIn("external_secret_dir", vis6_corrupt[0].message)
            self.assertNotIn(str(ext_dir), vis6_corrupt[0].message)

    def test_rc_vis_006_directory_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            sp_dir = root / "assets"
            sp_dir.mkdir()
            readme = root / "README.md"
            readme.write_text("# Tool\n\nSimple CLI utility.\n\n```bash\ntool run\n```\n", encoding="utf-8")

            report = auditor.audit_readme(readme, repo_root=root, social_preview_path=sp_dir)
            vis6 = _findings_for(report, "RC-VIS-006")
            self.assertEqual(len(vis6), 1)
            self.assertEqual(vis6[0].severity, "ERROR")
            self.assertEqual(vis6[0].file, "assets")
            self.assertIn("is a directory, not an image file", vis6[0].message)
            self.assertFalse(report.summary["passed"])

            ext_sp_dir = Path(tmp) / "outside_preview_dir"
            ext_sp_dir.mkdir()
            script = str(SCRIPTS_DIR / "audit_readme.py")
            res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    script,
                    str(readme),
                    "--repo-root",
                    str(root),
                    "--check-social-preview",
                    str(ext_sp_dir),
                    "--format",
                    "json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            vis6_cli = [f for f in payload["findings"] if f["rule_id"] == "RC-VIS-006"]
            self.assertEqual(len(vis6_cli), 1)
            self.assertEqual(vis6_cli[0]["severity"], "ERROR")
            self.assertEqual(vis6_cli[0]["file"], "outside_preview_dir")
            self.assertIn("is a directory, not an image file: outside_preview_dir.", vis6_cli[0]["message"])
            self.assertNotIn(tmp.replace("\\", "/"), res.stdout)
            self.assertNotIn(str(Path(tmp)), res.stdout)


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

    def test_rc_svg_002_active_content_and_malformed_xml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active_svg = root / "active.svg"
            active_svg.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">
  <title>Active SVG</title>
  <script>alert(1)</script>
  <foreignObject width="100" height="50"><div>Hi</div></foreignObject>
  <text onclick="alert(1)">Hello</text>
</svg>
""",
                encoding="utf-8",
            )
            readme = root / "README.md"
            readme.write_text(
                "# Tool\n\nCLI tool description.\n\n![System pipeline visual](active.svg)\n",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg2 = _findings_for(report, "RC-SVG-002")
            self.assertEqual(len(svg2), 1)
            self.assertEqual(svg2[0].severity, "ERROR")
            self.assertIn("<foreignobject>", svg2[0].message)
            self.assertIn("<script>", svg2[0].message)
            self.assertIn("event attribute 'onclick'", svg2[0].message)

            bad_xml = root / "broken.svg"
            bad_xml.write_text("<svg><rect></svg>", encoding="utf-8")
            readme.write_text(
                "# Tool\n\nCLI tool description.\n\n![Broken SVG visual](broken.svg)\n",
                encoding="utf-8",
            )
            rep_xml = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg2_xml = _findings_for(rep_xml, "RC-SVG-002")
            self.assertEqual(len(svg2_xml), 1)
            self.assertEqual(svg2_xml[0].severity, "ERROR")
            self.assertIn("not valid XML", svg2_xml[0].message)

    def test_rc_svg_003_external_imports_and_unbacked_webfonts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            svg_path = root / "webfont.svg"
            svg_path.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">
  <title>Webfont SVG</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter');
  </style>
  <image href="https://example.com/bg.png" width="100" height="100"/>
  <text font-family="Inter">Hello</text>
</svg>
""",
                encoding="utf-8",
            )
            readme = root / "README.md"
            readme.write_text(
                "# Tool\n\nCLI tool description.\n\n![System pipeline visual](webfont.svg)\n",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg3 = _findings_for(report, "RC-SVG-003")
            self.assertEqual(len(svg3), 1)
            self.assertEqual(svg3[0].severity, "ERROR")
            self.assertIn("CSS @import", svg3[0].message)
            self.assertIn("unbacked font-family 'inter'", svg3[0].message)
            self.assertIn("external <image", svg3[0].message)

    def test_rc_svg_004_viewbox_title_and_size_budgets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"

            no_vb = root / "no-viewbox.svg"
            no_vb.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200">
  <title>No ViewBox</title>
  <rect width="800" height="200" fill="#151b23"/>
</svg>
""",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![Visual](no-viewbox.svg)\n", encoding="utf-8")
            rep_vb = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg4_vb = _findings_for(rep_vb, "RC-SVG-004")
            self.assertEqual(len(svg4_vb), 1)
            self.assertEqual(svg4_vb[0].severity, "ERROR")
            self.assertIn("missing a 'viewBox'", svg4_vb[0].message)

            no_title = root / "no-title.svg"
            no_title.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">
  <rect width="800" height="200" fill="#151b23"/>
</svg>
""",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![Visual](no-title.svg)\n", encoding="utf-8")
            rep_title = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg4_title = _findings_for(rep_title, "RC-SVG-004")
            self.assertEqual(len(svg4_title), 1)
            self.assertEqual(svg4_title[0].severity, "WARN")
            self.assertIn("missing a <title>", svg4_title[0].message)

            warn_svg = root / "over50k.svg"
            pad_55k = "<!-- " + ("a" * 56_000) + " -->"
            warn_svg.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">'
                f"<title>Big</title>{pad_55k}<rect width=\"800\" height=\"200\"/></svg>",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![Visual](over50k.svg)\n", encoding="utf-8")
            rep_50k = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg4_50k = _findings_for(rep_50k, "RC-SVG-004")
            self.assertEqual(len(svg4_50k), 1)
            self.assertEqual(svg4_50k[0].severity, "WARN")
            self.assertIn("exceeds 50 KB", svg4_50k[0].message)

            err_svg = root / "over250k.svg"
            pad_260k = "<!-- " + ("b" * 265_000) + " -->"
            err_svg.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">'
                f"<title>Huge</title>{pad_260k}<rect width=\"800\" height=\"200\"/></svg>",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![Visual](over250k.svg)\n", encoding="utf-8")
            rep_250k = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg4_250k = _findings_for(rep_250k, "RC-SVG-004")
            self.assertEqual(len(svg4_250k), 1)
            self.assertEqual(svg4_250k[0].severity, "ERROR")
            self.assertIn("exceeds 250 KB", svg4_250k[0].message)

    def test_rc_svg_005_smil_and_keyframes_animations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"

            smil_svg = root / "smil.svg"
            smil_svg.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">
  <title>SMIL SVG</title>
  <animate attributeName="opacity" from="0" to="1" dur="1s"/>
</svg>
""",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![SMIL visual](smil.svg)\n", encoding="utf-8")
            rep_smil = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg5_smil = _findings_for(rep_smil, "RC-SVG-005")
            self.assertEqual(len(svg5_smil), 1)
            self.assertEqual(svg5_smil[0].severity, "WARN")
            self.assertIn("SMIL", svg5_smil[0].message)

            kf_svg = root / "keyframes.svg"
            kf_svg.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 200" width="800" height="200">
  <title>Keyframes SVG</title>
  <style>@keyframes spin { from { opacity: 0; } to { opacity: 1; } }</style>
  <rect width="100" height="40"/>
</svg>
""",
                encoding="utf-8",
            )
            readme.write_text("# Tool\n\nCLI tool description.\n\n![Keyframes visual](keyframes.svg)\n", encoding="utf-8")
            rep_kf = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            svg5_kf = _findings_for(rep_kf, "RC-SVG-005")
            self.assertEqual(len(svg5_kf), 1)
            self.assertEqual(svg5_kf[0].severity, "WARN")
            self.assertIn("@keyframes", svg5_kf[0].message)

    def test_local_badge_svg_not_skipped_by_svg_or_alt_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            docs.mkdir()
            hero_badge = docs / "hero-badge.svg"
            hero_badge.write_text(
                """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200">
  <script>alert(1)</script>
  <rect width="800" height="200" fill="#151b23"/>
</svg>
""",
                encoding="utf-8",
            )
            readme = root / "README.md"
            readme.write_text(
                "# Tool\n\nCLI tool description.\n\n![](docs/hero-badge.svg)\n",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(report.metrics["badge_count"], 0)
            svg2 = _findings_for(report, "RC-SVG-002")
            self.assertEqual(len(svg2), 1)
            self.assertEqual(svg2[0].severity, "ERROR")
            svg4 = _findings_for(report, "RC-SVG-004")
            self.assertEqual(len(svg4), 2)
            self.assertTrue(any(f.severity == "ERROR" and "viewBox" in f.message for f in svg4))
            self.assertTrue(any(f.severity == "WARN" and "<title>" in f.message for f in svg4))
            lay6 = _findings_for(report, "RC-LAY-006")
            self.assertEqual(len(lay6), 1)
            self.assertEqual(lay6[0].severity, "WARN")

            # Verify external badge URLs still classify as badges while local paths do not
            self.assertFalse(auditor._is_badge_url("docs/hero-badge.svg"))
            self.assertFalse(auditor._is_badge_url("badge.svg"))
            self.assertTrue(auditor._is_badge_url("https://img.shields.io/badge/ci-ok-green"))
            self.assertTrue(auditor._is_badge_url("https://badgen.net/npm/v/pkg"))
            self.assertTrue(auditor._is_badge_url("https://codecov.io/gh/org/repo/branch/main/graph/badge.svg"))
            self.assertTrue(auditor._is_badge_url("https://coveralls.io/repos/github/o/r/badge.svg"))
            self.assertTrue(auditor._is_badge_url("https://badge.fury.io/py/pkg.svg"))
            self.assertTrue(auditor._is_badge_url("https://repology.org/badge/tiny-repos/pkg.svg"))
            self.assertTrue(auditor._is_badge_url("https://pepy.tech/badge/pkg"))
            self.assertTrue(auditor._is_badge_url("https://deps.rs/repo/github/o/r/status.svg"))
            self.assertTrue(
                auditor._is_badge_url("https://github.com/org/repo/actions/workflows/ci.yml/badge.svg")
            )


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
            self.assertEqual(gfm3[0].severity, "ERROR")
            self.assertEqual(gfm3[0].line, 7)

            # Single-line <details><summary>...</summary> without blank line -> RC-GFM-003 ERROR
            single_line = root / "README_single.md"
            single_line.write_text(
                """# Tool

CLI tool summary.

<details><summary>Quick Start</summary>
**Install** with `pip install tool`.
</details>

<details open><summary>Proper Folding</summary>

**Install** with `pip install tool`.

</details>
""",
                encoding="utf-8",
            )
            rep_single = auditor.audit_readme(single_line, repo_root=root, archetype="cli")
            gfm3_single = _findings_for(rep_single, "RC-GFM-003")
            self.assertEqual(len(gfm3_single), 1)
            self.assertEqual(gfm3_single[0].severity, "ERROR")
            self.assertEqual(gfm3_single[0].line, 6)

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

    def test_rc_lnk_001_backslash_paths_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            docs.mkdir()
            _make_opaque_png(docs / "UPPER.PNG", (255, 255, 255), (20, 20, 20), size=(900, 240))
            (docs / "guide.md").write_text("# Guide\n", encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool description.

![Upper diagram](docs\\UPPER.PNG)
See the [Guide](docs\\guide.md) for details.
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lnk1 = _findings_for(report, "RC-LNK-001")
            self.assertEqual(len(lnk1), 2)
            for f in lnk1:
                self.assertEqual(f.severity, "ERROR")
                self.assertIn("forward slashes '/'", f.message)
                self.assertIn("Windows backslashes", f.message)

    def test_rc_lnk_002_self_file_anchor_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool description.

[Good 1](README.md#quick-start) · [Good 2](./README.md#quick-start)
[Bad 1](README.md#does-not-exist) · [Bad 2](./README.md#also-missing)

## Quick Start

```bash
tool run
```
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lnk2 = _findings_for(report, "RC-LNK-002")
            self.assertEqual(len(lnk2), 2)
            self.assertTrue(all(f.severity == "ERROR" for f in lnk2))
            self.assertTrue(any("README.md#does-not-exist" in f.message for f in lnk2))
            self.assertTrue(any("./README.md#also-missing" in f.message for f in lnk2))

    def test_rc_lnk_002_cross_file_markdown_anchors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "guide.md").write_text(
                """# User Guide

## Install

Run `pip install demo`.

## Install

Duplicate section heading.

<a id="custom-anchor"></a>
<a name="legacy-anchor"></a>

```markdown
## Fake Heading Inside Code
```
""",
                encoding="utf-8",
            )
            src = root / "src"
            src.mkdir()
            (src / "main.py").write_text("print('ok')\n", encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool description.

[ok](docs/guide.md#install) · [dup](docs/guide.md#install-1) · [custom](docs/guide.md#custom-anchor) · [legacy](docs/guide.md#legacy-anchor)
[broken](docs/guide.md#nonexistent-section) · [code-fake](docs/guide.md#fake-heading-inside-code)
[source-line](src/main.py#L1)
""",
                encoding="utf-8",
            )
            orig_parse = auditor.parse_markdown
            with mock.patch.object(auditor, "parse_markdown", wraps=orig_parse) as spy_parse:
                report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
                # Parsed README.md once and docs/guide.md once (cached for all 6 links)
                self.assertEqual(spy_parse.call_count, 2)

            lnk2 = _findings_for(report, "RC-LNK-002")
            self.assertEqual(len(lnk2), 2)
            self.assertTrue(all(f.severity == "ERROR" for f in lnk2))
            self.assertTrue(any("docs/guide.md#nonexistent-section" in f.message for f in lnk2))
            self.assertTrue(any("docs/guide.md#fake-heading-inside-code" in f.message for f in lnk2))
            self.assertFalse(any("docs/guide.md#install" in f.message for f in lnk2))
            self.assertFalse(any("src/main.py#L1" in f.message for f in lnk2))

    def test_rc_lay_001_badge_bloat_wall_mixed_styles_and_vanity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = "# Tool\n\nCLI tool description.\n\n```bash\ntool run\n```\n"

            # 7 badges -> WARN Badge bloat
            b7 = "\n".join(
                f"![b{i}](https://img.shields.io/badge/k{i}-v{i}-blue?style=flat)"
                for i in range(7)
            )
            r7 = root / "README_7.md"
            r7.write_text(f"{b7}\n\n{base}", encoding="utf-8")
            lay1_7 = _findings_for(auditor.audit_readme(r7, repo_root=root, archetype="cli"), "RC-LAY-001")
            self.assertEqual(len(lay1_7), 1)
            self.assertEqual(lay1_7[0].severity, "WARN")
            self.assertIn("Badge bloat: 7", lay1_7[0].message)

            # 11 badges -> ERROR Badge wall overload
            b11 = "\n".join(
                f"![b{i}](https://img.shields.io/badge/k{i}-v{i}-blue?style=flat)"
                for i in range(11)
            )
            r11 = root / "README_11.md"
            r11.write_text(f"{b11}\n\n{base}", encoding="utf-8")
            lay1_11 = _findings_for(auditor.audit_readme(r11, repo_root=root, archetype="cli"), "RC-LAY-001")
            self.assertEqual(len(lay1_11), 1)
            self.assertEqual(lay1_11[0].severity, "ERROR")
            self.assertIn("Badge wall overload: 11", lay1_11[0].message)

            # Mixed styles -> WARN Mixed badge styles
            r_mix = root / "README_mix.md"
            r_mix.write_text(
                "![a](https://img.shields.io/badge/a-1-blue?style=flat)\n"
                "![b](https://img.shields.io/badge/b-2-blue?style=for-the-badge)\n\n"
                + base,
                encoding="utf-8",
            )
            lay1_mix = _findings_for(auditor.audit_readme(r_mix, repo_root=root, archetype="cli"), "RC-LAY-001")
            self.assertEqual(len(lay1_mix), 1)
            self.assertEqual(lay1_mix[0].severity, "WARN")
            self.assertIn("Mixed badge styles", lay1_mix[0].message)

            # Vanity badge -> WARN Vanity badge
            r_vanity = root / "README_vanity.md"
            r_vanity.write_text(
                "![Made with Love](https://img.shields.io/badge/Made_with-Love-red?style=flat)\n\n"
                + base,
                encoding="utf-8",
            )
            lay1_van = _findings_for(auditor.audit_readme(r_vanity, repo_root=root, archetype="cli"), "RC-LAY-001")
            self.assertEqual(len(lay1_van), 1)
            self.assertEqual(lay1_van[0].severity, "WARN")
            self.assertIn("Vanity badge", lay1_van[0].message)

    def test_rc_lay_002_app_archetype_empty_and_short_stubs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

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
            self.assertEqual(lay2_app[0].severity, "WARN")
            self.assertIn("App archetype", lay2_app[0].message)

            rep_cli = auditor.audit_readme(app_readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_cli, "RC-LAY-002"), [])

            # Empty and whitespace-only README -> RC-LAY-002 ERROR
            empty_readme = root / "README_empty.md"
            empty_readme.write_text("", encoding="utf-8")
            rep_empty = auditor.audit_readme(empty_readme, repo_root=root, archetype="cli")
            lay2_empty = _findings_for(rep_empty, "RC-LAY-002")
            self.assertEqual(len(lay2_empty), 1)
            self.assertEqual(lay2_empty[0].severity, "ERROR")
            self.assertIn("README is empty.", lay2_empty[0].message)
            self.assertFalse(rep_empty.summary["passed"])

            ws_readme = root / "README_ws.md"
            ws_readme.write_text("   \n\t\n  \n", encoding="utf-8")
            rep_ws = auditor.audit_readme(ws_readme, repo_root=root, archetype="cli")
            lay2_ws = _findings_for(rep_ws, "RC-LAY-002")
            self.assertEqual(len(lay2_ws), 1)
            self.assertEqual(lay2_ws[0].severity, "ERROR")
            self.assertIn("README is empty.", lay2_ws[0].message)
            self.assertFalse(rep_ws.summary["passed"])

            # Ultra-short non-empty stub (<10 lines) must still trigger RC-LAY-002 WARN (never 100/100)
            stub_readme = root / "README_stub.md"
            stub_readme.write_text("# StubRepo\n", encoding="utf-8")
            rep_stub = auditor.audit_readme(stub_readme, repo_root=root, archetype="cli")
            lay2_stub = _findings_for(rep_stub, "RC-LAY-002")
            self.assertEqual(len(lay2_stub), 1)
            self.assertEqual(lay2_stub[0].severity, "WARN")
            self.assertIn("Above-the-fold budget", lay2_stub[0].message)
            self.assertLess(rep_stub.summary["score"], 100)

    def test_rc_lay_003_heading_hierarchy_subcases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proof = "\n\nCLI tool description.\n\n```bash\ntool run\n```\n"

            multi_h1 = root / "README_multi.md"
            multi_h1.write_text("# First H1" + proof + "\n# Second H1\n", encoding="utf-8")
            lay3_multi = _findings_for(auditor.audit_readme(multi_h1, repo_root=root, archetype="cli"), "RC-LAY-003")
            self.assertEqual(len(lay3_multi), 1)
            self.assertEqual(lay3_multi[0].severity, "WARN")
            self.assertIn("Multiple H1 headings", lay3_multi[0].message)

            no_h1 = root / "README_noh1.md"
            no_h1.write_text("## Section Only" + proof, encoding="utf-8")
            lay3_noh1 = _findings_for(auditor.audit_readme(no_h1, repo_root=root, archetype="cli"), "RC-LAY-003")
            self.assertEqual(len(lay3_noh1), 1)
            self.assertEqual(lay3_noh1[0].severity, "WARN")
            self.assertIn("no top-level H1 heading", lay3_noh1[0].message)

            skip_h = root / "README_skip.md"
            skip_h.write_text("# Top H1" + proof + "\n### Skipped H2\n", encoding="utf-8")
            lay3_skip = _findings_for(auditor.audit_readme(skip_h, repo_root=root, archetype="cli"), "RC-LAY-003")
            self.assertEqual(len(lay3_skip), 1)
            self.assertEqual(lay3_skip[0].severity, "WARN")
            self.assertIn("Skipped heading level: H1 jumped directly to H3", lay3_skip[0].message)

    def test_rc_lay_004_wide_table_and_unbreakable_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            head = "# TableDemo\n\nCLI tool description.\n\n```bash\ntool run\n```\n\n"

            wide_tbl = root / "README_wide.md"
            wide_tbl.write_text(
                head
                + "| C1 | C2 | C3 | C4 | C5 | C6 | C7 |\n"
                + "| --- | --- | --- | --- | --- | --- | --- |\n"
                + "| a | b | c | d | e | f | g |\n",
                encoding="utf-8",
            )
            lay4_wide = _findings_for(auditor.audit_readme(wide_tbl, repo_root=root, archetype="cli"), "RC-LAY-004")
            self.assertEqual(len(lay4_wide), 1)
            self.assertEqual(lay4_wide[0].severity, "WARN")
            self.assertIn("7 columns (> 6)", lay4_wide[0].message)

            long_tok = root / "README_longtok.md"
            long_tok.write_text(
                head
                + "| Key | Value |\n"
                + "| --- | --- |\n"
                + f"| flag | {'x' * 65} |\n",
                encoding="utf-8",
            )
            lay4_tok = _findings_for(auditor.audit_readme(long_tok, repo_root=root, archetype="cli"), "RC-LAY-004")
            self.assertEqual(len(lay4_tok), 1)
            self.assertEqual(lay4_tok[0].severity, "WARN")
            self.assertIn("unbreakable 65-char token", lay4_tok[0].message)

    def test_rc_lay_006_missing_empty_and_generic_alt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_opaque_png(root / "demo.png", (255, 255, 255), (20, 20, 20), size=(900, 450))
            head = "# AltDemo\n\nCLI tool description.\n\n"

            missing_alt = root / "README_noalt.md"
            missing_alt.write_text(head + '<img src="demo.png">\n', encoding="utf-8")
            lay6_miss = _findings_for(auditor.audit_readme(missing_alt, repo_root=root, archetype="cli"), "RC-LAY-006")
            self.assertEqual(len(lay6_miss), 1)
            self.assertEqual(lay6_miss[0].severity, "WARN")
            self.assertIn("missing an 'alt' attribute", lay6_miss[0].message)

            empty_alt = root / "README_emptyalt.md"
            empty_alt.write_text(head + "![](demo.png)\n", encoding="utf-8")
            lay6_empty = _findings_for(auditor.audit_readme(empty_alt, repo_root=root, archetype="cli"), "RC-LAY-006")
            self.assertEqual(len(lay6_empty), 1)
            self.assertEqual(lay6_empty[0].severity, "WARN")
            self.assertIn("empty alt text", lay6_empty[0].message)

            generic_alt = root / "README_genalt.md"
            generic_alt.write_text(head + "![screenshot](demo.png)\n", encoding="utf-8")
            lay6_gen = _findings_for(auditor.audit_readme(generic_alt, repo_root=root, archetype="cli"), "RC-LAY-006")
            self.assertEqual(len(lay6_gen), 1)
            self.assertEqual(lay6_gen[0].severity, "WARN")
            self.assertIn("Generic placeholder alt text", lay6_gen[0].message)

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

    def test_midline_multiline_html_comment_masking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                r"""# Tool

Visible intro <!-- comment starts mid-line
blazingly fast and seamlessly cutting-edge
C:\Users\me\secret\file.txt
--> visible ending.

```bash
tool run
```

Another line <!-- open
hidden blazingly fast
--> blazingly fast
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="en")
            speed = _findings_for(report, "EN-T1-SPEED")
            self.assertEqual(len(speed), 1)
            self.assertEqual(speed[0].line, 14)
            self.assertEqual(_findings_for(report, "EN-T1-SEAMLESS"), [])
            self.assertEqual(_findings_for(report, "EN-T1-CUTTING"), [])
            self.assertEqual(_findings_for(report, "RC-LNK-003"), [])

    def test_four_space_and_tab_indented_code_masking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# Tool

CLI tool description with 0 runtime deps.

```bash
tool run
```

Example indented snippet:

    // blazingly fast lightweight helper
    const mode = "blazingly fast";

\t# tab indented blazingly fast lightweight block
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="en")
            self.assertEqual(_findings_for(report, "EN-T1-SPEED"), [])
            self.assertEqual(_findings_for(report, "ST-T2-VAGUE-ADJECTIVES"), [])
            self.assertTrue(report.summary["passed"])

            # List continuation with 4-space indent after blank line is NOT code and still scanned
            list_readme = root / "README_list.md"
            list_readme.write_text(
                """# Tool

CLI tool description.

```bash
tool run
```

- Feature:

    This continuation is blazingly fast.
""",
                encoding="utf-8",
            )
            rep_list = auditor.audit_readme(list_readme, repo_root=root, archetype="cli", lang="en")
            speed = _findings_for(rep_list, "EN-T1-SPEED")
            self.assertEqual(len(speed), 1)
            self.assertEqual(speed[0].line, 11)

    def test_license_mismatch_ignores_comparative_mentions_in_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")

            readme = root / "README.md"
            readme.write_text(
                """# Tool

Unlike GPL-3.0, this runs in proprietary builds with 0 restrictions.
Instead of Apache-2.0 or BSD-3-Clause, we avoid extra notices.
Compare MIT vs GPL-3.0 before bundling.

```bash
tool run
```
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(report, "TD-T3-LICENSE-MISMATCH"), [])
            self.assertTrue(report.summary["passed"])

            # Explicit fallback declaration claiming GPL-3.0 against MIT LICENSE still fails
            readme_bad = root / "README_bad.md"
            readme_bad.write_text(
                """# Tool

This project is licensed under the GPL-3.0 License.

```bash
tool run
```
""",
                encoding="utf-8",
            )
            rep_bad = auditor.audit_readme(readme_bad, repo_root=root, archetype="cli")
            lic_bad = _findings_for(rep_bad, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_bad), 1)
            self.assertEqual(lic_bad[0].severity, "ERROR")
            self.assertIn("GPL-3.0", lic_bad[0].message)

    def test_license_mismatch_manifest_cross_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
            readme = root / "README.md"
            readme.write_text(
                """# ManifestTool

CLI tool description.

```bash
manifesttool check
```

## License

MIT License
""",
                encoding="utf-8",
            )

            # 1) package.json conflicts (GPL-3.0 vs MIT) -> TD-T3-LICENSE-MISMATCH ERROR
            pkg = root / "package.json"
            pkg.write_text(json.dumps({"name": "manifesttool", "license": "GPL-3.0"}), encoding="utf-8")
            rep_pkg_bad = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lic_pkg_bad = _findings_for(rep_pkg_bad, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_pkg_bad), 1)
            self.assertEqual(lic_pkg_bad[0].severity, "ERROR")
            self.assertIn("package.json", lic_pkg_bad[0].message)
            self.assertIn("GPL-3.0", lic_pkg_bad[0].message)
            self.assertFalse(rep_pkg_bad.summary["passed"])

            # Matching package.json ("MIT") -> passes
            pkg.write_text(json.dumps({"name": "manifesttool", "license": "MIT"}), encoding="utf-8")
            rep_pkg_ok = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_pkg_ok, "TD-T3-LICENSE-MISMATCH"), [])
            self.assertTrue(rep_pkg_ok.summary["passed"])
            pkg.unlink()

            # 2) pyproject.toml license = "..." and [project.license] text = "..."
            pyproject = root / "pyproject.toml"
            pyproject.write_text('[project]\nname = "manifesttool"\nlicense = "GPL-3.0"\n', encoding="utf-8")
            rep_py_bad = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lic_py_bad = _findings_for(rep_py_bad, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_py_bad), 1)
            self.assertEqual(lic_py_bad[0].severity, "ERROR")
            self.assertIn("pyproject.toml", lic_py_bad[0].message)

            pyproject.write_text(
                '[project]\nname = "manifesttool"\n\n[project.license]\ntext = "Apache-2.0"\n',
                encoding="utf-8",
            )
            rep_py_tbl_bad = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lic_py_tbl_bad = _findings_for(rep_py_tbl_bad, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_py_tbl_bad), 1)
            self.assertIn("pyproject.toml", lic_py_tbl_bad[0].message)
            self.assertIn("APACHE-2.0", lic_py_tbl_bad[0].message)

            pyproject.write_text(
                '[project]\nname = "manifesttool"\n\n[project.license]\ntext = "MIT"\n',
                encoding="utf-8",
            )
            rep_py_ok = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_py_ok, "TD-T3-LICENSE-MISMATCH"), [])
            pyproject.unlink()

            # 3) Cargo.toml license = "..." (conflict & dual-license match)
            cargo = root / "Cargo.toml"
            cargo.write_text('[package]\nname = "manifesttool"\nlicense = "GPL-3.0"\n', encoding="utf-8")
            rep_cargo_bad = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lic_cargo_bad = _findings_for(rep_cargo_bad, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_cargo_bad), 1)
            self.assertEqual(lic_cargo_bad[0].severity, "ERROR")
            self.assertIn("Cargo.toml", lic_cargo_bad[0].message)

            cargo.write_text('[package]\nname = "manifesttool"\nlicense = "MIT OR Apache-2.0"\n', encoding="utf-8")
            rep_cargo_ok = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            self.assertEqual(_findings_for(rep_cargo_ok, "TD-T3-LICENSE-MISMATCH"), [])

            # 4) Python 3.10 TOML fallback (when tomllib is None)
            cargo.write_text('[package]\nname = "manifesttool"\nlicense = "GPL-3.0" # comment\n', encoding="utf-8")
            pyproject.write_text('[project]\nname = "manifesttool"\nlicense = { text = "GPL-3.0" }\n', encoding="utf-8")
            with mock.patch.object(auditor, "tomllib", None):
                rep_fb = auditor.audit_readme(readme, repo_root=root, archetype="cli")
            lic_fb = _findings_for(rep_fb, "TD-T3-LICENSE-MISMATCH")
            self.assertEqual(len(lic_fb), 2)
            self.assertTrue(any("pyproject.toml" in f.message for f in lic_fb))
            self.assertTrue(any("Cargo.toml" in f.message for f in lic_fb))

    def test_zh_concise_why_calibration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                """# docscan

本地纯文本检索工具，单文件运行且无外部依赖。

```bash
docscan ./notes
```

## 为什么做这个工具

相比现有需要常驻后台服务的云端知识库，本工具单文件本地运行，在笔记本电脑上检索 5 万篇笔记耗时仅 12 毫秒且零外部依赖。
""",
                encoding="utf-8",
            )
            report = auditor.audit_readme(readme, repo_root=root, archetype="cli", lang="zh")
            self.assertEqual(_findings_for(report, "ST-T2-FAKE-WHY"), [])
            self.assertTrue(report.summary["passed"])

            readme_bad = root / "README_bad.md"
            readme_bad.write_text(
                """# docscan

本地纯文本检索工具，单文件运行且无外部依赖。

```bash
docscan ./notes
```

## 为什么用它

因为非常好用。
""",
                encoding="utf-8",
            )
            rep_bad = auditor.audit_readme(readme_bad, repo_root=root, archetype="cli", lang="zh")
            why_bad = _findings_for(rep_bad, "ST-T2-FAKE-WHY")
            self.assertEqual(len(why_bad), 1)
            self.assertEqual(why_bad[0].severity, "WARN")

    def test_canonical_github_slug_and_score_85_gate(self) -> None:
        self.assertEqual(auditor.github_slug("**Quick** `Start_v2`"), "quick-start_v2")
        self.assertEqual(auditor.github_slug("What's New? (v2.0)"), "whats-new-v20")
        self.assertEqual(auditor.github_slug("![icon](a.png) [Docs](b.md) & _Tips_"), "icon-docs--tips")
        self.assertEqual(auditor.github_slug("快速开始 · Setup"), "快速开始--setup")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 3 warnings (3 skipped heading levels) -> score == 85 -> passed == True
            readme_85 = root / "README_85.md"
            readme_85.write_text(
                """# Score85

CLI tool description.

```bash
tool run
```

### Warn 1
# Extra H1
### Warn 2
""",
                encoding="utf-8",
            )
            rep_85 = auditor.audit_readme(readme_85, repo_root=root, archetype="cli")
            self.assertEqual(rep_85.summary["errors"], 0)
            self.assertEqual(rep_85.summary["warnings"], 3)
            self.assertEqual(rep_85.summary["score"], 85)
            self.assertTrue(rep_85.summary["passed"])

            # 4 warnings -> score == 80 -> passed == False (canonical >= 85 gate)
            readme_80 = root / "README_80.md"
            readme_80.write_text(
                readme_85.read_text(encoding="utf-8") + "\n## Reset Level\n#### Warn 4\n",
                encoding="utf-8",
            )
            rep_80 = auditor.audit_readme(readme_80, repo_root=root, archetype="cli")
            self.assertEqual(rep_80.summary["errors"], 0)
            self.assertEqual(rep_80.summary["warnings"], 4)
            self.assertEqual(rep_80.summary["score"], 80)
            self.assertFalse(rep_80.summary["passed"])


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

    def test_cli_binary_encoding_utf16_and_missing_file_exit_2(self) -> None:
        script = str(SCRIPTS_DIR / "audit_readme.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1) Missing README -> exit 2, clean stderr, no traceback
            missing = root / "DOES_NOT_EXIST.md"
            res_missing = subprocess.run(
                [sys.executable, "-B", script, str(missing)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_missing.returncode, 2)
            self.assertIn("README file not found", res_missing.stderr)
            self.assertNotIn("Traceback", res_missing.stderr)

            # 2) Binary / NUL bytes -> exit 2, readable stderr, no traceback
            bin_file = root / "README.bin"
            bin_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff\xfe")
            res_bin = subprocess.run(
                [sys.executable, "-B", script, str(bin_file)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_bin.returncode, 2)
            self.assertIn("appears to be a binary or non-UTF-8 file.", res_bin.stderr)
            self.assertNotIn("Traceback", res_bin.stderr)

            # 3) Non-UTF-8 Latin-1 file -> exit 2, no traceback
            latin_file = root / "README_latin1.md"
            latin_file.write_bytes(b"# Tool\n\ncaf\xe9 utility\n")
            res_latin = subprocess.run(
                [sys.executable, "-B", script, str(latin_file)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_latin.returncode, 2)
            self.assertIn("appears to be a binary or non-UTF-8 file.", res_latin.stderr)
            self.assertNotIn("Traceback", res_latin.stderr)

            # 4) Invalid UTF-16 / binary bytes 0xFF 0xFE 0x00 0x80 -> exit 2, no traceback
            bad_utf16 = root / "README_bad16.md"
            bad_utf16.write_bytes(b"\xff\xfe\x00\x80")
            res_bad16 = subprocess.run(
                [sys.executable, "-B", script, str(bad_utf16)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res_bad16.returncode, 2)
            self.assertIn("appears to be a binary or non-UTF-8 file.", res_bad16.stderr)
            self.assertNotIn("Traceback", res_bad16.stderr)

            # 5) Valid UTF-16LE, UTF-16BE, and UTF-8-SIG BOM files decode cleanly and pass (exit 0)
            valid_text = "# BomTool\n\nValid BOM-encoded README.\n\n```bash\nbomtool check\n```\n"
            utf16_le = root / "README_utf16le.md"
            utf16_le.write_bytes(valid_text.encode("utf-16"))
            utf16_be = root / "README_utf16be.md"
            utf16_be.write_bytes(b"\xfe\xff" + valid_text.encode("utf-16-be"))
            utf8_sig = root / "README_utf8sig.md"
            utf8_sig.write_bytes(b"\xef\xbb\xbf" + valid_text.encode("utf-8"))

            for bom_path in (utf16_le, utf16_be, utf8_sig):
                res_ok = subprocess.run(
                    [sys.executable, "-B", script, str(bom_path), "--strict"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(res_ok.returncode, 0, res_ok.stderr + res_ok.stdout)
                self.assertIn("Score: 100/100", res_ok.stdout)

    def test_cli_unrelated_repo_root_sanitizes_readme_path(self) -> None:
        script = str(SCRIPTS_DIR / "audit_readme.py")
        with tempfile.TemporaryDirectory() as tmp:
            readme_dir = Path(tmp) / "secret_host_folder"
            readme_dir.mkdir()
            other_root = Path(tmp) / "unrelated_repo"
            other_root.mkdir()
            readme = readme_dir / "README.md"
            readme.write_text(
                """# OutsideTool

CLI tool outside the repo root.

```bash
outsidetool run
```

#### Skipped Heading Warning
""",
                encoding="utf-8",
            )

            res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    script,
                    str(readme),
                    "--repo-root",
                    str(other_root),
                    "--format",
                    "json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["readme"], "README.md")
            self.assertEqual(len(payload["findings"]), 1)
            self.assertEqual(payload["findings"][0]["file"], "README.md")
            self.assertNotIn("secret_host_folder", res.stdout)
            self.assertNotIn(str(Path(tmp)), res.stdout)
            if Path(tmp).drive:
                self.assertNotIn(Path(tmp).drive, res.stdout)
            self.assertNotIn("/Users", res.stdout)

    def test_license_credits_attribution_and_text_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
            (root / "package.json").write_text(
                json.dumps({"name": "visor-demo", "license": "MIT", "dsh": {"bundle": {}}}),
                encoding="utf-8",
            )
            readme_en = root / "README.en.md"
            readme_en.write_text(
                """# Visor Demo

Telemetry plugin for DeepSeek Harness.

```bash
dsh plugin add visor-demo
```

## License & Credits

MIT License — see [LICENSE](LICENSE).

Selected UX patterns drew reference from [ZCode](https://github.com/zai-org/ZCode) (Apache-2.0; rewritten here).
""",
                encoding="utf-8",
            )
            rep_en = auditor.audit_readme(readme_en, repo_root=root)
            self.assertEqual(rep_en.archetype, "plugin")
            self.assertEqual(_findings_for(rep_en, "TD-T3-LICENSE-MISMATCH"), [])
            self.assertTrue(rep_en.summary["passed"])

            readme_zh = root / "README.md"
            readme_zh.write_text(
                """# Visor Demo

给 DeepSeek Harness 用的极光仪表盘插件。

```bash
dsh plugin add visor-demo
```

## 许可与致谢

本项目以 MIT 协议开源，详见 [LICENSE](LICENSE)。

部分交互细节参考了 [ZCode](https://github.com/zai-org/ZCode)（Apache-2.0）。
""",
                encoding="utf-8",
            )
            rep_zh = auditor.audit_readme(readme_zh, repo_root=root)
            self.assertEqual(rep_zh.archetype, "plugin")
            self.assertEqual(_findings_for(rep_zh, "TD-T3-LICENSE-MISMATCH"), [])
            self.assertTrue(rep_zh.summary["passed"])

    def test_detect_archetype_cjk_without_word_boundary_bug(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ("ai-agent", "# AgentHub\n\n支持可复用的多智能体工作流编排。\n"),
                ("hardware", "# BoardFW\n\n面向电赛的嵌入式固件开发板与驱动。\n"),
                ("cli", "# FastTool\n\n纯 Python 命令行交互工具。\n"),
            ]
            for expected, text in cases:
                p = root / f"{expected}.md"
                p.write_text(text, encoding="utf-8")
                rep = auditor.audit_readme(p, repo_root=root)
                self.assertEqual(rep.archetype, expected, f"Expected {expected}, got {rep.archetype}")

    def test_rc_vis_005_showcase_not_banner_and_rc_vis_007_recall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            assets.mkdir()
            _make_opaque_png(assets / "hero-showcase.png", (13, 17, 23), (240, 246, 252), size=(1440, 660))
            readme_ui = root / "README_UI.md"
            readme_ui.write_text(
                """# Cockpit

UI plugin with live telemetry.

<img src="assets/hero-showcase.png" width="100%" alt="全景：极光仪表盘与工作流运行卡" />
""",
                encoding="utf-8",
            )
            rep_ui = auditor.audit_readme(readme_ui, repo_root=root, archetype="plugin")
            self.assertEqual(_findings_for(rep_ui, "RC-VIS-005"), [])
            self.assertEqual(_findings_for(rep_ui, "RC-VIS-007"), [])

            # 110-line CLI README with zero visuals triggers RC-VIS-007 WARN
            long_cli = root / "README_LONG.md"
            body = "\n".join(f"- Command {i}: inspect local records." for i in range(105))
            long_cli.write_text(f"# PlainCLI\n\nLocal CLI utility.\n\n```bash\nplaincli status\n```\n\n{body}\n", encoding="utf-8")
            rep_long = auditor.audit_readme(long_cli, repo_root=root, archetype="cli")
            vis7 = _findings_for(rep_long, "RC-VIS-007")
            self.assertEqual(len(vis7), 1)
            self.assertEqual(vis7[0].severity, "WARN")

    def test_seamless_technical_exemption_bilingual_sync_and_score_gate_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme_en = root / "README.md"
            readme_en.write_text(
                """# GradientTool

Renders v1.2.0 charts with a seamless aurora gradient and smooth transitions.

```bash
gradienttool render
```

## Install

Run `pip install gradienttool`.
""",
                encoding="utf-8",
            )
            rep_ok = auditor.audit_readme(readme_en, repo_root=root, archetype="cli", lang="en")
            self.assertEqual(_findings_for(rep_ok, "EN-T1-SEAMLESS"), [])

            readme_slop = root / "README_SLOP.md"
            readme_slop.write_text(
                "# SlopTool\n\nProvides seamless integration with every cloud provider.\n\n```bash\nslop run\n```\n",
                encoding="utf-8",
            )
            rep_slop = auditor.audit_readme(readme_slop, repo_root=root, archetype="cli", lang="en")
            self.assertEqual(len(_findings_for(rep_slop, "EN-T1-SEAMLESS")), 1)

            # Bilingual drift check (version mismatch v1.2.0 vs v1.0.0)
            readme_zh = root / "README_ZH.md"
            readme_zh.write_text(
                """# GradientTool

渲染 v1.0.0 图表。

```bash
gradienttool render
```

## 安装

运行 `pip install gradienttool`。
""",
                encoding="utf-8",
            )
            rep_bi = auditor.audit_readme(
                readme_en, repo_root=root, archetype="cli", bilingual_peer=readme_zh
            )
            i18n = _findings_for(rep_bi, "RC-I18N-001")
            self.assertEqual(len(i18n), 1)
            self.assertIn("v1.2.0", i18n[0].message)
            self.assertIn("v1.0.0", i18n[0].message)

            # Scorecard pass-gate explanation when 0 errors & score < 85
            fake_report = auditor.AuditReport(
                readme="README.md",
                archetype="plugin",
                lang="zh",
                summary={"score": 80, "errors": 0, "warnings": 4, "info": 0, "passed": False},
                metrics={},
                findings=[],
            )
            self.assertIn("below 85/100 pass gate", auditor.format_text(fake_report))


if __name__ == "__main__":
    unittest.main(verbosity=2)
