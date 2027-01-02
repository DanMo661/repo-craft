#!/usr/bin/env python3
"""Automated tests for scripts/gen_assets.py and scripts/preview_render.py."""

from __future__ import annotations

import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
GEN_ASSETS = SCRIPTS_DIR / "gen_assets.py"
PREVIEW_RENDER = SCRIPTS_DIR / "preview_render.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_readme  # noqa: E402
import gen_assets  # noqa: E402
import preview_render  # noqa: E402

SVG_NS = "{http://www.w3.org/2000/svg}"
EXPECTED_BANNER_DIMS = {
    "minimal-mono": (1280, 180),
    "product-studio": (1280, 300),
    "terminal-hacker": (1280, 260),
    "editorial-docs": (1280, 260),
    "craft-badge": (1200, 180),
}
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")


def run_py(
    script: Path,
    args: list[str],
    env_extra: dict[str, str] | None = None,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-B", str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd else None,
        env=env,
        timeout=90,
        check=False,
    )


def extract_readme_body(html_text: str) -> str:
    start_marker = "<!-- BEGIN README CONTENT -->"
    end_marker = "<!-- END README CONTENT -->"
    s = html_text.index(start_marker) + len(start_marker)
    e = html_text.index(end_marker)
    return html_text[s:e]


def assert_strict_svg_compliance(tc: unittest.TestCase, svg_path: Path, max_bytes: int) -> ET.Element:
    tc.assertTrue(svg_path.is_file(), f"Missing SVG: {svg_path}")
    raw_bytes = svg_path.read_bytes()
    tc.assertLess(len(raw_bytes), max_bytes, f"{svg_path.name} exceeds {max_bytes} bytes ({len(raw_bytes)})")
    text = raw_bytes.decode("utf-8")

    # Strip the mandatory W3C SVG namespace URI before asserting zero external URLs
    text_no_ns = text.replace('xmlns="http://www.w3.org/2000/svg"', "")
    lower = text_no_ns.lower()
    for forbidden in ("<script", "<foreignobject", "http://", "https://", "@import", "<animate", "@keyframes"):
        tc.assertNotIn(forbidden, lower, f"Forbidden token {forbidden!r} found in {svg_path.name}")

    root = ET.fromstring(text)
    tc.assertEqual(root.tag, f"{SVG_NS}svg")
    tc.assertTrue(root.attrib.get("viewBox"), f"Missing viewBox in {svg_path.name}")
    tc.assertEqual(root.attrib.get("role"), "img")

    title_el = root.find(f"{SVG_NS}title")
    desc_el = root.find(f"{SVG_NS}desc")
    tc.assertIsNotNone(title_el, f"Missing <title> in {svg_path.name}")
    tc.assertIsNotNone(desc_el, f"Missing <desc> in {svg_path.name}")
    tc.assertTrue((title_el.text or "").strip(), f"Empty <title> in {svg_path.name}")
    tc.assertTrue((desc_el.text or "").strip(), f"Empty <desc> in {svg_path.name}")

    # Verify an explicit opaque background <rect> exists
    opaque_bg_found = False
    for rect in root.iter(f"{SVG_NS}rect"):
        fill = rect.attrib.get("fill", "")
        opacity = rect.attrib.get("fill-opacity", "1")
        if HEX_RE.fullmatch(fill) and float(opacity) >= 0.99:
            opaque_bg_found = True
            break
    tc.assertTrue(opaque_bg_found, f"Missing opaque background <rect> in {svg_path.name}")
    return root


def assert_opaque_1280x640_png(tc: unittest.TestCase, png_path: Path) -> None:
    tc.assertTrue(png_path.is_file(), f"Missing PNG: {png_path}")
    size_bytes = png_path.stat().st_size
    tc.assertGreater(size_bytes, 1024, f"PNG unexpectedly tiny: {size_bytes} bytes")
    tc.assertLess(size_bytes, 1_048_576, f"PNG exceeds 1 MB GitHub limit: {size_bytes} bytes")

    with Image.open(png_path) as img:
        tc.assertEqual(img.size, (1280, 640), f"Expected 1280x640, got {img.size}")
        if img.mode == "RGB":
            pass
        elif "A" in img.getbands():
            alpha = img.getchannel("A")
            min_a, _ = alpha.getextrema()
            tc.assertEqual(min_a, 255, f"Social preview PNG must be 100% opaque, min alpha={min_a}")
        else:
            rgb = img.convert("RGB")
            tc.assertEqual(rgb.size, (1280, 640))
        # Verify non-blank image (more than 1 unique color)
        extrema = img.convert("RGB").getextrema()
        tc.assertTrue(any(lo != hi for lo, hi in extrema), "Social preview PNG appears completely blank")


class TestGenAssetsBanner(unittest.TestCase):
    def test_all_five_presets_light_and_dark(self) -> None:
        preset_palettes: dict[str, frozenset[str]] = {}
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for preset, (exp_w, exp_h) in EXPECTED_BANNER_DIMS.items():
                out_dir = tmp_dir / preset
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "banner",
                        "--title",
                        f"Repo & Craft <{preset}>",
                        "--tagline",
                        "Zero-Figma visual system for dark/light GitHub storefronts.",
                        "--preset",
                        preset,
                        "--tag",
                        "Python 3.10+",
                        "--tag",
                        "MIT",
                        "--tag",
                        "Zero-Deps",
                        "--out-dir",
                        str(out_dir),
                        "--prefix",
                        "banner",
                    ],
                )
                self.assertEqual(proc.returncode, 0, f"Preset {preset} failed:\n{proc.stderr}\n{proc.stdout}")
                self.assertIn("<picture>", proc.stdout)
                self.assertIn("banner-dark.svg", proc.stdout)
                self.assertIn("banner-light.svg", proc.stdout)

                light_svg = out_dir / "banner-light.svg"
                dark_svg = out_dir / "banner-dark.svg"
                light_root = assert_strict_svg_compliance(self, light_svg, max_bytes=30_000)
                dark_root = assert_strict_svg_compliance(self, dark_svg, max_bytes=30_000)

                self.assertEqual(light_root.attrib.get("viewBox"), f"0 0 {exp_w} {exp_h}")
                self.assertEqual(dark_root.attrib.get("viewBox"), f"0 0 {exp_w} {exp_h}")
                self.assertEqual(light_root.attrib.get("width"), str(exp_w))
                self.assertEqual(dark_root.attrib.get("height"), str(exp_h))

                light_txt = light_svg.read_text(encoding="utf-8")
                dark_txt = dark_svg.read_text(encoding="utf-8")
                self.assertIn("rc-light-", light_txt)
                self.assertIn("rc-dark-", dark_txt)

                # Confirm light and dark use distinct color sets
                light_hexes = frozenset(c.lower() for c in HEX_RE.findall(light_txt))
                dark_hexes = frozenset(c.lower() for c in HEX_RE.findall(dark_txt))
                self.assertNotEqual(light_hexes, dark_hexes, f"Light/Dark palettes identical for {preset}")
                preset_palettes[preset] = light_hexes | dark_hexes

        # Every preset must have a distinct visual palette
        palette_list = list(preset_palettes.items())
        for i in range(len(palette_list)):
            for j in range(i + 1, len(palette_list)):
                p1, c1 = palette_list[i]
                p2, c2 = palette_list[j]
                self.assertNotEqual(c1, c2, f"Presets {p1} and {p2} share identical palettes")

    def test_banner_accent_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            proc = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "Custom Accent",
                    "--preset",
                    "minimal-mono",
                    "--accent",
                    "#2563eb",
                    "--out-dir",
                    str(out_dir),
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            light_txt = (out_dir / "banner-light.svg").read_text(encoding="utf-8")
            self.assertIn("#2563eb", light_txt.lower())


