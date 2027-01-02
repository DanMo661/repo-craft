#!/usr/bin/env python3
"""Zero-Figma, auditable visual asset generator for GitHub repositories.

Generates:
  1. `banner`   - Light + Dark SVG hero banner pair across 5 anti-cookie-cutter presets
  2. `terminal` - Pure-SVG dark-chrome terminal showcase card (< 15 KB)
  3. `social`   - Exact 1280x640 opaque PNG Social Preview (< 1 MB) matching any preset

Requires only Python 3.10+ standard library. Uses auto-detected headless Edge/Chrome
and optional Pillow (PIL) for crisp PNG rasterization, with a pure-Pillow fallback.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont

    HAS_PIL = True
except ImportError:  # pragma: no cover - optional runtime fallback
    HAS_PIL = False

# Verified cross-OS system font stacks (Section 3.1 - zero external web fonts)
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
FONT_SERIF = "Georgia, 'Times New Roman', 'Liberation Serif', serif"

PRESET_NAMES = (
    "minimal-mono",
    "product-studio",
    "terminal-hacker",
    "editorial-docs",
    "craft-badge",
)

# Authoritative preset palettes & dimensions (Section 4)
PRESETS: dict[str, dict[str, Any]] = {
    "minimal-mono": {
        "banner_size": (1280, 180),
        "light": {
            "canvas": "#ffffff",
            "surface": "#f6f8fa",
            "border": "#d1d9e0",
            "fg_primary": "#111315",
            "fg_muted": "#59636e",
            "accent": "#d9381e",
            "accent_subtle": "#fff1ee",
        },
        "dark": {
            "canvas": "#0d1117",
            "surface": "#151b23",
            "border": "#3d444d",
            "fg_primary": "#f0f6fc",
            "fg_muted": "#8b949e",
            "accent": "#ff6b4a",
            "accent_subtle": "#2b1613",
        },
    },
    "product-studio": {
        "banner_size": (1280, 300),
        "light": {
            "canvas": "#ffffff",
            "surface": "#f4f7f9",
            "border": "#cfd8e3",
            "fg_primary": "#161c24",
            "fg_muted": "#526071",
            "accent": "#0d7490",
            "accent_subtle": "#e6f6fa",
        },
        "dark": {
            "canvas": "#0d1117",
            "surface": "#131a22",
            "border": "#2f3b49",
            "fg_primary": "#eef3f8",
            "fg_muted": "#91a0b0",
            "accent": "#22d3ee",
            "accent_subtle": "#0e2a33",
        },
    },
    "terminal-hacker": {
        "banner_size": (1280, 260),
        "light": {
            "canvas": "#ffffff",
            "surface": "#f6f8fa",
            "border": "#d1d9e0",
            "fg_primary": "#1f2328",
            "fg_muted": "#59636e",
            "accent": "#1a7f37",
            "accent_alt": "#9a6700",
            "accent_subtle": "#dafbe1",
            "term_bg": "#0d1117",
            "term_bar": "#161b22",
            "term_border": "#30363d",
            "term_fg": "#e6edf3",
            "term_muted": "#8b949e",
            "term_green": "#3fb950",
            "term_amber": "#d29922",
        },
        "dark": {
            "canvas": "#0d1117",
            "surface": "#151b23",
            "border": "#3d444d",
            "fg_primary": "#f0f6fc",
            "fg_muted": "#8b949e",
            "accent": "#3fb950",
            "accent_alt": "#d29922",
            "accent_subtle": "#132b1c",
            "term_bg": "#0d1117",
            "term_bar": "#161b22",
            "term_border": "#30363d",
            "term_fg": "#e6edf3",
            "term_muted": "#8b949e",
            "term_green": "#3fb950",
            "term_amber": "#d29922",
        },
    },
    "editorial-docs": {
        "banner_size": (1280, 260),
        "light": {
            "canvas": "#ffffff",
            "surface": "#faf8f5",
            "border": "#ddd8ce",
            "fg_primary": "#1c1f24",
            "fg_muted": "#5c6169",
            "accent": "#1f5c44",
            "accent_subtle": "#ebf5f0",
        },
        "dark": {
            "canvas": "#0d1117",
            "surface": "#141920",
            "border": "#343c47",
            "fg_primary": "#eceff4",
            "fg_muted": "#949ca8",
            "accent": "#4fb286",
            "accent_subtle": "#132a21",
        },
    },
    "craft-badge": {
        "banner_size": (1200, 180),
        "light": {
            "canvas": "#ffffff",
            "surface": "#f6f8fa",
            "border": "#d1d9e0",
            "fg_primary": "#1f2328",
            "fg_muted": "#59636e",
            "accent": "#c2590a",
            "accent_subtle": "#fef6ec",
        },
        "dark": {
            "canvas": "#0d1117",
            "surface": "#151b23",
            "border": "#3d444d",
            "fg_primary": "#f0f6fc",
            "fg_muted": "#9198a1",
            "accent": "#f59e0b",
            "accent_subtle": "#2b2010",
        },
    },
}

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
XML_INVALID_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
BANNER_PREFIX_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def xml_escape(text: str) -> str:
    """Escape text safely for XML text nodes and attribute values."""
    cleaned = XML_INVALID_CTRL_RE.sub("", text)
    return html.escape(cleaned, quote=True)


def strip_ansi(text: str) -> str:
    """Remove ANSI CSI escape sequences from terminal output."""
    return ANSI_RE.sub("", text)


def normalize_hex(color: str) -> str:
    """Validate and normalize #RGB or #RRGGBB hex strings."""
    c = color.strip()
    if not HEX_COLOR_RE.match(c):
        raise ValueError(f"Invalid hex color: {color!r} (expected #RRGGBB or #RGB)")
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c.lower()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    c = normalize_hex(hex_color)
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        max(0, min(255, rgb[0])),
        max(0, min(255, rgb[1])),
        max(0, min(255, rgb[2])),
    )


def blend_hex(fg_hex: str, bg_hex: str, alpha: float) -> str:
    """Blend fg over bg by alpha in [0, 1] to produce an opaque hex tint."""
    fr, fg, fb = hex_to_rgb(fg_hex)
    br, bg, bb = hex_to_rgb(bg_hex)
    r = round(fr * alpha + br * (1.0 - alpha))
    g = round(fg * alpha + bg * (1.0 - alpha))
    b = round(fb * alpha + bb * (1.0 - alpha))
    return rgb_to_hex((r, g, b))


def get_palette(preset: str, theme: str, accent: str | None = None) -> dict[str, str]:
    """Return palette dict for preset + theme, with optional accent override."""
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset!r}. Choose from {', '.join(PRESET_NAMES)}")
    if theme not in ("light", "dark"):
        raise ValueError(f"Unknown theme: {theme!r}. Choose 'light' or 'dark'")
    pal = dict(PRESETS[preset][theme])
    if accent is not None:
        norm = normalize_hex(accent)
        pal["accent"] = norm
        tint_alpha = 0.12 if theme == "light" else 0.20
        pal["accent_subtle"] = blend_hex(norm, pal["surface"], tint_alpha)
        if "term_green" in pal:
            pal["term_green"] = norm
    return pal


def visual_units(text: str) -> float:
    """Estimate character width units for proportional, bold uppercase, and CJK display text."""
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E7F or unicodedata.east_asian_width(ch) in ("W", "F"):
            # ~1.00-1.04x font_size when multiplied by typical factor 0.62-0.64
            total += 1.62
        elif ch in "WM":
            total += 1.65
        elif ch in "@%":
            total += 1.5
        elif ch in "IJL":
            total += 0.65
        elif "A" <= ch <= "Z":
            total += 1.22
        elif ch in "iljt1.,;:'!| ":
            total += 0.52
        elif ch in "mw#&":
            total += 1.25
        else:
            total += 1.0
    return total


def estimate_text_px(text: str, font_size: float, factor: float = 0.62) -> float:
    return visual_units(text) * font_size * factor


def fit_font_size(text: str, base_size: int, max_width: float, min_size: int = 24, factor: float = 0.62) -> int:
    """Shrink font size smoothly if text would exceed max_width."""
    est = estimate_text_px(text, base_size, factor=factor)
    if est <= max_width or est <= 0:
        return base_size
    scaled = int(base_size * (max_width / est))
    return max(min_size, min(base_size, scaled))


def truncate_to_width(text: str, font_size: float, max_width: float, factor: float = 0.60) -> str:
    """Truncate text cleanly with ellipsis if it exceeds max_width."""
    if estimate_text_px(text, font_size, factor=factor) <= max_width:
        return text
    out = []
    budget = max_width - font_size * factor * 2.2
    used = 0.0
    for ch in text:
        step = visual_units(ch) * font_size * factor
        if used + step > budget:
            break
        out.append(ch)
        used += step
    return "".join(out).rstrip() + "..."


def _validate_non_empty_title(title: str) -> str:
    if not title or not title.strip():
        raise ValueError("--title must be non-empty.")
    return title.strip()


def _warn_extra_tags(tags: list[str] | None, limit: int = 3) -> None:
    if not tags:
        return
    non_empty = [t for t in tags if t.strip()]
    if len(non_empty) > limit:
        extra = len(non_empty) - limit
        print(f"Warning: ignoring {extra} extra --tag values (max {limit}).", file=sys.stderr)


def pill_width(label: str, font_size: float = 13.0, pad_x: int = 28) -> int:
    """Conservative pill box width per Section 3.1 typography safety rule."""
    # Guarantee at least len(text) * font_size * 0.65 + 28 for ASCII, plus extra for wide chars
    u = max(float(len(label)), visual_units(label))
    return int(round(u * font_size * 0.65 + pad_x))


def clean_tags(tags: list[str] | None, limit: int = 3) -> list[str]:
    if not tags:
        return []
    result: list[str] = []
    for raw in tags:
        t = raw.strip()
        if t:
            result.append(t[:28])
        if len(result) >= limit:
            break
    return result


# ---------------------------------------------------------------------------
# 1. BANNER SVG GENERATORS (5 Distinct Anti-Cookie-Cutter Presets)
# ---------------------------------------------------------------------------


