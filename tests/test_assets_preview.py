#!/usr/bin/env python3
"""Automated tests for scripts/gen_assets.py and scripts/preview_render.py."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
GEN_ASSETS = SCRIPTS_DIR / "gen_assets.py"
PREVIEW_RENDER = SCRIPTS_DIR / "preview_render.py"

SVG_NS = "{http://www.w3.org/2000/svg}"
EXPECTED_BANNER_DIMS = {
    "minimal-mono": (1280, 180),
    "product-studio": (1280, 300),
    "terminal-hacker": (1280, 260),
    "editorial-docs": (1280, 260),
    "craft-badge": (1200, 180),
}
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")


def run_py(script: Path, args: list[str], env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-B", str(script), *args],
        capture_output=True,
        text=True,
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


def assert_opaque_1280x640_png(tc: unittest.TestCase, png_path: Path) -> Image.Image:
    tc.assertTrue(png_path.is_file(), f"Missing PNG: {png_path}")
    size_bytes = png_path.stat().st_size
    tc.assertGreater(size_bytes, 1024, f"PNG unexpectedly tiny: {size_bytes} bytes")
    tc.assertLess(size_bytes, 1_048_576, f"PNG exceeds 1 MB GitHub limit: {size_bytes} bytes")

    img = Image.open(png_path)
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
    return img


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
                img = assert_opaque_1280x640_png(self, out_png)
                if theme == "dark":
                    # Bottom-right edge must match dark card canvas (no white viewport bleed)
                    br = img.convert("RGB").getpixel((1279, 639))
                    self.assertLess(sum(br) / 3, 60, f"Unexpected light bleed at BR corner for {preset}: {br}")
                img.close()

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
            img = assert_opaque_1280x640_png(self, out_png)
            img.close()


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

            with Image.open(light_png) as im_light, Image.open(dark_png) as im_dark:
                self.assertGreaterEqual(im_light.width, 800)
                self.assertGreaterEqual(im_dark.width, 800)
                # Top-left outer canvas pixel must be bright on light preview and dark on dark preview
                lr, lg, lb = im_light.convert("RGB").getpixel((5, 5))
                dr, dg, db = im_dark.convert("RGB").getpixel((5, 5))
                self.assertGreater((lr + lg + lb) / 3, 220, f"Expected light canvas, got {(lr, lg, lb)}")
                self.assertLess((dr + dg + db) / 3, 40, f"Expected dark canvas, got {(dr, dg, db)}")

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


if __name__ == "__main__":
    unittest.main()