class TestGenAssetsTerminal(unittest.TestCase):
    def test_terminal_xml_escaping_and_weight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_svg = Path(tmp) / "terminal-demo.svg"
            tricky_output = (
                "\x1b[32m✓\x1b[0m Verified <picture> & \"quotes\" > 0\n"
                "WARN: attribute style=\"color:red\" stripped\n"
                "ERROR: <script> blocked & removed\n"
                "→ Done: 100% pass for 'repo-craft' with a very long output line "
                "that should wrap cleanly inside the terminal card without clipping past the border"
            )
            proc = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--title",
                    'zsh — repo-craft <v1 & "beta">',
                    "--cmd",
                    'repo-craft audit README.md --filter "<svg>&*"',
                    "--output",
                    tricky_output,
                    "--width",
                    "880",
                    "--out",
                    str(out_svg),
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            root = assert_strict_svg_compliance(self, out_svg, max_bytes=20_000)
            self.assertEqual(root.attrib.get("width"), "880")
            raw = out_svg.read_text(encoding="utf-8")
            self.assertIn("#0d1117", raw)
            self.assertIn("#161b22", raw)
            self.assertIn("#30363d", raw)
            self.assertIn("#3fb950", raw)
            self.assertIn("&lt;picture&gt;", raw)
            self.assertIn("&amp;", raw)
            self.assertIn("&quot;quotes&quot;", raw)
            self.assertNotIn("\x1b[", raw)

    def test_terminal_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            cap = tmp_dir / "capture.txt"
            cap.write_text("✓ All 5 presets generated\n→ Ready for GitHub\n", encoding="utf-8")
            out_svg = tmp_dir / "from-file.svg"
            proc = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--title",
                    "bash — capture",
                    "--cmd",
                    "python scripts/gen_assets.py banner",
                    "--output-file",
                    str(cap),
                    "--out",
                    str(out_svg),
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            assert_strict_svg_compliance(self, out_svg, max_bytes=20_000)
            self.assertIn("All 5 presets generated", out_svg.read_text(encoding="utf-8"))

    def test_terminal_output_file_utf16_powershell(self) -> None:
        """Regression test: handle UTF-16LE BOM files produced by Windows PowerShell '>' redirection."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            cap = tmp_dir / "ps_capture.txt"
            cap.write_bytes(
                "repo-craft audit: README.md\r\n"
                "========================================================================\r\n"
                "Scorecard: PASS | Score: 100/100\r\n".encode("utf-16")
            )
            out_svg = tmp_dir / "utf16.svg"
            proc = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--title",
                    "pwsh — audit",
                    "--cmd",
                    "python -B scripts/audit_readme.py README.md",
                    "--output-file",
                    str(cap),
                    "--out",
                    str(out_svg),
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            assert_strict_svg_compliance(self, out_svg, max_bytes=20_000)
            raw = out_svg.read_text(encoding="utf-8")
            self.assertNotIn("\ufffd", raw)
            self.assertNotIn("\\", raw)
            self.assertIn("Scorecard: PASS | Score: 100/100", raw)
            self.assertIn('fill="#3fb950"', raw)


class TestGenAssetsSocial(unittest.TestCase):
    def test_social_preview_headless_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for preset, theme in (("product-studio", "dark"), ("editorial-docs", "light"), ("terminal-hacker", "dark")):
                out_png = Path(tmp) / f"social-{preset}-{theme}.png"
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "social",
                        "--title",
                        "repo-craft",
                        "--tagline",
                        "Turn raw codebases into crisp, dark-mode-safe GitHub storefronts.",
                        "--preset",
                        preset,
                        "--theme",
                        theme,
                        "--tag",
                        "Zero-Figma",
                        "--tag",
                        "Primer v8+",
                        "--repo",
                        "danmo661/repo-craft",
                        "--out",
                        str(out_png),
                    ],
                )
                self.assertEqual(proc.returncode, 0, f"Social failed for {preset}:\n{proc.stderr}\n{proc.stdout}")
                assert_opaque_1280x640_png(self, out_png)
                if theme == "dark":
                    with Image.open(out_png) as img:
                        # Bottom-right edge must match dark card canvas (no white viewport bleed)
                        br = img.convert("RGB").getpixel((1279, 639))
                        self.assertLess(sum(br) / 3, 60, f"Unexpected light bleed at BR corner for {preset}: {br}")

    def test_social_preview_pillow_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "social-fallback.png"
            proc = run_py(
                GEN_ASSETS,
                [
                    "social",
                    "--title",
                    "repo-craft",
                    "--tagline",
                    "Pillow fallback verification card.",
                    "--preset",
                    "craft-badge",
                    "--theme",
                    "light",
                    "--tag",
                    "Offline",
                    "--repo",
                    "danmo661/repo-craft",
                    "--out",
                    str(out_png),
                ],
                env_extra={"REPO_CRAFT_BROWSER": "none"},
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("pillow-fallback", proc.stdout)
            assert_opaque_1280x640_png(self, out_png)


class TestPreviewRender(unittest.TestCase):
    def test_sanitizer_parity_picture_swap_and_screenshots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets_dir = root / "assets"
            # Generate real light/dark banners for the fixture README
            gen = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "Fixture Studio",
                    "--tagline",
                    "Testing Primer v8+ rendering and dark/light theme parity.",
                    "--preset",
                    "product-studio",
                    "--tag",
                    "Preview",
                    "--out-dir",
                    str(assets_dir),
                ],
            )
            self.assertEqual(gen.returncode, 0, gen.stderr)

            fixture_md = root / "README.md"
            fixture_md.write_text(
                """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Fixture Studio Banner" src="assets/banner-light.svg" width="100%">