def _render_banner_minimal_mono(
    title: str,
    tagline: str,
    tags: list[str],
    pal: dict[str, str],
    theme: str,
) -> str:
    w, h = 1280, 180
    uid = f"rc-{theme}-mm"

    # Right-aligned crisp Swiss metadata tags placed first so title width respects pill boundary
    tag_elems: list[str] = []
    right_cursor = w - 48
    for tag in reversed(tags):
        pw = pill_width(tag, font_size=12.5, pad_x=26)
        x = right_cursor - pw
        y = 74
        tag_elems.append(
            f'  <rect x="{x}" y="{y}" width="{pw}" height="30" rx="4" '
            f'fill="{pal["canvas"]}" stroke="{pal["border"]}" stroke-width="1"/>'
        )
        tag_elems.append(
            f'  <text x="{x + pw / 2:.1f}" y="{y + 19.5:.1f}" text-anchor="middle" '
            f'fill="{pal["fg_muted"]}" font-family="{FONT_MONO}" font-size="12.5" font-weight="500">'
            f"{xml_escape(tag)}</text>"
        )
        right_cursor = x - 10

    title_x = 82
    avail_w = max(160.0, right_cursor - title_x - 24)
    title_size = fit_font_size(title, 44, max_width=avail_w, min_size=28, factor=0.62)
    display_title = truncate_to_width(title, title_size, max_width=avail_w, factor=0.62)
    safe_tag = truncate_to_width(tagline, 18, max_width=avail_w) if tagline else ""

    title_y = 92 if safe_tag else 104
    tagline_svg = ""
    if safe_tag:
        tagline_svg = (
            f'  <text x="82" y="132" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="18" font-weight="400">{xml_escape(safe_tag)}</text>\n'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}'
        f'{(" — " + xml_escape(tagline)) if tagline else ""}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} minimal-mono header banner for {xml_escape(title)}</desc>\n'
        f"  <defs>\n"
        f'    <pattern id="{uid}-grid" width="40" height="40" patternUnits="userSpaceOnUse">\n'
        f'      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="{pal["border"]}" stroke-opacity="0.32" stroke-width="1"/>\n'
        f"    </pattern>\n"
        f"  </defs>\n"
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
        f'fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" fill="url(#{uid}-grid)"/>\n'
        # Swiss vermilion vertical hairline bar + registration dot
        f'  <rect x="48" y="44" width="4" height="92" rx="2" fill="{pal["accent"]}"/>\n'
        f'  <circle cx="50" cy="30" r="3" fill="{pal["accent"]}"/>\n'
        # Crisp architectural baseline accent rule
        f'  <line x1="82" y1="152" x2="{w - 48}" y2="152" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <line x1="82" y1="152" x2="180" y2="152" stroke="{pal["accent"]}" stroke-width="2"/>\n'
        f'  <text x="82" y="{title_y}" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
        f'font-size="{title_size}" font-weight="700" letter-spacing="-1.1">{xml_escape(display_title)}</text>\n'
        f"{tagline_svg}"
        + ("\n".join(tag_elems) + "\n" if tag_elems else "")
        + "</svg>\n"
    )


def _render_banner_product_studio(
    title: str,
    tagline: str,
    tags: list[str],
    pal: dict[str, str],
    theme: str,
) -> str:
    w, h = 1280, 300
    uid = f"rc-{theme}-ps"
    avail_w = 860.0
    title_size = fit_font_size(title, 52, max_width=avail_w, min_size=28, factor=0.62)
    display_title = truncate_to_width(title, title_size, max_width=avail_w, factor=0.62)
    safe_tag = truncate_to_width(tagline, 20, max_width=880) if tagline else ""

    # Subtle metadata pills row
    pill_elems: list[str] = []
    px_cursor = 216
    py = 214
    for tag in tags:
        pw = pill_width(tag, font_size=13.5, pad_x=28)
        if px_cursor + pw > w - 64:
            break
        pill_elems.append(
            f'  <rect x="{px_cursor}" y="{py}" width="{pw}" height="32" rx="16" '
            f'fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-opacity="0.45" stroke-width="1"/>'
        )
        pill_elems.append(
            f'  <text x="{px_cursor + pw / 2:.1f}" y="{py + 20.5:.1f}" text-anchor="middle" '
            f'fill="{pal["accent"]}" font-family="{FONT_SANS}" font-size="13.5" font-weight="600">'
            f"{xml_escape(tag)}</text>"
        )
        px_cursor += pw + 12

    title_y = 136 if (safe_tag or tags) else 166
    tagline_y = 180
    tagline_svg = ""
    if safe_tag:
        tagline_svg = (
            f'  <text x="216" y="{tagline_y}" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="20" font-weight="400">{xml_escape(safe_tag)}</text>\n'
        )

    # Geometric isometric/architectural studio emblem at (64, 92) size 116x116
    emblem = (
        f'  <g transform="translate(64, 92)">\n'
        f'    <rect x="0" y="0" width="116" height="116" rx="24" '
        f'fill="{pal["accent_subtle"]}" stroke="{pal["border"]}" stroke-width="1.2"/>\n'
        f'    <rect x="12" y="12" width="92" height="92" rx="16" '
        f'fill="{pal["canvas"]}" stroke="{pal["accent"]}" stroke-opacity="0.35" stroke-width="1"/>\n'
        f'    <polygon points="58,24 88,41 88,75 58,92 28,75 28,41" '
        f'fill="none" stroke="{pal["accent"]}" stroke-width="2.5" stroke-linejoin="round"/>\n'
        f'    <polyline points="28,41 58,58 88,41" fill="none" stroke="{pal["accent"]}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'    <line x1="58" y1="58" x2="58" y2="92" stroke="{pal["accent"]}" stroke-width="2.2"/>\n'
        f'    <circle cx="58" cy="58" r="5" fill="{pal["accent"]}"/>\n'
        f"  </g>\n"
    )

    # Architectural framing lines in top-right corner
    corner_deco = (
        f'  <g opacity="0.55">\n'
        f'    <line x1="1120" y1="36" x2="1232" y2="36" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'    <line x1="1232" y1="36" x2="1232" y2="112" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'    <rect x="1224" y="28" width="16" height="16" rx="3" fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-width="1.2"/>\n'
        f'    <line x1="1164" y1="264" x2="1232" y2="264" stroke="{pal["accent"]}" stroke-width="2" stroke-linecap="round"/>\n'
        f"  </g>\n"
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}'
        f'{(" — " + xml_escape(tagline)) if tagline else ""}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} product-studio hero banner for {xml_escape(title)}</desc>\n'
        f"  <defs>\n"
        f'    <pattern id="{uid}-dots" width="24" height="24" patternUnits="userSpaceOnUse">\n'
        f'      <circle cx="2" cy="2" r="1.15" fill="{pal["border"]}" fill-opacity="0.72"/>\n'
        f"    </pattern>\n"
        f"  </defs>\n"
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
        f'fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" fill="url(#{uid}-dots)"/>\n'
        f"{corner_deco}"
        f"{emblem}"
        f'  <text x="216" y="{title_y}" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
        f'font-size="{title_size}" font-weight="700" letter-spacing="-1.2">{xml_escape(display_title)}</text>\n'
        f"{tagline_svg}"
        + ("\n".join(pill_elems) + "\n" if pill_elems else "")
        + "</svg>\n"
    )


def _render_banner_terminal_hacker(
    title: str,
    tagline: str,
    tags: list[str],
    pal: dict[str, str],
    theme: str,
) -> str:
    w, h = 1280, 260
    uid = f"rc-{theme}-th"
    avail_w = 860.0
    title_size = fit_font_size(title, 40, max_width=avail_w, min_size=24, factor=0.64)
    display_title = truncate_to_width(title, title_size, max_width=avail_w, factor=0.64)
    safe_tag = truncate_to_width(tagline, 18, max_width=920, factor=0.62) if tagline else ""

    # Flags rendered in ANSI amber inside terminal chrome
    flag_parts: list[str] = []
    fx = 92
    fy = 186
    for tag in tags:
        flag_text = tag if tag.startswith("--") else f"--{tag.lower().replace(' ', '-')}"
        pw = pill_width(flag_text, font_size=13.0, pad_x=24)
        if fx + pw > w - 80:
            break
        flag_parts.append(
            f'  <rect x="{fx}" y="{fy}" width="{pw}" height="28" rx="5" '
            f'fill="{pal["term_bar"]}" stroke="{pal["term_border"]}" stroke-width="1"/>'
        )
        flag_parts.append(
            f'  <text x="{fx + pw / 2:.1f}" y="{fy + 18.5:.1f}" text-anchor="middle" '
            f'fill="{pal["term_amber"]}" font-family="{FONT_MONO}" font-size="13" font-weight="500">'
            f"{xml_escape(flag_text)}</text>"
        )
        fx += pw + 10

    tagline_line = ""
    if safe_tag:
        tagline_line = (
            f'  <text x="92" y="166" fill="{pal["term_muted"]}" font-family="{FONT_MONO}" '
            f'font-size="17" font-weight="400"># {xml_escape(safe_tag)}</text>\n'
        )

    # Cursor block right after title
    cursor_x = min(w - 84, int(108 + estimate_text_px(display_title, title_size, factor=0.64) + 12))

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}'
        f'{(" — " + xml_escape(tagline)) if tagline else ""}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} terminal-hacker hero banner for {xml_escape(title)}</desc>\n'
        f"  <defs>\n"
        f'    <clipPath id="{uid}-winclip">\n'
        f'      <rect x="32" y="24" width="{w - 64}" height="{h - 48}" rx="12"/>\n'
        f"    </clipPath>\n"
        f"  </defs>\n"
        # Outer Primer-framed light/dark mat
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
        f'fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <rect x="14" y="96" width="4" height="68" rx="2" fill="{pal["accent"]}"/>\n'
        f'  <rect x="{w - 18}" y="96" width="4" height="68" rx="2" fill="{pal["accent"]}" fill-opacity="0.45"/>\n'
        # Inner authentic dark terminal chrome window
        f'  <g clip-path="url(#{uid}-winclip)">\n'
        f'    <rect x="32" y="24" width="{w - 64}" height="{h - 48}" fill="{pal["term_bg"]}"/>\n'
        f'    <rect x="32" y="24" width="{w - 64}" height="36" fill="{pal["term_bar"]}"/>\n'
        f'    <line x1="32" y1="60" x2="{w - 32}" y2="60" stroke="{pal["term_border"]}" stroke-width="1"/>\n'
        f"  </g>\n"
        f'  <rect x="32.5" y="24.5" width="{w - 65}" height="{h - 49}" rx="12" '
        f'fill="none" stroke="{pal["term_border"]}" stroke-width="1"/>\n'
        # Titlebar window dots + session label
        f'  <circle cx="54" cy="42" r="5" fill="#ff5f56" fill-opacity="0.82"/>\n'
        f'  <circle cx="72" cy="42" r="5" fill="#ffbd2e" fill-opacity="0.82"/>\n'
        f'  <circle cx="90" cy="42" r="5" fill="#27c93f" fill-opacity="0.82"/>\n'
        f'  <text x="{w / 2:.1f}" y="46" text-anchor="middle" fill="{pal["term_muted"]}" '
        f'font-family="{FONT_MONO}" font-size="12.5">zsh — {xml_escape(truncate_to_width(title, 12.5, max_width=420))}</text>\n'
        # Command prompt motif
        f'  <text x="64" y="126" fill="{pal["term_green"]}" font-family="{FONT_MONO}" '
        f'font-size="{title_size}" font-weight="700">$</text>\n'
        f'  <text x="108" y="126" fill="{pal["term_fg"]}" font-family="{FONT_MONO}" '
        f'font-size="{title_size}" font-weight="700" letter-spacing="-0.5">{xml_escape(display_title)}</text>\n'
        f'  <rect x="{cursor_x}" y="{126 - int(title_size * 0.78)}" width="14" height="{int(title_size * 0.88)}" '
        f'rx="2" fill="{pal["term_green"]}" fill-opacity="0.75"/>\n'
        f"{tagline_line}"
        + ("\n".join(flag_parts) + "\n" if flag_parts else "")
        + "</svg>\n"
    )


def _render_banner_editorial_docs(
    title: str,
    tagline: str,
    tags: list[str],
    pal: dict[str, str],
    theme: str,
) -> str:
    w, h = 1280, 260
    uid = f"rc-{theme}-ed"
    avail_w = 820.0
    title_size = fit_font_size(title, 48, max_width=avail_w, min_size=28, factor=0.60)
    display_title = truncate_to_width(title, title_size, max_width=avail_w, factor=0.60)
    safe_tag = truncate_to_width(tagline, 19, max_width=820) if tagline else ""

    eyebrow = tags[0].upper() if tags else "DOCUMENTATION"
    extra_tags = tags[1:] if len(tags) > 1 else []

    extra_svg: list[str] = []
    if extra_tags:
        cx = 72
        for t in extra_tags:
            pw = pill_width(t, font_size=12.5, pad_x=24)
            extra_svg.append(
                f'  <rect x="{cx}" y="204" width="{pw}" height="26" rx="4" '
                f'fill="{pal["accent_subtle"]}" stroke="{pal["border"]}" stroke-width="1"/>'
            )
            extra_svg.append(
                f'  <text x="{cx + pw / 2:.1f}" y="221" text-anchor="middle" '
                f'fill="{pal["accent"]}" font-family="{FONT_SANS}" font-size="12.5" font-weight="600">'
                f"{xml_escape(t)}</text>"
            )
            cx += pw + 10

    # Understated architectural drafting/folio geometric motif on right
    folio_motif = (
        f'  <g transform="translate(1010, 38)" opacity="0.72">\n'
        f'    <rect x="0" y="0" width="206" height="184" rx="4" fill="none" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'    <line x1="0" y1="44" x2="206" y2="44" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'    <line x1="68" y1="0" x2="68" y2="184" stroke="{pal["border"]}" stroke-width="1" stroke-dasharray="3 4"/>\n'
        f'    <circle cx="137" cy="114" r="46" fill="none" stroke="{pal["accent"]}" stroke-opacity="0.55" stroke-width="1.3"/>\n'
        f'    <circle cx="137" cy="114" r="24" fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-width="1.3"/>\n'
        f'    <line x1="86" y1="114" x2="188" y2="114" stroke="{pal["accent"]}" stroke-opacity="0.45" stroke-width="1"/>\n'
        f'    <line x1="137" y1="62" x2="137" y2="166" stroke="{pal["accent"]}" stroke-opacity="0.45" stroke-width="1"/>\n'
        f'    <rect x="16" y="16" width="36" height="10" rx="2" fill="{pal["accent"]}" fill-opacity="0.6"/>\n'
        f"  </g>\n"
    )

    tagline_svg = ""
    if safe_tag:
        tagline_svg = (
            f'  <text x="72" y="180" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="19" font-weight="400">{xml_escape(safe_tag)}</text>\n'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}'
        f'{(" — " + xml_escape(tagline)) if tagline else ""}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} editorial-docs header banner for {xml_escape(title)}</desc>\n'
        f"  <defs>\n"
        f'    <clipPath id="{uid}-cardclip">\n'
        f'      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15"/>\n'
        f"    </clipPath>\n"
        f"  </defs>\n"
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
        f'fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        # Calm forest pine top architectural accent bar inside clipped card
        f'  <g clip-path="url(#{uid}-cardclip)">\n'
        f'    <rect x="0" y="0" width="{w}" height="5" fill="{pal["accent"]}"/>\n'
        f"  </g>\n"
        f"{folio_motif}"
        # Tracked uppercase category tag
        f'  <text x="72" y="64" fill="{pal["accent"]}" font-family="{FONT_SANS}" '
        f'font-size="12.5" font-weight="700" letter-spacing="2.2">{xml_escape(eyebrow)}</text>\n'
        # Editorial serif headline
        f'  <text x="72" y="124" fill="{pal["fg_primary"]}" font-family="{FONT_SERIF}" '
        f'font-size="{title_size}" font-weight="700" letter-spacing="-0.4">{xml_escape(display_title)}</text>\n'
        # Editorial hairline rule between display title and subtitle
        f'  <line x1="72" y1="146" x2="948" y2="146" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <line x1="72" y1="146" x2="156" y2="146" stroke="{pal["accent"]}" stroke-width="2"/>\n'
        f"{tagline_svg}"
        + ("\n".join(extra_svg) + "\n" if extra_svg else "")
        + "</svg>\n"
    )


def _render_banner_craft_badge(
    title: str,
    tagline: str,
    tags: list[str],
    pal: dict[str, str],
    theme: str,
) -> str:
    w, h = 1200, 180
    uid = f"rc-{theme}-cb"

    # Balanced flat-square maker pills aligned right, computed first for title width budget
    pill_elems: list[str] = []
    right_cursor = w - 48
    for tag in reversed(tags):
        pw = pill_width(tag, font_size=12.5, pad_x=24)
        x = right_cursor - pw
        y = 75
        pill_elems.append(
            f'  <rect x="{x}" y="{y}" width="{pw}" height="30" rx="5" '
            f'fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-opacity="0.55" stroke-width="1"/>'
        )
        pill_elems.append(
            f'  <text x="{x + pw / 2:.1f}" y="{y + 19.5:.1f}" text-anchor="middle" '
            f'fill="{pal["accent"]}" font-family="{FONT_MONO}" font-size="12.5" font-weight="600">'
            f"{xml_escape(tag)}</text>"
        )
        right_cursor = x - 10

    title_x = 150
    avail_w = max(160.0, right_cursor - title_x - 24)
    title_size = fit_font_size(title, 40, max_width=avail_w, min_size=24, factor=0.62)
    display_title = truncate_to_width(title, title_size, max_width=avail_w, factor=0.62)
    safe_tag = truncate_to_width(tagline, 17.5, max_width=avail_w) if tagline else ""

    title_y = 86 if safe_tag else 104
    tagline_svg = ""
    if safe_tag:
        tagline_svg = (
            f'  <text x="150" y="122" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="17.5" font-weight="400">{xml_escape(safe_tag)}</text>\n'
        )

    # Craft Ochre squircle emblem (72x72) with crisp white geometric mark
    emblem = (
        f'  <g transform="translate(52, 54)">\n'
        f'    <rect x="0" y="0" width="72" height="72" rx="16" fill="{pal["accent"]}"/>\n'
        f'    <rect x="6" y="6" width="60" height="60" rx="11" fill="none" stroke="#ffffff" stroke-opacity="0.28" stroke-width="1.2"/>\n'
        f'    <polygon points="36,15 54,36 36,57 18,36" fill="none" stroke="#ffffff" stroke-width="3" stroke-linejoin="round"/>\n'
        f'    <rect x="30" y="30" width="12" height="12" rx="2" fill="#ffffff"/>\n'
        f"  </g>\n"
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}'
        f'{(" — " + xml_escape(tagline)) if tagline else ""}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} craft-badge utility header for {xml_escape(title)}</desc>\n'
        f"  <defs>\n"
        f'    <pattern id="{uid}-diag" width="16" height="16" patternUnits="userSpaceOnUse">\n'
        f'      <path d="M 0 16 L 16 0" fill="none" stroke="{pal["border"]}" stroke-opacity="0.22" stroke-width="1"/>\n'
        f"    </pattern>\n"
        f"  </defs>\n"
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" '
        f'fill="{pal["surface"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" fill="url(#{uid}-diag)"/>\n'
        f'  <rect x="20" y="20" width="{w - 40}" height="{h - 40}" rx="10" '
        f'fill="{pal["canvas"]}" stroke="{pal["border"]}" stroke-width="1"/>\n'
        f"{emblem}"
        f'  <text x="150" y="{title_y}" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
        f'font-size="{title_size}" font-weight="700" letter-spacing="-0.8">{xml_escape(display_title)}</text>\n'
        f"{tagline_svg}"
        + ("\n".join(pill_elems) + "\n" if pill_elems else "")
        + "</svg>\n"
    )