</picture>

<style>
.should-be-stripped { background: hotpink !important; }
</style>

<script>window.__pwned = true;</script>
<iframe src="https://evil.example/embed"></iframe>

<svg width="80" height="80"><circle cx="40" cy="40" r="30" fill="red"/></svg>

# Fixture Studio

<div align="center" style="background: red; font-size: 99px;" class="evil-user-class">

Welcome to **Fixture Studio** — check the [documentation](https://example.com "Docs") or <a href="https://example.com" target="_blank" style="color:lime">External Link</a>.

</div>

> [!NOTE]
> Useful context rendered with Primer note styling.

> [!WARNING]
> Breaking change caveat with `inline` code.

| Preset | Dimensions | Accent |
| :--- | :---: | ---: |
| `minimal-mono` | 1280x180 | `#d9381e` |
| `product-studio` | 1280x300 | `#0d7490` |

- [x] Generate Light & Dark SVGs
- [ ] Upload Social Preview PNG

<details open>
<summary>Configuration Reference</summary>

Use `preview_render.py` before pushing to GitHub.

</details>

```html
<!-- Code examples keep literal tags escaped -->
<style>.example-inside-code { color: blue; }</style>
```
""",
                encoding="utf-8",
            )

            out_dir = root / "preview-out"
            proc = run_py(
                PREVIEW_RENDER,
                [
                    str(fixture_md),
                    "--out-dir",
                    str(out_dir),
                    "--themes",
                    "light,dark,desync",
                    "--screenshot",
                    "--viewport-height",
                    "1200",
                ],
            )
            self.assertEqual(proc.returncode, 0, f"preview_render failed:\n{proc.stderr}\n{proc.stdout}")

            light_html = (out_dir / "preview-light.html").read_text(encoding="utf-8")
            dark_html = (out_dir / "preview-dark.html").read_text(encoding="utf-8")
            desync_html = (out_dir / "preview-desync.html").read_text(encoding="utf-8")

            # Verify Primer v8+ tokens & 896px column width in standalone pages
            self.assertIn("--bgColor-default: #ffffff;", light_html)
            self.assertIn("--bgColor-default: #0d1117;", dark_html)
            self.assertIn("--bgColor-default: #ffffff;", desync_html)
            self.assertIn("max-width: 896px;", light_html)

            # Extract README body and assert strict sanitizer parity
            light_body = extract_readme_body(light_html)
            dark_body = extract_readme_body(dark_html)
            desync_body = extract_readme_body(desync_html)

            for name, body in (("light", light_body), ("dark", dark_body), ("desync", desync_body)):
                self.assertNotIn("<style", body.lower(), f"<style> leaked in {name}")
                self.assertNotIn("should-be-stripped", body, f"<style> body leaked in {name}")
                self.assertNotIn("<script", body.lower(), f"<script> leaked in {name}")
                self.assertNotIn("window.__pwned", body, f"<script> body leaked in {name}")
                self.assertNotIn("<iframe", body.lower(), f"<iframe> leaked in {name}")
                self.assertNotIn("<svg", body.lower(), f"Inline <svg> leaked in {name}")
                self.assertNotIn("style=", body.lower(), f"style= attribute leaked in {name}")
                self.assertNotIn("evil-user-class", body, f"User class= leaked in {name}")
                self.assertNotIn("target=", body.lower(), f"target= attribute leaked in {name}")

                # Verify valid GFM constructs rendered cleanly
                self.assertIn('<h1 id="fixture-studio">', body)
                self.assertIn("markdown-alert-note", body)
                self.assertIn("markdown-alert-warning", body)
                self.assertIn("<table>", body)
                self.assertIn("<details open>", body)
                self.assertIn("<summary>Configuration Reference</summary>", body)
                self.assertIn("task-list-item", body)
                self.assertIn("&lt;style&gt;.example-inside-code", body)
                self.assertIn("External Link</a>", body)

            # Verify deterministic <picture> swapping across light, dark, and desync
            self.assertIn("banner-light.svg", light_body)
            self.assertNotIn("banner-dark.svg", light_body)

            self.assertIn("banner-dark.svg", dark_body)
            self.assertNotIn("banner-light.svg", dark_body)

            self.assertIn("banner-dark.svg", desync_body)
            self.assertNotIn("banner-light.svg", desync_body)

            # Verify headless screenshots exist, are valid non-empty PNGs, and reflect light vs dark canvas
            light_png = out_dir / "preview-light.png"
            dark_png = out_dir / "preview-dark.png"
            desync_png = out_dir / "preview-desync.png"
            for png in (light_png, dark_png, desync_png):
                self.assertTrue(png.is_file(), f"Missing screenshot: {png}")
                self.assertGreater(png.stat().st_size, 5_000, f"Screenshot too small: {png}")

            with Image.open(light_png) as im_light, Image.open(dark_png) as im_dark, Image.open(desync_png) as im_desync:
                self.assertGreaterEqual(im_light.width, 800)
                self.assertGreaterEqual(im_dark.width, 800)
                self.assertGreaterEqual(im_desync.width, 800)
                # Top-left outer canvas pixel must be bright on light/desync preview and dark on dark preview
                lr, lg, lb = im_light.convert("RGB").getpixel((5, 5))
                dr, dg, db = im_dark.convert("RGB").getpixel((5, 5))
                sr, sg, sb = im_desync.convert("RGB").getpixel((5, 5))
                self.assertGreater((lr + lg + lb) / 3, 220, f"Expected light canvas, got {(lr, lg, lb)}")
                self.assertLess((dr + dg + db) / 3, 40, f"Expected dark canvas, got {(dr, dg, db)}")
                self.assertGreater((sr + sg + sb) / 3, 220, f"Expected desync light outer canvas, got {(sr, sg, sb)}")

    def test_relative_out_dir_screenshot(self) -> None:
        """Regression test: headless --screenshot must resolve relative --out-dir paths on Windows."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text("# Relative Test\n\nPlain body paragraph.\n", encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(PREVIEW_RENDER),
                    "README.md",
                    "--out-dir",
                    ".rel-preview",
                    "--themes",
                    "light",
                    "--screenshot",
                ],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Relative --out-dir failed:\n{proc.stderr}\n{proc.stdout}")
            png = root / ".rel-preview" / "preview-light.png"
            self.assertTrue(png.is_file(), f"Missing screenshot at relative path: {png}")
            self.assertGreater(png.stat().st_size, 5_000)