def build_banner_svg(
    title: str,
    tagline: str,
    preset: str,
    theme: str,
    tags: list[str] | None = None,
    accent: str | None = None,
) -> str:
    clean_title = _validate_non_empty_title(title)
    pal = get_palette(preset, theme, accent=accent)
    cleaned_tags = clean_tags(tags, limit=3)
    builders = {
        "minimal-mono": _render_banner_minimal_mono,
        "product-studio": _render_banner_product_studio,
        "terminal-hacker": _render_banner_terminal_hacker,
        "editorial-docs": _render_banner_editorial_docs,
        "craft-badge": _render_banner_craft_badge,
    }
    svg = builders[preset](clean_title, tagline, cleaned_tags, pal, theme)
    # Self-audit: guarantee valid XML
    ET.fromstring(svg)
    return svg


def _detect_repo_root(start_dir: Path, max_levels: int = 6) -> Path | None:
    cur = start_dir.resolve()
    for _ in range(max_levels + 1):
        if any((cur / marker).exists() for marker in (".git", "README.md", "SKILL.md")):
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def _safe_relative_posix(
    file_path: Path,
    raw_out_dir: str,
    repo_root: str | Path | None = None,
) -> str:
    """Compute a repo-safe relative POSIX path without drive letters or '..' leaks."""
    raw_posix = raw_out_dir.replace("\\", "/")
    p_raw = Path(raw_out_dir)
    if not p_raw.is_absolute():
        base = raw_posix.rstrip("/")
        while base.startswith("./"):
            base = base[2:]
        if not base or base == ".":
            return file_path.name
        return f"{base}/{file_path.name}"

    resolved_file = file_path.resolve()
    if repo_root is not None:
        try:
            return resolved_file.relative_to(Path(repo_root).resolve()).as_posix()
        except ValueError:
            pass

    try:
        return resolved_file.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        pass

    detected_root = _detect_repo_root(resolved_file.parent, max_levels=6)
    if detected_root is not None:
        try:
            return resolved_file.relative_to(detected_root).as_posix()
        except ValueError:
            pass

    return file_path.name


def _validate_banner_prefix(raw_prefix: str) -> str:
    prefix = raw_prefix.strip()
    if not prefix:
        return "banner"
    if (
        "/" in prefix
        or "\\" in prefix
        or ".." in prefix
        or "\x00" in prefix
        or prefix in (".", "..")
        or Path(prefix).name != prefix
        or not BANNER_PREFIX_RE.match(prefix)
    ):
        raise ValueError(
            f"Invalid --prefix {raw_prefix!r}: must be a plain filename stem without path separators or '..'."
        )
    return prefix


def cmd_banner(args: argparse.Namespace) -> int:
    title = _validate_non_empty_title(args.title)
    prefix = _validate_banner_prefix(args.prefix)
    _warn_extra_tags(args.tag)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    light_path = out_dir / f"{prefix}-light.svg"
    dark_path = out_dir / f"{prefix}-dark.svg"

    light_svg = build_banner_svg(
        title=title,
        tagline=args.tagline,
        preset=args.preset,
        theme="light",
        tags=args.tag,
        accent=args.accent,
    )
    dark_svg = build_banner_svg(
        title=title,
        tagline=args.tagline,
        preset=args.preset,
        theme="dark",
        tags=args.tag,
        accent=args.accent,
    )

    light_path.write_text(light_svg, encoding="utf-8", newline="\n")
    dark_path.write_text(dark_svg, encoding="utf-8", newline="\n")

    rel_dark = _safe_relative_posix(dark_path, args.out_dir, repo_root=args.repo_root)
    rel_light = _safe_relative_posix(light_path, args.out_dir, repo_root=args.repo_root)
    alt = f"{title} — {args.tagline}" if args.tagline else f"{title} banner"

    print(
        f"Generated {args.preset} banner pair:\n"
        f"  Light: {light_path} ({len(light_svg.encode('utf-8'))} bytes)\n"
        f"  Dark:  {dark_path} ({len(dark_svg.encode('utf-8'))} bytes)\n"
    )
    print("Ready-to-paste <picture> HTML snippet:")
    print(
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="{xml_escape(rel_dark)}">\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="{xml_escape(rel_light)}">\n'
        f'  <img alt="{xml_escape(alt)}" src="{xml_escape(rel_light)}" width="100%">\n'
        "</picture>"
    )
    return 0


# ---------------------------------------------------------------------------
# 2. PURE-SVG TERMINAL CARD GENERATOR
# ---------------------------------------------------------------------------


def _mono_cols(ch: str) -> int:
    """Return monospace display column width for a character (East Asian W/F = 2, others = 1)."""
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def _mono_width(text: str) -> int:
    """Return total monospace display columns for a string."""
    return sum(_mono_cols(ch) for ch in text)


def _slice_by_cols(text: str, max_cols: int) -> tuple[str, str]:
    """Split text at the largest prefix whose display columns <= max_cols."""
    cols = 0
    split_idx = 0
    for idx, ch in enumerate(text):
        w = _mono_cols(ch)
        if cols + w > max_cols:
            break
        cols += w
        split_idx = idx + 1
    if split_idx == 0 and text:
        split_idx = 1
    return text[:split_idx], text[split_idx:]


def _find_space_break(fit: str, min_cols: int) -> int:
    """Return rightmost space index in fit at >= min_cols display columns, or -1."""
    cols = 0
    last_space = -1
    for idx, ch in enumerate(fit):
        if ch == " " and cols >= min_cols:
            last_space = idx
        cols += _mono_cols(ch)
    return last_space


def _find_delimiter_break(fit: str, min_cols: int) -> int:
    """Return index right after rightmost token delimiter (, / | ; :) at >= min_cols, or -1."""
    cols = 0
    last_delim = -1
    for idx, ch in enumerate(fit):
        cols += _mono_cols(ch)
        if ch in ",/|;:" and cols >= min_cols and idx + 1 < len(fit):
            last_delim = idx + 1
    return last_delim


def _wrap_mono_line(line: str, max_cols: int) -> list[str]:
    """Wrap overly long terminal lines cleanly by monospace display columns without clipping."""
    if not line:
        return [""]
    if _mono_width(line) <= max_cols:
        return [line]
    chunks: list[str] = []
    remaining = line
    while _mono_width(remaining) > max_cols:
        if len(chunks) >= 6:
            head, _ = _slice_by_cols(remaining, max(1, max_cols - 3))
            chunks.append(head + "...")
            return chunks

        fit, rest = _slice_by_cols(remaining, max_cols)
        split_at = _find_space_break(fit, max(1, max_cols // 2))
        if split_at != -1:
            chunks.append(remaining[:split_at])
            tail = remaining[split_at + 1 :].lstrip(" ")
        else:
            delim_at = _find_delimiter_break(fit, max(1, max_cols // 3))
            if delim_at != -1:
                chunks.append(remaining[:delim_at])
                tail = remaining[delim_at:].lstrip(" ")
            else:
                chunks.append(fit)
                tail = rest.lstrip(" ") if rest.startswith(" ") else rest
        remaining = ("  " + tail) if tail else ""
    if remaining:
        chunks.append(remaining)
    return chunks


def _classify_terminal_color(line: str) -> str:
    """Assign authentic GitHub Dark ANSI color for a stdout line."""
    stripped = line.lstrip()
    if not stripped:
        return "#9198a1"
    if stripped.startswith(("$ ", "> ")):
        return "#f0f6fc"
    if re.match(r"^(?:✓|✔|\[ok\]|\[pass\]|PASS\b|OK\b|\+ )", stripped, re.IGNORECASE) or "Scorecard: PASS" in stripped:
        return "#3fb950"
    if re.match(r"^(?:✗|✖|\[err\]|\[error\]|ERR\b|ERROR\b|FAIL\b|- )", stripped, re.IGNORECASE) or "Scorecard: FAIL" in stripped:
        return "#f85149"
    if re.match(r"^(?:⚠|\[warn\]|WARN\b|WARNING\b|! )", stripped, re.IGNORECASE):
        return "#d29922"
    if re.match(r"^(?:→|▸|==>|\[info\]|INFO\b)", stripped, re.IGNORECASE):
        return "#4493f8"
    return "#9198a1"


def _read_text_auto_encoding(path: Path) -> str:
    """Read captured terminal output safely across UTF-8, UTF-8-BOM, and Windows PowerShell UTF-16."""
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig", errors="replace")
    elif raw and raw.count(b"\x00") > len(raw) // 4:
        text = raw.decode("utf-16-le", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    return text.replace("\x00", "")


def _assemble_terminal_svg(
    w: int,
    safe_title: str,
    clean_cmd: str,
    rows: list[tuple[str, str, str]],
) -> str:
    uid = "rc-term"
    pad_x = 24
    titlebar_h = 38
    line_h = 22
    font_size = 13.5
    h = titlebar_h + 24 + len(rows) * line_h + 18

    lines_svg: list[str] = []
    y = titlebar_h + 30
    for kind, text, color in rows:
        if kind == "cmd":
            lines_svg.append(
                f'  <text x="{pad_x}" y="{y}" font-family="{FONT_MONO}" font-size="{font_size}" xml:space="preserve">'
                f'<tspan fill="#3fb950" font-weight="700">$</tspan>'
                f'<tspan fill="#f0f6fc"> {xml_escape(text)}</tspan></text>'
            )
        elif kind == "cmd_cont":
            lines_svg.append(
                f'  <text x="{pad_x + 16}" y="{y}" fill="#f0f6fc" font-family="{FONT_MONO}" '
                f'font-size="{font_size}" xml:space="preserve">{xml_escape(text)}</text>'
            )
        else:
            if text:
                lines_svg.append(
                    f'  <text x="{pad_x}" y="{y}" fill="{color}" font-family="{FONT_MONO}" '
                    f'font-size="{font_size}" xml:space="preserve">{xml_escape(text)}</text>'
                )
        y += line_h

    desc_text = f"Terminal session running {clean_cmd}" if clean_cmd else f"Terminal output: {safe_title}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(safe_title)}</title>\n'
        f'  <desc id="{uid}-desc">{xml_escape(desc_text)}</desc>\n'
        f"  <defs>\n"
        f'    <clipPath id="{uid}-clip">\n'
        f'      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>\n'
        f"    </clipPath>\n"
        f"  </defs>\n"
        f'  <g clip-path="url(#{uid}-clip)">\n'
        f'    <rect x="0" y="0" width="{w}" height="{h}" fill="#0d1117"/>\n'
        f'    <rect x="0" y="0" width="{w}" height="{titlebar_h}" fill="#161b22"/>\n'
        f'    <line x1="0" y1="{titlebar_h}" x2="{w}" y2="{titlebar_h}" stroke="#30363d" stroke-width="1"/>\n'
        f"  </g>\n"
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" '
        f'fill="none" stroke="#30363d" stroke-width="1"/>\n'
        f'  <circle cx="22" cy="19" r="5" fill="#ff5f56" fill-opacity="0.82"/>\n'
        f'  <circle cx="40" cy="19" r="5" fill="#ffbd2e" fill-opacity="0.82"/>\n'
        f'  <circle cx="58" cy="19" r="5" fill="#27c93f" fill-opacity="0.82"/>\n'
        f'  <text x="{w / 2:.1f}" y="23.5" text-anchor="middle" fill="#8b949e" '
        f'font-family="{FONT_MONO}" font-size="12.5">{xml_escape(safe_title)}</text>\n'
        + "\n".join(lines_svg)
        + "\n</svg>\n"
    )


def build_terminal_svg(
    title: str,
    cmd: str,
    output: str,
    width: int = 880,
) -> str:
    w = max(480, min(1400, int(width)))
    pad_x = 24
    max_cols = max(32, int((w - pad_x * 2) / 8.6))
    max_rendered_rows = 28
    max_bytes = 15_000
    trunc_row = ("out", "... (output truncated)", "#7d8590")

    cmd_rows: list[tuple[str, str, str]] = []
    clean_cmd = strip_ansi(cmd).strip()
    if clean_cmd:
        cmd_chunks = _wrap_mono_line(clean_cmd, max_cols - 2)
        for idx, chunk in enumerate(cmd_chunks):
            cmd_rows.append(("cmd" if idx == 0 else "cmd_cont", chunk, "#f0f6fc"))

    out_rows: list[tuple[str, str, str]] = []
    clean_out = strip_ansi(output)
    truncated = False
    if clean_out:
        out_budget = max(1, max_rendered_rows - len(cmd_rows))
        for raw_line in clean_out.splitlines():
            color = _classify_terminal_color(raw_line)
            for wrapped in _wrap_mono_line(raw_line, max_cols):
                if len(out_rows) >= out_budget:
                    truncated = True
                    break
                out_rows.append(("out", wrapped, color))
            if truncated:
                break
        if truncated:
            keep = max(0, out_budget - 1)
            out_rows = out_rows[:keep] + [trunc_row]

    rows = cmd_rows + out_rows
    if not rows:
        rows = [("cmd", "", "#f0f6fc")]

    safe_title = title.strip() or "terminal"
    svg = _assemble_terminal_svg(w, safe_title, clean_cmd, rows)

    while len(svg.encode("utf-8")) > max_bytes and len(out_rows) > 1:
        if out_rows[-1] == trunc_row:
            out_rows.pop(-2)
        else:
            out_rows.pop()
            out_rows[-1:] = [trunc_row]
        svg = _assemble_terminal_svg(w, safe_title, clean_cmd, cmd_rows + out_rows)

    while len(svg.encode("utf-8")) > max_bytes and len(cmd_rows) > 1:
        cmd_rows.pop()
        svg = _assemble_terminal_svg(w, safe_title, clean_cmd, cmd_rows + ([trunc_row] if clean_out else []))

    ET.fromstring(svg)
    return svg


def cmd_terminal(args: argparse.Namespace) -> int:
    output_text = args.output or ""
    if args.output_file is not None:
        if not args.output_file.strip():
            raise ValueError("--output-file must be a valid file path.")
        out_file = Path(args.output_file)
        if not out_file.is_file():
            raise FileNotFoundError(f"Output file not found: {out_file}")
        output_text = _read_text_auto_encoding(out_file)

    if args.width < 480 or args.width > 1400:
        print(f"Warning: clamping --width {args.width} to range [480, 1400].", file=sys.stderr)

    svg = build_terminal_svg(
        title=args.title,
        cmd=args.cmd,
        output=output_text,
        width=args.width,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Generated terminal card: {out_path} ({len(svg.encode('utf-8'))} bytes)")
    return 0


# ---------------------------------------------------------------------------
# 3. SOCIAL PREVIEW PNG GENERATOR (1280x640 Opaque, Safe-Zone Compliant)
# ---------------------------------------------------------------------------


def find_browser() -> str | None:
    """Auto-detect headless Chromium/Edge/Chrome across Windows, macOS, and Linux."""
    env_override = os.environ.get("REPO_CRAFT_BROWSER", "").strip()
    if env_override.lower() == "none":
        return None
    if env_override:
        if Path(env_override).is_file():
            return env_override
        print(
            f"Warning: REPO_CRAFT_BROWSER={env_override!r} is not a valid file; falling back to auto-detection.",
            file=sys.stderr,
        )

    candidates: list[str] = []
    if sys.platform == "win32":
        candidates.extend(
            [
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            ]
        )
        for name in ("msedge.exe", "chrome.exe", "msedge", "chrome"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    elif sys.platform == "darwin":
        candidates.extend(
            [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ]
        )
        for name in ("google-chrome", "chromium", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                candidates.append(found)

    for cand in candidates:
        if cand and Path(cand).is_file():
            return cand
    return None


def _wrap_tagline_lines(tagline: str, font_size: float, max_width: float, max_lines: int = 2) -> list[str]:
    """Wrap subtitle into at most max_lines lines cleanly for social preview (supports CJK)."""
    clean = " ".join(tagline.strip().split())
    if not clean:
        return []
    if max_lines <= 1 or estimate_text_px(clean, font_size, factor=0.58) <= max_width:
        return [truncate_to_width(clean, font_size, max_width, factor=0.58)]

    pieces: list[tuple[str, bool]] = []
    for word_idx, word in enumerate(clean.split(" ")):
        need_space = word_idx > 0
        if any(ord(c) > 0x2E7F for c in word):
            buf: list[str] = []
            first_sub = True
            for ch in word:
                if ord(ch) > 0x2E7F:
                    if buf:
                        pieces.append(("".join(buf), need_space and first_sub))
                        buf = []
                        first_sub = False
                    pieces.append((ch, need_space and first_sub))
                    first_sub = False
                else:
                    buf.append(ch)
            if buf:
                pieces.append(("".join(buf), need_space and first_sub))
        else:
            pieces.append((word, need_space))

    lines: list[str] = []
    current = ""
    idx = 0
    while idx < len(pieces):
        piece, has_space = pieces[idx]
        sep = " " if (current and has_space) else ""
        trial = current + sep + piece
        if estimate_text_px(trial, font_size, factor=0.58) <= max_width:
            current = trial
            idx += 1
            continue

        if len(lines) == max_lines - 1:
            remainder = current
            for rem_piece, rem_space in pieces[idx:]:
                r_sep = " " if (remainder and rem_space) else ""
                remainder += r_sep + rem_piece
            lines.append(truncate_to_width(remainder, font_size, max_width, factor=0.58))
            return lines

        if current:
            lines.append(current)
            current = ""
        else:
            taken = ""
            pos = 0
            while pos < len(piece):
                cand = taken + piece[pos]
                if taken and estimate_text_px(cand, font_size, factor=0.58) > max_width:
                    break
                taken = cand
                pos += 1
            lines.append(taken or piece[:1])
            leftover = piece[pos:] if pos > 0 else piece[1:]
            if leftover:
                pieces[idx] = (leftover, False)
            else:
                idx += 1

    if current:
        lines.append(current)
    return lines[:max_lines]


def build_social_svg(
    title: str,
    tagline: str,
    preset: str,
    theme: str,
    tags: list[str] | None = None,
    accent: str | None = None,
    repo: str | None = None,
) -> str:
    """Build a 1280x640 opaque SVG respecting 100px L/R, 80px T/B safe zones and 280x60 BL clearance."""
    title = _validate_non_empty_title(title)
    w, h = 1280, 640
    pal = get_palette(preset, theme, accent=accent)
    cleaned_tags = clean_tags(tags, limit=3)
    uid = f"rc-soc-{preset}-{theme}"

    # Safe zone geometry: x in [100, 1180], y in [80, 560]; center core: x in [320, 960]
    bg = pal["surface"] if preset == "editorial-docs" else pal["canvas"]
    card_bg = pal["surface"]

    eyebrow_text = (repo or "").strip()
    eyebrow_svg = ""
    if eyebrow_text:
        eyebrow_svg = (
            f'  <text x="116" y="122" fill="{pal["fg_muted"]}" font-family="{FONT_MONO}" '
            f'font-size="20" font-weight="500">{xml_escape(eyebrow_text[:48])}</text>\n'
        )

    # Preset-specific 1280x640 layout (all text safely inside x=[100..1180], y=[80..560])
    if preset == "minimal-mono":
        title_size = fit_font_size(title, 70, max_width=940, min_size=44, factor=0.62)
        tag_lines = _wrap_tagline_lines(tagline, 26, max_width=920, max_lines=2)
        sub_svg = "".join(
            f'  <text x="148" y="{360 + i * 38}" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="26" font-weight="400">{xml_escape(line)}</text>\n'
            for i, line in enumerate(tag_lines)
        )
        # Right-aligned tags along y=496 (keeps bottom-left 280x60 completely clear!)
        pills: list[str] = []
        rx_cursor = 1156
        for tag in reversed(cleaned_tags):
            pw = pill_width(tag, font_size=18, pad_x=34)
            px = rx_cursor - pw
            pills.append(
                f'  <rect x="{px}" y="476" width="{pw}" height="40" rx="6" '
                f'fill="{pal["canvas"]}" stroke="{pal["border"]}" stroke-width="1.5"/>'
            )
            pills.append(
                f'  <text x="{px + pw / 2:.1f}" y="502" text-anchor="middle" '
                f'fill="{pal["fg_muted"]}" font-family="{FONT_MONO}" font-size="18" font-weight="500">'
                f"{xml_escape(tag)}</text>"
            )
            rx_cursor = px - 14

        body = (
            f"  <defs>\n"
            f'    <pattern id="{uid}-grid" width="48" height="48" patternUnits="userSpaceOnUse">\n'
            f'      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="{pal["border"]}" stroke-opacity="0.28" stroke-width="1"/>\n'
            f"    </pattern>\n"
            f"  </defs>\n"
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>\n'
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-grid)"/>\n'
            f'  <rect x="44" y="44" width="{w - 88}" height="{h - 88}" rx="20" '
            f'fill="{card_bg}" fill-opacity="0.92" stroke="{pal["border"]}" stroke-width="1.5"/>\n'
            f"{eyebrow_svg}"
            f'  <rect x="112" y="218" width="6" height="194" rx="3" fill="{pal["accent"]}"/>\n'
            f'  <circle cx="115" cy="194" r="5" fill="{pal["accent"]}"/>\n'
            f'  <text x="148" y="302" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
            f'font-size="{title_size}" font-weight="700" letter-spacing="-1.8">{xml_escape(title)}</text>\n'
            f"{sub_svg}"
            f'  <line x1="148" y1="452" x2="1156" y2="452" stroke="{pal["border"]}" stroke-width="1.2"/>\n'
            f'  <line x1="148" y1="452" x2="320" y2="452" stroke="{pal["accent"]}" stroke-width="3"/>\n'
            + "\n".join(pills)
            + "\n"
        )

    elif preset == "terminal-hacker":
        title_size = fit_font_size(title, 58, max_width=860, min_size=36, factor=0.64)
        tag_lines = _wrap_tagline_lines(tagline, 24, max_width=920, max_lines=2)
        sub_svg = "".join(
            f'  <text x="164" y="{374 + i * 36}" fill="{pal["term_muted"]}" font-family="{FONT_MONO}" '
            f'font-size="24" font-weight="400"># {xml_escape(line)}</text>\n'
            for i, line in enumerate(tag_lines)
        )
        pills = []
        fx = 320  # Keep well clear of bottom-left 280x60!
        for tag in cleaned_tags:
            flag_text = tag if tag.startswith("--") else f"--{tag.lower().replace(' ', '-')}"
            pw = pill_width(flag_text, font_size=18, pad_x=30)
            if fx + pw > 1140:
                break
            pills.append(
                f'  <rect x="{fx}" y="470" width="{pw}" height="38" rx="6" '
                f'fill="{pal["term_bar"]}" stroke="{pal["term_border"]}" stroke-width="1.5"/>'
            )
            pills.append(
                f'  <text x="{fx + pw / 2:.1f}" y="495" text-anchor="middle" '
                f'fill="{pal["term_amber"]}" font-family="{FONT_MONO}" font-size="18" font-weight="500">'
                f"{xml_escape(flag_text)}</text>"
            )
            fx += pw + 14

        win_title = eyebrow_text or f"zsh — {title[:32]}"
        body = (
            f"  <defs>\n"
            f'    <clipPath id="{uid}-win">\n'
            f'      <rect x="88" y="76" width="1104" height="476" rx="16"/>\n'
            f"    </clipPath>\n"
            f"  </defs>\n"
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{pal["surface"]}"/>\n'
            f'  <g clip-path="url(#{uid}-win)">\n'
            f'    <rect x="88" y="76" width="1104" height="476" fill="{pal["term_bg"]}"/>\n'
            f'    <rect x="88" y="76" width="1104" height="50" fill="{pal["term_bar"]}"/>\n'
            f'    <line x1="88" y1="126" x2="1192" y2="126" stroke="{pal["term_border"]}" stroke-width="1.5"/>\n'
            f"  </g>\n"
            f'  <rect x="88.75" y="76.75" width="1102.5" height="474.5" rx="16" '
            f'fill="none" stroke="{pal["term_border"]}" stroke-width="1.5"/>\n'
            f'  <circle cx="122" cy="101" r="7" fill="#ff5f56" fill-opacity="0.85"/>\n'
            f'  <circle cx="146" cy="101" r="7" fill="#ffbd2e" fill-opacity="0.85"/>\n'
            f'  <circle cx="170" cy="101" r="7" fill="#27c93f" fill-opacity="0.85"/>\n'
            f'  <text x="640" y="107" text-anchor="middle" fill="{pal["term_muted"]}" '
            f'font-family="{FONT_MONO}" font-size="18">{xml_escape(win_title)}</text>\n'
            f'  <text x="132" y="294" fill="{pal["term_green"]}" font-family="{FONT_MONO}" '
            f'font-size="{title_size}" font-weight="700">$</text>\n'
            f'  <text x="188" y="294" fill="{pal["term_fg"]}" font-family="{FONT_MONO}" '
            f'font-size="{title_size}" font-weight="700">{xml_escape(title)}</text>\n'
            f"{sub_svg}"
            + "\n".join(pills)
            + "\n"
        )

    elif preset == "editorial-docs":
        title_size = fit_font_size(title, 66, max_width=900, min_size=42, factor=0.60)
        tag_lines = _wrap_tagline_lines(tagline, 26, max_width=900, max_lines=2)
        sub_svg = "".join(
            f'  <text x="116" y="{386 + i * 38}" fill="{pal["fg_muted"]}" font-family="{FONT_SANS}" '
            f'font-size="26" font-weight="400">{xml_escape(line)}</text>\n'
            for i, line in enumerate(tag_lines)
        )
        cat_label = (eyebrow_text or (cleaned_tags[0] if cleaned_tags else "TECHNICAL HANDBOOK")).upper()
        pills = []
        rx_cursor = 1164
        for tag in reversed(cleaned_tags):
            pw = pill_width(tag, font_size=18, pad_x=32)
            px = rx_cursor - pw
            pills.append(
                f'  <rect x="{px}" y="492" width="{pw}" height="38" rx="5" '
                f'fill="{pal["accent_subtle"]}" stroke="{pal["border"]}" stroke-width="1.2"/>'
            )
            pills.append(
                f'  <text x="{px + pw / 2:.1f}" y="517" text-anchor="middle" '
                f'fill="{pal["accent"]}" font-family="{FONT_SANS}" font-size="18" font-weight="600">'
                f"{xml_escape(tag)}</text>"
            )
            rx_cursor = px - 14

        body = (
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{pal["surface"]}"/>\n'
            f'  <rect x="0" y="0" width="{w}" height="10" fill="{pal["accent"]}"/>\n'
            f'  <rect x="52" y="52" width="{w - 104}" height="{h - 104}" rx="8" '
            f'fill="none" stroke="{pal["border"]}" stroke-width="1.5"/>\n'
            # Subtle drafting arcs on right margin
            f'  <g opacity="0.45">\n'
            f'    <circle cx="1060" cy="240" r="120" fill="none" stroke="{pal["accent"]}" stroke-width="1.5"/>\n'
            f'    <circle cx="1060" cy="240" r="64" fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-width="1.5"/>\n'
            f'    <line x1="920" y1="240" x2="1200" y2="240" stroke="{pal["accent"]}" stroke-width="1"/>\n'
            f'    <line x1="1060" y1="100" x2="1060" y2="380" stroke="{pal["accent"]}" stroke-width="1"/>\n'
            f"  </g>\n"
            f'  <text x="116" y="138" fill="{pal["accent"]}" font-family="{FONT_SANS}" '
            f'font-size="18" font-weight="700" letter-spacing="3">{xml_escape(cat_label[:42])}</text>\n'
            f'  <text x="116" y="286" fill="{pal["fg_primary"]}" font-family="{FONT_SERIF}" '
            f'font-size="{title_size}" font-weight="700">{xml_escape(title)}</text>\n'
            f'  <line x1="116" y1="326" x2="1164" y2="326" stroke="{pal["border"]}" stroke-width="1.5"/>\n'
            f'  <line x1="116" y1="326" x2="296" y2="326" stroke="{pal["accent"]}" stroke-width="3"/>\n'
            f"{sub_svg}"
            + "\n".join(pills)
            + "\n"
        )

    elif preset == "craft-badge":
        title_size = fit_font_size(title, 64, max_width=940, min_size=40, factor=0.62)
        tag_lines = _wrap_tagline_lines(tagline, 26, max_width=920, max_lines=2)
        sub_svg = "".join(
            f'  <text x="640" y="{400 + i * 36}" text-anchor="middle" fill="{pal["fg_muted"]}" '
            f'font-family="{FONT_SANS}" font-size="26" font-weight="400">{xml_escape(line)}</text>\n'
            for i, line in enumerate(tag_lines)
        )
        pill_widths = [pill_width(t, font_size=18, pad_x=32) for t in cleaned_tags]
        total_pw = sum(pill_widths) + max(0, len(pill_widths) - 1) * 14
        start_x = max(320, int((w - total_pw) / 2))  # Always clear of BL 280x60
        pills = []
        cx = start_x
        for tag, pw in zip(cleaned_tags, pill_widths):
            pills.append(
                f'  <rect x="{cx}" y="486" width="{pw}" height="40" rx="6" '
                f'fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-opacity="0.6" stroke-width="1.5"/>'
            )
            pills.append(
                f'  <text x="{cx + pw / 2:.1f}" y="512" text-anchor="middle" '
                f'fill="{pal["accent"]}" font-family="{FONT_MONO}" font-size="18" font-weight="600">'
                f"{xml_escape(tag)}</text>"
            )
            cx += pw + 14

        body = (
            f"  <defs>\n"
            f'    <pattern id="{uid}-diag" width="20" height="20" patternUnits="userSpaceOnUse">\n'
            f'      <path d="M 0 20 L 20 0" fill="none" stroke="{pal["border"]}" stroke-opacity="0.22" stroke-width="1"/>\n'
            f"    </pattern>\n"
            f"  </defs>\n"
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{pal["surface"]}"/>\n'
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-diag)"/>\n'
            f'  <rect x="56" y="48" width="{w - 112}" height="{h - 96}" rx="20" '
            f'fill="{pal["canvas"]}" stroke="{pal["border"]}" stroke-width="1.5"/>\n'
            f"{eyebrow_svg}"
            # Centered Craft Ochre squircle inside 640x480 center core
            f'  <g transform="translate(592, 136)">\n'
            f'    <rect x="0" y="0" width="96" height="96" rx="22" fill="{pal["accent"]}"/>\n'
            f'    <rect x="8" y="8" width="80" height="80" rx="15" fill="none" stroke="#ffffff" stroke-opacity="0.3" stroke-width="1.5"/>\n'
            f'    <polygon points="48,20 72,48 48,76 24,48" fill="none" stroke="#ffffff" stroke-width="3.6" stroke-linejoin="round"/>\n'
            f'    <rect x="40" y="40" width="16" height="16" rx="3" fill="#ffffff"/>\n'
            f"  </g>\n"
            f'  <text x="640" y="334" text-anchor="middle" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
            f'font-size="{title_size}" font-weight="700" letter-spacing="-1.2">{xml_escape(title)}</text>\n'
            f"{sub_svg}"
            + "\n".join(pills)
            + "\n"
        )

    else:  # product-studio
        title_size = fit_font_size(title, 66, max_width=940, min_size=40, factor=0.62)
        tag_lines = _wrap_tagline_lines(tagline, 26, max_width=920, max_lines=2)
        sub_svg = "".join(
            f'  <text x="640" y="{406 + i * 36}" text-anchor="middle" fill="{pal["fg_muted"]}" '
            f'font-family="{FONT_SANS}" font-size="26" font-weight="400">{xml_escape(line)}</text>\n'
            for i, line in enumerate(tag_lines)
        )
        pill_widths = [pill_width(t, font_size=18, pad_x=34) for t in cleaned_tags]
        total_pw = sum(pill_widths) + max(0, len(pill_widths) - 1) * 14
        start_x = max(320, int((w - total_pw) / 2))
        pills = []
        cx = start_x
        for tag, pw in zip(cleaned_tags, pill_widths):
            pills.append(
                f'  <rect x="{cx}" y="492" width="{pw}" height="40" rx="20" '
                f'fill="{pal["accent_subtle"]}" stroke="{pal["accent"]}" stroke-opacity="0.55" stroke-width="1.5"/>'
            )
            pills.append(
                f'  <text x="{cx + pw / 2:.1f}" y="518" text-anchor="middle" '
                f'fill="{pal["accent"]}" font-family="{FONT_SANS}" font-size="18" font-weight="600">'
                f"{xml_escape(tag)}</text>"
            )
            cx += pw + 14

        body = (
            f"  <defs>\n"
            f'    <pattern id="{uid}-dots" width="28" height="28" patternUnits="userSpaceOnUse">\n'
            f'      <circle cx="2" cy="2" r="1.4" fill="{pal["border"]}" fill-opacity="0.72"/>\n'
            f"    </pattern>\n"
            f"  </defs>\n"
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="{pal["surface"]}"/>\n'
            f'  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-dots)"/>\n'
            # Subtle architectural corner brackets outside safe zone
            f'  <path d="M 88 124 L 88 76 L 136 76" fill="none" stroke="{pal["border"]}" stroke-width="2"/>\n'
            f'  <path d="M 1144 76 L 1192 76 L 1192 124" fill="none" stroke="{pal["border"]}" stroke-width="2"/>\n'
            f'  <path d="M 1192 516 L 1192 564 L 1144 564" fill="none" stroke="{pal["accent"]}" stroke-width="2.5"/>\n'
            f"{eyebrow_svg}"
            # Centered geometric Studio Teal prism emblem inside 640x480 center core
            f'  <g transform="translate(588, 128)">\n'
            f'    <rect x="0" y="0" width="104" height="104" rx="24" '
            f'fill="{pal["accent_subtle"]}" stroke="{pal["border"]}" stroke-width="1.5"/>\n'
            f'    <rect x="10" y="10" width="84" height="84" rx="16" '
            f'fill="{pal["canvas"]}" stroke="{pal["accent"]}" stroke-opacity="0.4" stroke-width="1.2"/>\n'
            f'    <polygon points="52,20 80,36 80,68 52,84 24,68 24,36" '
            f'fill="none" stroke="{pal["accent"]}" stroke-width="2.8" stroke-linejoin="round"/>\n'
            f'    <polyline points="24,36 52,52 80,36" fill="none" stroke="{pal["accent"]}" stroke-width="2.4" stroke-linejoin="round"/>\n'
            f'    <line x1="52" y1="52" x2="52" y2="84" stroke="{pal["accent"]}" stroke-width="2.4"/>\n'
            f'    <circle cx="52" cy="52" r="5" fill="{pal["accent"]}"/>\n'
            f"  </g>\n"
            f'  <text x="640" y="336" text-anchor="middle" fill="{pal["fg_primary"]}" font-family="{FONT_SANS}" '
            f'font-size="{title_size}" font-weight="700" letter-spacing="-1.5">{xml_escape(title)}</text>\n'
            f"{sub_svg}"
            + "\n".join(pills)
            + "\n"
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="{uid}-title {uid}-desc">\n'
        f'  <title id="{uid}-title">{xml_escape(title)}</title>\n'
        f'  <desc id="{uid}-desc">{theme.capitalize()} {preset} social preview card for {xml_escape(title)}</desc>\n'
        f"{body}"
        "</svg>\n"
    )
    ET.fromstring(svg)
    return svg


def _run_headless_screenshot(
    browser: str,
    html_path: Path,
    png_path: Path,
    width: int,
    height: int,
    timeout_sec: int = 30,
) -> bool:
    """Capture a headless browser screenshot using an auto-cleaned temporary user-data-dir."""
    file_url = html_path.resolve().as_uri()
    png_abs = png_path.resolve()
    png_abs.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rc-chrome-") as profile_dir:
        for headless_flag in ("--headless=new", "--headless"):
            if png_abs.exists():
                png_abs.unlink()
            cmd = [
                browser,
                headless_flag,
                "--disable-gpu",
                "--no-sandbox",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-sync",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                f"--window-size={width},{height}",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={png_abs}",
                file_url,
            ]
            try:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=timeout_sec,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
            if proc.returncode == 0 and png_abs.is_file() and png_abs.stat().st_size > 0:
                return True
    return False


def _save_opaque_png_1280x640(raw_png: Path, out_png: Path) -> bool:
    """Normalize PNG to exact 1280x640 opaque RGB and enforce < 1 MB."""
    if not HAS_PIL:
        shutil.copy2(raw_png, out_png)
        return out_png.stat().st_size < 1_048_576

    with Image.open(raw_png) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        if (w, h) == (1280, 640):
            final = rgb
        elif w >= 1280 and h >= 640:
            final = rgb.crop((0, 0, 1280, 640))
        else:
            final = rgb.resize((1280, 640), Image.Resampling.LANCZOS)

        final.save(out_png, format="PNG", optimize=True)
        if out_png.stat().st_size >= 1_048_576:
            quantized = final.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
            quantized.save(out_png, format="PNG", optimize=True)
            # Re-verify strictly opaque RGB if quantization used palette
            if out_png.stat().st_size >= 1_048_576:
                return False
    return True


def _has_cjk(text: str) -> bool:
    return any(ord(c) > 0x2E7F for c in text)


def _load_pil_font(
    size: int,
    bold: bool = False,
    mono: bool = False,
    serif: bool = False,
    need_cjk: bool = False,
) -> Any:
    """Load an OS system TTF font for Pillow fallback rendering."""
    candidates: list[str] = []
    if sys.platform == "win32":
        fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        if need_cjk:
            cjk_names = (
                ["msyhbd.ttc", "msyh.ttc", "simhei.ttf", "simsun.ttc"]
                if bold
                else ["msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc"]
            )
            candidates.extend(str(fonts_dir / n) for n in cjk_names)
        if mono:
            names = ["consolab.ttf" if bold else "consola.ttf", "lucon.ttf"]
        elif serif:
            names = ["georgiab.ttf" if bold else "georgia.ttf", "timesbd.ttf" if bold else "times.ttf"]
        else:
            names = ["segoeuib.ttf" if bold else "segoeui.ttf", "arialbd.ttf" if bold else "arial.ttf"]
        candidates.extend(str(fonts_dir / n) for n in names)
    elif sys.platform == "darwin":
        if need_cjk:
            candidates.extend(
                [
                    "/System/Library/Fonts/PingFang.ttc",
                    "/System/Library/Fonts/Hiragino Sans GB.ttc",
                    "/System/Library/Fonts/STHeiti Medium.ttc",
                ]
            )
        if mono:
            candidates.extend(["/System/Library/Fonts/Menlo.ttc", "/Library/Fonts/Courier New.ttf"])
        elif serif:
            candidates.extend(["/System/Library/Fonts/Supplemental/Georgia Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Georgia.ttf"])
        else:
            candidates.extend(["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/SFNS.ttf"])
    else:
        if need_cjk:
            candidates.extend(
                [
                    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
                    "/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf",
                    "/usr/share/fonts/truetype/noto/NotoSansSC-Regular.otf",
                    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                    "/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc",
                ]
            )
        if mono:
            candidates.extend(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"])
        elif serif:
            candidates.extend(["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"])
        else:
            candidates.extend(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])

    for fp in candidates:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _render_social_pillow_fallback(
    out_path: Path,
    title: str,
    tagline: str,
    preset: str,
    theme: str,
    tags: list[str],
    accent: str | None,
    repo: str | None,
) -> None:
    """Pure Pillow fallback 1280x640 opaque RGB Social Preview."""
    if not HAS_PIL:
        raise RuntimeError(
            "Neither headless Chrome/Edge nor Pillow (PIL) is available to render social preview PNG."
        )
    pal = get_palette(preset, theme, accent=accent)
    w, h = 1280, 640
    bg_hex = pal["surface"]
    img = Image.new("RGB", (w, h), hex_to_rgb(bg_hex))
    draw = ImageDraw.Draw(img)

    # Outer frame & preset motif
    border_rgb = hex_to_rgb(pal["border"])
    accent_rgb = hex_to_rgb(pal["accent"])
    fg_rgb = hex_to_rgb(pal["fg_primary"])
    muted_rgb = hex_to_rgb(pal["fg_muted"])
    canvas_rgb = hex_to_rgb(pal["canvas"])

    if preset == "terminal-hacker":
        draw.rounded_rectangle([88, 76, 1192, 552], radius=16, fill=hex_to_rgb(pal["term_bg"]), outline=hex_to_rgb(pal["term_border"]), width=2)
        draw.rounded_rectangle([88, 76, 1192, 126], radius=16, fill=hex_to_rgb(pal["term_bar"]))
        draw.line([88, 126, 1192, 126], fill=hex_to_rgb(pal["term_border"]), width=2)
        fg_rgb = hex_to_rgb(pal["term_fg"])
        muted_rgb = hex_to_rgb(pal["term_muted"])
        accent_rgb = hex_to_rgb(pal["term_green"])
    else:
        draw.rounded_rectangle([48, 48, w - 48, h - 48], radius=20, fill=canvas_rgb, outline=border_rgb, width=2)
        draw.rectangle([108, 200, 116, 410], fill=accent_rgb)

    mono_mode = preset == "terminal-hacker"
    serif_mode = preset == "editorial-docs"
    any_cjk = _has_cjk(title + tagline + (repo or "") + "".join(tags))
    raw_display_title = f"$ {title}" if mono_mode else title
    title_size = fit_font_size(raw_display_title, 58, max_width=960, min_size=36, factor=0.62)
    display_title = truncate_to_width(raw_display_title, title_size, max_width=960, factor=0.62)

    title_font = _load_pil_font(title_size, bold=True, mono=mono_mode, serif=serif_mode, need_cjk=any_cjk)
    sub_font = _load_pil_font(26, bold=False, mono=mono_mode, need_cjk=any_cjk)
    meta_font = _load_pil_font(19, bold=False, mono=True, need_cjk=any_cjk)

    if repo:
        draw.text((132, 108), truncate_to_width(repo, 19, max_width=960), fill=muted_rgb, font=meta_font)

    draw.text((142, 232), display_title, fill=fg_rgb, font=title_font)

    if tagline:
        sub_lines = _wrap_tagline_lines(tagline, 26, max_width=920, max_lines=2)
        for i, line in enumerate(sub_lines):
            prefix = "# " if mono_mode else ""
            draw.text((142, 326 + i * 38), prefix + line, fill=muted_rgb, font=sub_font)

    # Tags on bottom-right (keeping bottom-left 280x60 completely clear)
    rx = 1148
    for tag in reversed(tags):
        pw = pill_width(tag, font_size=18, pad_x=32)
        x0 = rx - pw
        if x0 < 320:
            break
        draw.rounded_rectangle([x0, 480, rx, 520], radius=8, fill=hex_to_rgb(pal["accent_subtle"]), outline=accent_rgb, width=1)
        draw.text((x0 + 16, 490), tag, fill=accent_rgb, font=meta_font)
        rx = x0 - 14

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def render_social_png(
    out_path: Path,
    title: str,
    tagline: str,
    preset: str,
    theme: str,
    tags: list[str] | None = None,
    accent: str | None = None,
    repo: str | None = None,
) -> str:
    """Render exact 1280x640 opaque PNG via headless browser (preferred) or Pillow fallback."""
    title = _validate_non_empty_title(title)
    cleaned_tags = clean_tags(tags, limit=3)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    browser = find_browser()

    if browser:
        svg = build_social_svg(
            title=title,
            tagline=tagline,
            preset=preset,
            theme=theme,
            tags=cleaned_tags,
            accent=accent,
            repo=repo,
        )
        html_doc = (
            "<!DOCTYPE html>\n"
            '<html><head><meta charset="utf-8"><style>'
            "html, body { margin: 0; padding: 0; width: 1280px; height: 640px; overflow: hidden; }"
            "svg { display: block; width: 1280px; height: 640px; }"
            "</style></head><body>\n"
            f"{svg}\n"
            "</body></html>\n"
        )
        with tempfile.TemporaryDirectory(prefix="rc-social-") as tmp:
            tmp_dir = Path(tmp)
            html_file = tmp_dir / "social.html"
            raw_png = tmp_dir / "raw.png"
            html_file.write_text(html_doc, encoding="utf-8")

            # Add vertical headroom on Windows where headless window chrome can shave height,
            # then crop exact (0, 0, 1280, 640) via Pillow.
            cap_w = 1280 + (40 if (sys.platform == "win32" and HAS_PIL) else 0)
            cap_h = 640 + (160 if (sys.platform == "win32" and HAS_PIL) else 0)
            if _run_headless_screenshot(browser, html_file, raw_png, cap_w, cap_h):
                if _save_opaque_png_1280x640(raw_png, out_path):
                    return f"headless:{Path(browser).name}"

    _render_social_pillow_fallback(
        out_path=out_path,
        title=title,
        tagline=tagline,
        preset=preset,
        theme=theme,
        tags=cleaned_tags,
        accent=accent,
        repo=repo,
    )
    return "pillow-fallback"


def cmd_social(args: argparse.Namespace) -> int:
    title = _validate_non_empty_title(args.title)
    _warn_extra_tags(args.tag)
    out_path = Path(args.out)
    engine = render_social_png(
        out_path=out_path,
        title=title,
        tagline=args.tagline,
        preset=args.preset,
        theme=args.theme,
        tags=args.tag,
        accent=args.accent,
        repo=args.repo,
    )
    size_bytes = out_path.stat().st_size
    dims = "1280x640"
    if HAS_PIL:
        with Image.open(out_path) as im:
            dims = f"{im.width}x{im.height} ({im.mode})"
            if im.size != (1280, 640):
                raise RuntimeError(f"Expected 1280x640 social preview, got {im.size}")
    if size_bytes >= 1_048_576:
        raise RuntimeError(f"Social preview exceeds 1 MB GitHub limit: {size_bytes} bytes")

    print(
        f"Generated Social Preview: {out_path}\n"
        f"  Preset: {args.preset} ({args.theme}) | Engine: {engine}\n"
        f"  Dimensions: {dims} | Size: {size_bytes / 1024:.1f} KB ({size_bytes} bytes)\n"
    )
    repo_slug = args.repo or "<owner>/<repo>"
    print(
        "Upload steps (GitHub has no API for Social Preview):\n"
        f"  1. Open https://github.com/{repo_slug}/settings\n"
        "  2. Under General, scroll to Social preview\n"
        f"  3. Click Edit -> Upload an image... and select {out_path}\n"
        "  4. Save and verify link card in Discord/Slack/X"
    )
    return 0


# ---------------------------------------------------------------------------
# CLI ENTRYPOINT
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gen_assets.py",
        description="Zero-Figma GitHub visual asset generator (banners, terminal cards, social previews).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # banner
    p_banner = sub.add_parser("banner", help="Generate a Light + Dark SVG banner pair.")
    p_banner.add_argument("--title", required=True, help="Repository or project title.")
    p_banner.add_argument("--tagline", default="", help="Concise 1-line subtitle.")
    p_banner.add_argument("--preset", choices=PRESET_NAMES, default="product-studio", help="Visual preset.")
    p_banner.add_argument("--tag", action="append", default=[], help="Optional metadata pill (repeatable, max 3).")
    p_banner.add_argument("--accent", default=None, help="Optional hex accent override (e.g. #2563eb).")
    p_banner.add_argument("--out-dir", default=".", help="Output directory for SVG pair.")
    p_banner.add_argument("--repo-root", default=None, help="Optional repo root for relative srcset paths when --out-dir is outside CWD.")
    p_banner.add_argument("--prefix", default="banner", help="Filename prefix (default: banner).")
    p_banner.set_defaults(func=cmd_banner)

    # terminal
    p_term = sub.add_parser("terminal", help="Generate a Pure-SVG dark-chrome terminal card.")
    p_term.add_argument("--title", default="terminal", help="Window titlebar label.")
    p_term.add_argument("--cmd", default="", help="Command displayed after $ prompt.")
    p_term.add_argument("--output", default="", help="Literal command output text.")
    p_term.add_argument("--output-file", default=None, help="Path to file containing captured output.")
    p_term.add_argument("--width", type=int, default=880, help="Card width in pixels (default: 880).")
    p_term.add_argument("--out", default="terminal-demo.svg", help="Output SVG path.")
    p_term.set_defaults(func=cmd_terminal)

    # social
    p_soc = sub.add_parser("social", help="Generate an exact 1280x640 opaque PNG Social Preview.")
    p_soc.add_argument("--title", required=True, help="Repository or project title.")
    p_soc.add_argument("--tagline", default="", help="Concise subtitle.")
    p_soc.add_argument("--preset", choices=PRESET_NAMES, default="product-studio", help="Visual preset.")
    p_soc.add_argument("--theme", choices=("dark", "light"), default="dark", help="Card theme (default: dark).")
    p_soc.add_argument("--tag", action="append", default=[], help="Optional metadata pill (repeatable, max 3).")
    p_soc.add_argument("--accent", default=None, help="Optional hex accent override.")
    p_soc.add_argument("--repo", default=None, help="Optional owner/name eyebrow inside safe zone.")
    p_soc.add_argument("--out", default="assets/social-preview.png", help="Output PNG path.")
    p_soc.set_defaults(func=cmd_social)

    return parser


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, FileExistsError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