class TestGenAssetsRegressions(unittest.TestCase):
    def test_safe_relative_posix_and_repo_root_detection(self) -> None:
        self.assertEqual(
            gen_assets._safe_relative_posix(Path("banner-dark.svg"), ".github/assets"),
            ".github/assets/banner-dark.svg",
        )
        self.assertEqual(
            gen_assets._safe_relative_posix(Path("banner-dark.svg"), "./.github/assets"),
            ".github/assets/banner-dark.svg",
        )
        self.assertEqual(
            gen_assets._safe_relative_posix(Path("banner-dark.svg"), "../assets"),
            "../assets/banner-dark.svg",
        )
        self.assertEqual(
            gen_assets._safe_relative_posix(Path("banner-dark.svg"), "./assets"),
            "assets/banner-dark.svg",
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "my-repo"
            repo.mkdir(parents=True)
            outside_cwd = root / "elsewhere"
            outside_cwd.mkdir(parents=True)
            deep_out = repo / "a" / "b" / "c" / "d" / "assets"
            (repo / "README.md").write_text("# Demo\n", encoding="utf-8")

            # Auto-detected repo root (within 6 parent levels) when out_dir is outside CWD
            proc_auto = run_py(
                GEN_ASSETS,
                ["banner", "--title", "AutoRoot", "--out-dir", str(deep_out)],
                cwd=outside_cwd,
            )
            self.assertEqual(proc_auto.returncode, 0, proc_auto.stderr)
            self.assertIn('srcset="a/b/c/d/assets/banner-dark.svg"', proc_auto.stdout)

            # Explicit --repo-root override
            explicit_out = repo / "docs" / "images"
            proc_explicit = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "ExplicitRoot",
                    "--out-dir",
                    str(explicit_out),
                    "--repo-root",
                    str(repo),
                ],
                cwd=outside_cwd,
            )
            self.assertEqual(proc_explicit.returncode, 0, proc_explicit.stderr)
            self.assertIn('srcset="docs/images/banner-light.svg"', proc_explicit.stdout)
            self.assertNotIn("\r\n", (explicit_out / "banner-light.svg").read_text(encoding="utf-8"))

    def test_cjk_wrapping_and_pillow_cjk_fallback(self) -> None:
        cjk_fit = "这是一段没有空格的中文副标题用于测试在社交预览卡片中的两行自动换行显示效果是否完全保留内容"
        fit_lines = gen_assets._wrap_tagline_lines(cjk_fit, font_size=26, max_width=920, max_lines=2)
        self.assertEqual(len(fit_lines), 2, f"Expected 2 wrapped CJK lines, got: {fit_lines}")
        self.assertEqual("".join(fit_lines), cjk_fit)

        cjk_long = (
            "这是一段超长且没有空格的中文副标题用于严格验证在社交预览卡片中的两行自动换行与末尾省略号截断行为"
            "确保即使在极长中文描述下也不会溢出安全区域边界并且第一行完整保留第二行干净截断"
        )
        lines = gen_assets._wrap_tagline_lines(cjk_long, font_size=26, max_width=920, max_lines=2)
        self.assertEqual(len(lines), 2, f"Expected 2 wrapped CJK lines, got: {lines}")
        self.assertFalse(lines[0].endswith("..."))
        self.assertTrue(lines[1].endswith("..."))
        for ln in lines:
            self.assertLessEqual(gen_assets.estimate_text_px(ln, 26, factor=0.58), 920.0)

        font = gen_assets._load_pil_font(26, bold=False, mono=True, need_cjk=True)
        font_path = getattr(font, "path", "") or ""
        if sys.platform == "win32":
            self.assertTrue(
                any(k in font_path.lower() for k in ("msyh", "simhei", "simsun")),
                f"Expected Windows CJK font, got {font_path!r}",
            )

        with tempfile.TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "cjk-social.png"
            proc = run_py(
                GEN_ASSETS,
                [
                    "social",
                    "--title",
                    "中文项目标题仓库演示超长名称测试自动截断与排版效果是否正常",
                    "--tagline",
                    cjk_long,
                    "--preset",
                    "terminal-hacker",
                    "--theme",
                    "dark",
                    "--tag",
                    "零依赖",
                    "--tag",
                    "中文支持",
                    "--out",
                    str(out_png),
                ],
                env_extra={"REPO_CRAFT_BROWSER": "none"},
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("pillow-fallback", proc.stdout)
            assert_opaque_1280x640_png(self, out_png)

    def test_long_title_truncation_no_pill_overlap_and_empty_title_rejected(self) -> None:
        long_title = "Enterprise Distributed Workflow Orchestration Engine V2"  # 55 chars
        with tempfile.TemporaryDirectory() as tmp:
            for preset in ("minimal-mono", "craft-badge"):
                out_dir = Path(tmp) / preset
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "banner",
                        "--title",
                        long_title,
                        "--tagline",
                        "Long title & pill clearance check.",
                        "--preset",
                        preset,
                        "--tag",
                        "Python 3.10+",
                        "--tag",
                        "Apache-2.0",
                        "--tag",
                        "Zero-Dependencies",
                        "--out-dir",
                        str(out_dir),
                    ],
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                root = assert_strict_svg_compliance(self, out_dir / "banner-light.svg", max_bytes=30_000)

                pill_xs = [
                    float(el.attrib["x"])
                    for el in root.iter(f"{SVG_NS}rect")
                    if el.attrib.get("height") == "30" and "x" in el.attrib
                ]
                self.assertEqual(len(pill_xs), 3)
                leftmost_pill_x = min(pill_xs)

                title_x = 82.0 if preset == "minimal-mono" else 150.0
                title_nodes = [
                    el
                    for el in root.iter(f"{SVG_NS}text")
                    if float(el.attrib.get("x", "-1")) == title_x and el.attrib.get("font-weight") == "700"
                ]
                self.assertEqual(len(title_nodes), 1)
                t_node = title_nodes[0]
                t_text = t_node.text or ""
                t_size = float(t_node.attrib["font-size"])
                self.assertTrue(t_text.endswith("..."), f"Expected ellipsis truncation in {preset}, got {t_text!r}")
                est_right = title_x + gen_assets.estimate_text_px(t_text, t_size, factor=0.62)
                self.assertLess(
                    est_right,
                    leftmost_pill_x - 20.0,
                    f"{preset} title ({est_right:.1f}) overlaps pill ({leftmost_pill_x:.1f})",
                )

            very_long_title = "A" * 75
            for other_preset in ("product-studio", "terminal-hacker", "editorial-docs"):
                out_dir = Path(tmp) / other_preset
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "banner",
                        "--title",
                        very_long_title,
                        "--preset",
                        other_preset,
                        "--tag",
                        "CLI",
                        "--out-dir",
                        str(out_dir),
                    ],
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                assert_strict_svg_compliance(self, out_dir / "banner-light.svg", max_bytes=30_000)
                self.assertIn("...", (out_dir / "banner-light.svg").read_text(encoding="utf-8"))

        for cmd_name in ("banner", "social"):
            for bad_title in ("", "   "):
                proc = run_py(GEN_ASSETS, [cmd_name, "--title", bad_title])
                self.assertEqual(proc.returncode, 2, f"{cmd_name} with {bad_title!r} should exit 2")
                self.assertIn("Error:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

    def test_terminal_hard_15kb_byte_cap(self) -> None:
        huge_log = "\n".join(f"line-{idx:02d} " + ("<tag>&\"x\" " * 25) for idx in range(50))
        svg = gen_assets.build_terminal_svg("zsh — huge", "run-all --verbose", huge_log)
        raw_bytes = svg.encode("utf-8")
        self.assertLessEqual(len(raw_bytes), 15_000)
        self.assertIn("... (output truncated)", svg)
        ET.fromstring(svg)

    def test_cli_validation_warnings_and_clean_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Bad --accent values exit 2 without traceback
            for bad_accent in ("red", "", "123456", "#12345"):
                proc = run_py(
                    GEN_ASSETS,
                    ["banner", "--title", "Valid", "--accent", bad_accent, "--out-dir", str(tmp_dir / "b")],
                )
                self.assertEqual(proc.returncode, 2, f"Expected exit 2 for accent={bad_accent!r}")
                self.assertIn("Error:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

            # Missing --output-file exits 2 without traceback
            proc_term = run_py(
                GEN_ASSETS,
                ["terminal", "--output-file", str(tmp_dir / "does-not-exist.txt"), "--out", str(tmp_dir / "t.svg")],
            )
            self.assertEqual(proc_term.returncode, 2)
            self.assertIn("Error:", proc_term.stderr)
            self.assertNotIn("Traceback", proc_term.stderr)

            # >3 --tag flags emit Warning to stderr
            proc_warn = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "TagsWarn",
                    "--tag",
                    "A",
                    "--tag",
                    "B",
                    "--tag",
                    "C",
                    "--tag",
                    "D",
                    "--tag",
                    "E",
                    "--out-dir",
                    str(tmp_dir / "w"),
                ],
            )
            self.assertEqual(proc_warn.returncode, 0, proc_warn.stderr)
            self.assertIn("Warning: ignoring 2 extra --tag values (max 3).", proc_warn.stderr)

    def test_banner_prefix_path_traversal_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Path(tmp) / "sandbox"
            out_dir = sandbox / "out"
            for bad_prefix in ("../escape", "sub/banner", "..\\escape", ".", "..", ".hidden", "bad..name"):
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "banner",
                        "--title",
                        "PrefixGuard",
                        "--prefix",
                        bad_prefix,
                        "--out-dir",
                        str(out_dir),
                    ],
                )
                self.assertEqual(proc.returncode, 2, f"Expected exit 2 for prefix={bad_prefix!r}")
                self.assertIn("Error:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertFalse(sandbox.exists(), f"Unexpected files created for prefix={bad_prefix!r}")

            proc_ws = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "DefaultPrefix",
                    "--prefix",
                    "   ",
                    "--out-dir",
                    str(out_dir),
                ],
            )
            self.assertEqual(proc_ws.returncode, 0, proc_ws.stderr)
            self.assertTrue((out_dir / "banner-light.svg").is_file())
            self.assertTrue((out_dir / "banner-dark.svg").is_file())

    def test_terminal_cjk_display_width_wrapping_and_width_clamp_warning(self) -> None:
        cjk_65 = "一二三四五六七八九十" * 6 + "甲乙丙丁戊"
        self.assertEqual(len(cjk_65), 65)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_svg = tmp_dir / "term-cjk.svg"
            proc = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--title",
                    "zsh — cjk",
                    "--cmd",
                    "echo cjk",
                    "--output",
                    cjk_65,
                    "--width",
                    "880",
                    "--out",
                    str(out_svg),
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            root = assert_strict_svg_compliance(self, out_svg, max_bytes=15_000)
            out_rows = [
                el
                for el in root.iter(f"{SVG_NS}text")
                if el.attrib.get("x") == "24" and el.attrib.get("font-size") == "13.5" and el.text is not None
            ]
            self.assertGreaterEqual(len(out_rows), 2, f"Expected >= 2 wrapped CJK rows, got {len(out_rows)}")
            max_cols = max(32, int((880 - 48) / 8.6))
            for row in out_rows:
                cols = sum(gen_assets._mono_cols(ch) for ch in (row.text or ""))
                self.assertLessEqual(cols, max_cols, f"Row exceeded max_cols ({cols} > {max_cols}): {row.text!r}")
            self.assertEqual("".join((row.text or "").lstrip() for row in out_rows), cjk_65)

            low_svg = tmp_dir / "term-low.svg"
            proc_low = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--output",
                    "clamped low",
                    "--width",
                    "-50",
                    "--out",
                    str(low_svg),
                ],
            )
            self.assertEqual(proc_low.returncode, 0, proc_low.stderr)
            self.assertIn("Warning:", proc_low.stderr)
            self.assertIn("480", proc_low.stderr)
            low_root = assert_strict_svg_compliance(self, low_svg, max_bytes=15_000)
            self.assertEqual(low_root.attrib.get("width"), "480")
            self.assertTrue((low_root.attrib.get("viewBox") or "").startswith("0 0 480 "))

            hi_svg = tmp_dir / "term-hi.svg"
            proc_hi = run_py(
                GEN_ASSETS,
                [
                    "terminal",
                    "--output",
                    "clamped high",
                    "--width",
                    "2000",
                    "--out",
                    str(hi_svg),
                ],
            )
            self.assertEqual(proc_hi.returncode, 0, proc_hi.stderr)
            self.assertIn("Warning:", proc_hi.stderr)
            hi_root = assert_strict_svg_compliance(self, hi_svg, max_bytes=15_000)
            self.assertEqual(hi_root.attrib.get("width"), "1400")

    def test_banner_wide_uppercase_w55_no_pill_overlap(self) -> None:
        wide_title = "W" * 55
        with tempfile.TemporaryDirectory() as tmp:
            for preset in ("minimal-mono", "craft-badge"):
                out_dir = Path(tmp) / preset
                proc = run_py(
                    GEN_ASSETS,
                    [
                        "banner",
                        "--title",
                        wide_title,
                        "--tagline",
                        "Wide glyph pill boundary regression check.",
                        "--preset",
                        preset,
                        "--tag",
                        "TypeScript",
                        "--tag",
                        "Zero-Deps",
                        "--tag",
                        "MIT-License",
                        "--out-dir",
                        str(out_dir),
                    ],
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                root = assert_strict_svg_compliance(self, out_dir / "banner-light.svg", max_bytes=30_000)
                assert_strict_svg_compliance(self, out_dir / "banner-dark.svg", max_bytes=30_000)

                pill_xs = [
                    float(el.attrib["x"])
                    for el in root.iter(f"{SVG_NS}rect")
                    if el.attrib.get("height") == "30" and "x" in el.attrib
                ]
                self.assertEqual(len(pill_xs), 3)
                leftmost_pill_x = min(pill_xs)

                title_x = 82.0 if preset == "minimal-mono" else 150.0
                title_nodes = [
                    el
                    for el in root.iter(f"{SVG_NS}text")
                    if float(el.attrib.get("x", "-1")) == title_x and el.attrib.get("font-weight") == "700"
                ]
                self.assertEqual(len(title_nodes), 1)
                t_node = title_nodes[0]
                t_text = t_node.text or ""
                t_size = float(t_node.attrib["font-size"])
                self.assertTrue(t_text.endswith("..."), f"Expected ellipsis truncation in {preset}, got {t_text!r}")
                est_width = gen_assets.estimate_text_px(t_text, t_size, factor=0.62)
                self.assertLessEqual(
                    est_width,
                    leftmost_pill_x - title_x - 24.0,
                    f"{preset} W*55 est_width ({est_width:.1f}) leaves < 24px gutter before pill ({leftmost_pill_x:.1f})",
                )

    def test_find_browser_invalid_override_warns_and_falls_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            existing_dir = tmp_dir / "dir_not_browser"
            existing_dir.mkdir()
            bad_values = (str(existing_dir), "/nonexistent/browser.exe")

            for bad_val in bad_values:
                for mod_name, fn in (("gen_assets", gen_assets.find_browser), ("preview_render", preview_render.find_browser)):
                    buf = io.StringIO()
                    with mock.patch.dict(os.environ, {"REPO_CRAFT_BROWSER": bad_val}):
                        with contextlib.redirect_stderr(buf):
                            resolved = fn()
                    err_out = buf.getvalue()
                    self.assertIn("Warning:", err_out, f"{mod_name}.find_browser() missing warning for {bad_val!r}")
                    self.assertIn("is not a valid file", err_out)
                    self.assertNotEqual(resolved, bad_val)
                    if resolved is not None:
                        self.assertTrue(Path(resolved).is_file())

                out_png = tmp_dir / f"social-{abs(hash(bad_val))}.png"
                proc_soc = run_py(
                    GEN_ASSETS,
                    [
                        "social",
                        "--title",
                        "FallbackCheck",
                        "--out",
                        str(out_png),
                    ],
                    env_extra={"REPO_CRAFT_BROWSER": bad_val},
                )
                self.assertEqual(proc_soc.returncode, 0, proc_soc.stderr)
                self.assertIn("Warning:", proc_soc.stderr)
                assert_opaque_1280x640_png(self, out_png)

            with mock.patch.dict(os.environ, {"REPO_CRAFT_BROWSER": ""}):
                has_sys_browser = preview_render.find_browser() is not None
            if has_sys_browser:
                readme = tmp_dir / "README.md"
                readme.write_text("# Browser Fallback\n\nBody.\n", encoding="utf-8")
                proc_prev = run_py(
                    PREVIEW_RENDER,
                    [
                        str(readme),
                        "--themes",
                        "light",
                        "--screenshot",
                        "--out-dir",
                        str(tmp_dir / "prev"),
                    ],
                    env_extra={"REPO_CRAFT_BROWSER": str(existing_dir)},
                )
                self.assertEqual(proc_prev.returncode, 0, proc_prev.stderr)
                self.assertIn("Warning:", proc_prev.stderr)
                self.assertTrue((tmp_dir / "prev" / "preview-light.png").is_file())


class TestPreviewRenderRegressions(unittest.TestCase):
    def test_inline_gfm_entities_urls_parens_attrs_and_unclosed_tags(self) -> None:
        md = (
            "Copyright &copy; 2026 &mdash; &#x2764; &#123; &lt; &gt; &amp; &quot;\n\n"
            "[Search](https://example.com/search?a=1&b=2) and "
            "[Already](https://example.com/search?a=1&amp;b=2)\n\n"
            "[Wiki](https://en.wikipedia.org/wiki/Foo_(bar)) and [js](javascript:alert(1))\n\n"
            "[**Bold** label](https://example.com) and [**Bold** `code`](https://example.com/c)\n\n"
            '<img alt="1 > 0" src="https://example.com/a.png">\n\n'
            "<script>window.__unclosed = 1\n\n"
            "## Surviving Section\n\n"
            "Paragraph after unclosed script survives!\n\n"
            "Inline prefix <script>alert(1)\n\n"
            "Paragraph after inline unclosed script survives!\n\n"
            "<style>.unclosed { color: red;\n\n"
            "Paragraph after unclosed style survives!\n\n"
            "- Level 1\n"
            "  - Level 2\n"
            "    - Level 3\n"
            "  - Level 2b\n"
            "- Level 1b\n\n"
            "1. Step one\n"
            "   - Sub bullet\n"
            "2. Step two\n"
        )
        out_html = preview_render.render_markdown_to_sanitized_html(md, emulate_media="light")

        # Entities preserved without double-escaping
        for ent in ("&copy;", "&mdash;", "&#x2764;", "&#123;", "&lt;", "&gt;", "&amp;", "&quot;"):
            self.assertIn(ent, out_html)
        self.assertNotIn("&amp;copy;", out_html)
        self.assertNotIn("&amp;mdash;", out_html)

        # URL query strings escaped once (&amp;), never double-escaped (&amp;amp;)
        self.assertIn('href="https://example.com/search?a=1&amp;b=2"', out_html)
        self.assertNotIn("&amp;amp;", out_html)

        # Balanced parens with zero stray ')'
        self.assertIn('<a href="https://en.wikipedia.org/wiki/Foo_(bar)">Wiki</a>', out_html)
        self.assertIn("<a>js</a>", out_html)
        self.assertNotIn("js</a>)", out_html)
        self.assertNotIn("Wiki</a>)", out_html)

        # Inline emphasis/code inside link labels
        self.assertIn('<a href="https://example.com"><strong>Bold</strong> label</a>', out_html)
        self.assertIn('<a href="https://example.com/c"><strong>Bold</strong> <code>code</code></a>', out_html)

        # '>' inside quoted HTML attribute not split prematurely
        self.assertIn('<img alt="1 &gt; 0" src="https://example.com/a.png">', out_html)

        # Unclosed <script> / <style> did not eat following headings/paragraphs
        self.assertNotIn("<script", out_html.lower())
        self.assertNotIn("<style", out_html.lower())
        self.assertIn("Surviving Section", out_html)
        self.assertIn("Paragraph after unclosed script survives!", out_html)
        self.assertIn("Paragraph after inline unclosed script survives!", out_html)
        self.assertIn("Paragraph after unclosed style survives!", out_html)

        # 3-level nested <ul> tree + nested <ul> inside <ol>
        self.assertEqual(out_html.count("<ul>"), 4, f"Expected 4 <ul> tags:\n{out_html}")
        self.assertEqual(out_html.count("</ul>"), 4)
        self.assertEqual(out_html.count("<ol>"), 1)
        self.assertIn("<li>Level 2\n<ul>\n<li>Level 3</li>\n</ul></li>", out_html)
        self.assertIn("<li>Step one\n<ul>\n<li>Sub bullet</li>\n</ul></li>", out_html)

    def test_github_slug_parity_with_audit_readme(self) -> None:
        samples = [
            "Quick Start",
            "API Reference (v2.0)",
            "C++ & Rust Bindings",
            "🚀 Getting Started!",
            "**Bold** & *Italic* `Code` [Docs](https://example.com)",
            "![Icon](icon.png) Overview",
            "中文标题 2.0 — 快速开始",
            "snake_case_identifier",
            "~~Deprecated~~ Options",
            "1.2.3 Release Notes",
        ]
        for heading in samples:
            self.assertEqual(
                preview_render.github_slug(heading),
                audit_readme.github_slug(heading),
                f"Slug mismatch for {heading!r}",
            )

    def test_cli_errors_warnings_and_lf_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            readme = tmp_dir / "README.md"
            readme.write_text("# Hello\n\nBody.\n", encoding="utf-8")

            # Missing README exits 2
            p1 = run_py(PREVIEW_RENDER, [str(tmp_dir / "missing.md"), "--out-dir", str(tmp_dir / "o1")])
            self.assertEqual(p1.returncode, 2)
            self.assertIn("Error:", p1.stderr)
            self.assertNotIn("Traceback", p1.stderr)

            # Bogus --themes exits 2
            p2 = run_py(PREVIEW_RENDER, [str(readme), "--themes", "bogus", "--out-dir", str(tmp_dir / "o2")])
            self.assertEqual(p2.returncode, 2)
            self.assertIn("Error:", p2.stderr)
            self.assertNotIn("Traceback", p2.stderr)

            # REPO_CRAFT_BROWSER=none --screenshot exits 2
            p3 = run_py(
                PREVIEW_RENDER,
                [str(readme), "--screenshot", "--out-dir", str(tmp_dir / "o3")],
                env_extra={"REPO_CRAFT_BROWSER": "none"},
            )
            self.assertEqual(p3.returncode, 2)
            self.assertIn("Error:", p3.stderr)
            self.assertNotIn("Traceback", p3.stderr)

            # Out-of-range --viewport-height emits warning & HTML uses LF newlines
            out_ok = tmp_dir / "o4"
            p4 = run_py(
                PREVIEW_RENDER,
                [str(readme), "--themes", "light", "--viewport-height", "9999", "--out-dir", str(out_ok)],
            )
            self.assertEqual(p4.returncode, 0, p4.stderr)
            self.assertIn("Warning: clamping --viewport-height", p4.stderr)
            self.assertNotIn(b"\r\n", (out_ok / "preview-light.html").read_bytes())

    def test_utf16le_bom_chinese_readme_and_binary_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            utf16le_md = tmp_dir / "README_LE.md"
            utf16le_md.write_bytes("# 中文标题\r\n\r\n支持 **UTF-16LE BOM** 自动解码。\r\n".encode("utf-16"))
            out_le = tmp_dir / "out-le"
            p_le = run_py(PREVIEW_RENDER, [str(utf16le_md), "--themes", "light", "--out-dir", str(out_le)])
            self.assertEqual(p_le.returncode, 0, p_le.stderr)
            html_le = (out_le / "preview-light.html").read_text(encoding="utf-8")
            self.assertIn('<h1 id="中文标题">中文标题</h1>', html_le)
            self.assertNotIn("\ufffd", html_le)
            self.assertFalse(any(ord(ch) < 32 and ch not in ("\n", "\r", "\t") for ch in html_le))

            utf16be_md = tmp_dir / "README_BE.md"
            utf16be_md.write_bytes(b"\xfe\xff" + "# 中文标题\n\nUTF-16BE 正文。\n".encode("utf-16-be"))
            out_be = tmp_dir / "out-be"
            p_be = run_py(PREVIEW_RENDER, [str(utf16be_md), "--themes", "light", "--out-dir", str(out_be)])
            self.assertEqual(p_be.returncode, 0, p_be.stderr)
            self.assertIn('<h1 id="中文标题">中文标题</h1>', (out_be / "preview-light.html").read_text(encoding="utf-8"))

            bad_payloads = {
                "raw.bin": b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff\xfe\x00\x01",
                "utf32.md": b"\xff\xfe\x00\x00" + "# Bad UTF32\n".encode("utf-32-le"),
                "uneven16.md": b"\xff\xfe\x41",
                "bad_utf8.md": b"\x80\x81\xfe\xff",
            }
            for idx, (fname, payload) in enumerate(bad_payloads.items()):
                bad_path = tmp_dir / fname
                bad_path.write_bytes(payload)
                out_bad = tmp_dir / f"out-bad-{idx}"
                p_bad = run_py(PREVIEW_RENDER, [str(bad_path), "--themes", "light", "--out-dir", str(out_bad)])
                self.assertEqual(p_bad.returncode, 2, f"{fname} should exit 2, got {p_bad.returncode}")
                self.assertIn("Error:", p_bad.stderr)
                self.assertNotIn("Traceback", p_bad.stderr)
                self.assertFalse(out_bad.exists(), f"{fname} should not create output directory")

    def test_themes_deduplication_preserves_order_and_runs_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            readme = tmp_dir / "README.md"
            readme.write_text("# Theme Dedup\n\nBody.\n", encoding="utf-8")

            out_cli = tmp_dir / "cli-out"
            proc = run_py(
                PREVIEW_RENDER,
                [str(readme), "--themes", "light,LIGHT", "--out-dir", str(out_cli)],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out_lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            self.assertEqual(len(out_lines), 1, f"Expected 1 stdout line, got: {out_lines}")
            self.assertTrue(out_lines[0].startswith("[light]"))
            self.assertTrue((out_cli / "preview-light.html").is_file())

            def fake_capture(browser: str, html_path: Path, png_path: Path, **_: object) -> bool:
                png_path.write_bytes(b"fake-png")
                return True

            out_shot = tmp_dir / "shot-out"
            with (
                mock.patch.object(preview_render, "find_browser", return_value="mock-edge"),
                mock.patch.object(preview_render, "capture_html_screenshot", side_effect=fake_capture) as m_cap,
            ):
                res = preview_render.render_preview(
                    readme_path=readme,
                    out_dir=out_shot,
                    themes=["light", "LIGHT", "dark", "DARK", "Light"],
                    screenshot=True,
                )
            self.assertEqual(list(res.keys()), ["light", "dark"])
            self.assertEqual(m_cap.call_count, 2)

            out_single = tmp_dir / "shot-single"
            with (
                mock.patch.object(preview_render, "find_browser", return_value="mock-edge"),
                mock.patch.object(preview_render, "capture_html_screenshot", side_effect=fake_capture) as m_cap_single,
            ):
                res_single = preview_render.render_preview(
                    readme_path=readme,
                    out_dir=out_single,
                    themes=["light", "LIGHT"],
                    screenshot=True,
                )
            self.assertEqual(list(res_single.keys()), ["light"])
            self.assertEqual(m_cap_single.call_count, 1)

    def test_cjk_banner_cursor_spacing_and_craft_badge_width(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_th = tmp_dir / "th"
            p_th = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "视频知识库",
                    "--tagline",
                    "零 PyTorch 本地视频第二大脑：SQLite + ONNX 检索与 Obsidian 同步",
                    "--preset",
                    "terminal-hacker",
                    "--out-dir",
                    str(out_th),
                ],
            )
            self.assertEqual(p_th.returncode, 0, p_th.stderr)
            th_svg = (out_th / "banner-light.svg").read_text(encoding="utf-8")
            m_cur = re.search(r'<rect x="(\d+)" y="95" width="14"', th_svg)
            self.assertIsNotNone(m_cur)
            cursor_x = int(m_cur.group(1))
            self.assertLessEqual(cursor_x, 345, f"CJK cursor drifted too far right: x={cursor_x}")
            self.assertGreaterEqual(cursor_x, 305, f"CJK cursor too close/overlapping: x={cursor_x}")

            out_cb = tmp_dir / "cb"
            long_zh_tag = "零 PyTorch 本地视频第二大脑：SQLite FTS5 + ONNX 向量检索 + 原生 MCP 服务与 Obsidian 双向同步"
            p_cb = run_py(
                GEN_ASSETS,
                [
                    "banner",
                    "--title",
                    "视频知识库",
                    "--tagline",
                    long_zh_tag,
                    "--preset",
                    "craft-badge",
                    "--out-dir",
                    str(out_cb),
                ],
            )
            self.assertEqual(p_cb.returncode, 0, p_cb.stderr)
            cb_svg = (out_cb / "banner-light.svg").read_text(encoding="utf-8")
            # Without right tags, craft-badge should preserve far more than midpoint truncation
            self.assertIn("Obsidian", cb_svg)

    def test_terminal_delimiter_aware_wrapping_no_midword_splits(self) -> None:
        choices = "  {login,refresh,digest,whoami,status,courses,term,today,next,week,hw,hw-grades,hw-ls,hw-info,hw-questions,active,course-notice,wrong,exam,notice,progress,chapters,materials,download,pan,pan-dl,ics}"
        svg = gen_assets.build_terminal_svg("pwsh — xxt", "xxt --help", choices, width=880)
        self.assertIn("hw-info,", svg)
        self.assertIn("download,", svg)
        self.assertIn("pan-dl,", svg)
        self.assertNotIn("downloa</text>", svg)
        ET.fromstring(svg)

    def test_preview_expand_details_and_full_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            readme = tmp_dir / "README.md"
            readme.write_text(
                "# Expand Test\n\n<details>\n<summary>Gallery</summary>\n\nInside details.\n\n</details>\n",
                encoding="utf-8",
            )
            out_dir = tmp_dir / "out"
            captured_heights: list[int] = []

            def fake_capture(browser: str, html_path: Path, png_path: Path, **kwargs: object) -> bool:
                captured_heights.append(int(kwargs.get("viewport_height", 0)))
                png_path.write_bytes(b"fake-png")
                return True

            with (
                mock.patch.object(preview_render, "find_browser", return_value="mock-edge"),
                mock.patch.object(preview_render, "capture_html_screenshot", side_effect=fake_capture),
            ):
                res = preview_render.render_preview(
                    readme_path=readme,
                    out_dir=out_dir,
                    themes=["dark"],
                    screenshot=True,
                    expand_details=True,
                    full_page=True,
                )
            html_out = res["dark"]["html"].read_text(encoding="utf-8")
            self.assertIn("<details open>", html_out)
            self.assertEqual(len(captured_heights), 1)
            self.assertGreaterEqual(captured_heights[0], 1600)


if __name__ == "__main__":
    unittest.main()
