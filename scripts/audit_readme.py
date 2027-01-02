#!/usr/bin/env python3
"""
repo-craft unified deterministic README & Storefront Auditor.

Audits GitHub README files and local visual assets across 54 rules:
  - RC-GFM-001..006 : GFM & HTML sanitizer safety, alerts, math collisions, Mermaid limits
  - RC-VIS-001..006 : Dark/light transparent PNG invisibility (WCAG), <picture>, social preview
  - RC-SVG-001..005 : Inline SVG block, active SVG content, web font/URL dependencies, hygiene
  - RC-LNK-001..004 : Case-sensitive relative path check, GitHub anchor slugger, leaks, fragile hosts
  - RC-LAY-001..006 : Badge bloat, above-the-fold budget, heading hierarchy, tables, binary size, alt
  - EN-T1-* (9)     : English Tier-1 hard anti-slop clichés
  - ZH-T1-* (6)     : Chinese Tier-1 hard anti-slop clichés
  - ST-T2-* (9)     : Structural AI tells & heuristics
  - TD-T3-* (3)     : Trust destroyers (unbacked benchmarks, license mismatch, rigged tables)

Dependencies: Python 3.10+ standard library only, with optional Pillow (PIL) for RGBA pixel
luminance and raster image dimension checks.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import statistics
import sys
from typing import Any, Iterable, Optional
import unicodedata
from urllib.parse import parse_qs, unquote, urlparse
import xml.etree.ElementTree as ET

try:
    import tomllib  # type: ignore
except ImportError:  # pragma: no cover - Python 3.10 fallback
    tomllib = None  # type: ignore

try:
    from PIL import Image  # type: ignore

    HAS_PIL = True
except ImportError:  # pragma: no cover - tested via monkeypatch
    Image = None  # type: ignore
    HAS_PIL = False


# ============================================================================
# Constants & Precomputed Lookup Tables
# ============================================================================

ARCHETYPES = ("auto", "cli", "library", "ai-agent", "app", "plugin", "hardware")
LANGS = ("auto", "en", "zh")

# Precomputed sRGB -> linear luminance LUT for 0..255
_LINEAR_LUT: tuple[float, ...] = tuple(
    (c / 255.0) / 12.92
    if (c / 255.0) <= 0.04045
    else (((c / 255.0) + 0.055) / 1.055) ** 2.4
    for c in range(256)
)


def _rgb_luminance(r: int, g: int, b: int) -> float:
    return (
        0.2126 * _LINEAR_LUT[r]
        + 0.7152 * _LINEAR_LUT[g]
        + 0.0722 * _LINEAR_LUT[b]
    )


def _contrast_ratio(l1: float, l2: float) -> float:
    hi = max(l1, l2)
    lo = min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# GitHub Primer canvas luminances
_LUM_DARK_DEFAULT = _rgb_luminance(0x0D, 0x11, 0x17)  # #0d1117
_LUM_LIGHT_DEFAULT = _rgb_luminance(0xFF, 0xFF, 0xFF)  # #ffffff

# Regexes for badges, fragile hosts, emojis, URLs
_BADGE_EXACT_OR_SUBDOMAIN_HOSTS = (
    "shields.io",
    "badgen.net",
    "badge.fury.io",
    "hits.seeyoufarm.com",
)
_BADGE_HOST_PATH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("codecov.io", re.compile(r"/badge", re.IGNORECASE)),
    ("coveralls.io", re.compile(r"^/repos\b", re.IGNORECASE)),
    ("pepy.tech", re.compile(r"^/badge", re.IGNORECASE)),
    ("repology.org", re.compile(r"^/badge", re.IGNORECASE)),
    ("deps.rs", re.compile(r"status\.svg$|/badge", re.IGNORECASE)),
    ("komarev.com", re.compile(r"^/ghpvc", re.IGNORECASE)),
    ("goreportcard.com", re.compile(r"^/badge/", re.IGNORECASE)),
    ("github.com", re.compile(r"/actions/workflows/[^/]+/badge\.svg$", re.IGNORECASE)),
)

_VANITY_BADGE_RE = re.compile(
    r"(?:prs[\s_%+-]*welcome|made[\s_%+-]*with|maintained|open[\s_%+-]*source[\s_%+-]*love|"
    r"hits\.seeyoufarm\.com|komarev\.com/ghpvc|profile[\s_-]*views|visitors[\s_-]*count|"
    r"built[\s_%+-]*with[\s_%+-]*love)",
    re.IGNORECASE,
)

_FRAGILE_HOSTS = (
    "cdn.discordapp.com",
    "media.discordapp.net",
    "imgur.com",
    "i.imgur.com",
    "dropbox.com",
    "dl.dropboxusercontent.com",
    "drive.google.com",
    "notion.so",
    "postimg.cc",
    "i.postimg.cc",
    "ibb.co",
    "i.ibb.co",
)

_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_EMOJI_BULLET_RE = re.compile(
    r"^\s*[-*]\s*[\U0001F300-\U0001FAFF\u2600-\u27BF]"
    r"[\uFE0F\u200D\U0001F3FB-\U0001F3FF\U0001F300-\U0001FAFF\u2600-\u27BF]*\s*"
    r"\*\*[^*\n]+\*\*\s*[:：]"
)

_GENERIC_ALT_SET = frozenset(
    {
        "image",
        "img",
        "screenshot",
        "banner",
        "logo",
        "picture",
        "photo",
        "pic",
        "icon",
        "demo",
        "diagram",
        "figure",
        "fig",
        "untitled",
        "alt",
        "alt text",
        "placeholder",
        "图片",
        "截图",
        "横幅",
        "图标",
        "示意图",
    }
)
_GENERIC_ALT_NUM_RE = re.compile(
    r"^(?:image|img|screenshot|banner|logo|picture|photo|pic|fig|figure)[\s_-]*\d+$",
    re.IGNORECASE,
)

_STRIPPED_TAGS = frozenset({"style", "script", "iframe", "object", "embed", "form"})
_VALID_ALERTS = frozenset({"NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION"})

_SYSTEM_FONT_FALLBACKS = frozenset(
    {
        "sans-serif",
        "serif",
        "monospace",
        "system-ui",
        "ui-sans-serif",
        "ui-monospace",
        "ui-serif",
        "-apple-system",
        "blinkmacsystemfont",
        "segoe ui",
        "helvetica",
        "helvetica neue",
        "arial",
        "menlo",
        "consolas",
        "monaco",
        "courier new",
        "courier",
        "liberation mono",
        "liberation sans",
        "liberation serif",
        "dejavu sans",
        "dejavu sans mono",
        "georgia",
        "times new roman",
        "sfmono-regular",
        "sf mono",
    }
)

_KNOWN_WEB_FONTS = frozenset(
    {
        "inter",
        "roboto",
        "jetbrains mono",
        "fira code",
        "fira sans",
        "montserrat",
        "poppins",
        "open sans",
        "lato",
        "space grotesk",
        "plus jakarta sans",
        "dm sans",
        "source sans pro",
        "source sans 3",
        "source code pro",
        "ubuntu",
        "geist",
        "ibm plex sans",
        "ibm plex mono",
        "work sans",
        "nunito",
        "raleway",
        "oswald",
        "playfair display",
        "merriweather",
        "manrope",
        "outfit",
        "sora",
        "lexend",
        "rubik",
        "quicksand",
    }
)

# Tier-1 English hard slop patterns
EN_T1_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "EN-T1-SPEED",
        re.compile(r"\b(?:blazing(?:ly)?|lightning)[- ]fast\b", re.IGNORECASE),
        "Replace hype speed cliché with concrete latency, throughput, or binary size.",
    ),
    (
        "EN-T1-POWER",
        re.compile(
            r"\b(?:unleash(?:es|ed|ing)?|supercharge[ds]?|turbocharge[ds]?|"
            r"revolutioniz(?:e[ds]?|ing)|empower(?:s|ed|ing)?)\b",
            re.IGNORECASE,
        ),
        "Replace marketing power verb with the concrete action the software performs.",
    ),
    (
        "EN-T1-HARNESS",
        re.compile(
            r"\b(?:harness(?:\s+the)?\s+power(?:\s+of)?|"
            r"unlock\s+the\s+(?:full\s+)?potential(?:\s+of)?|"
            r"game[- ]chang(?:er|ing)|paradigm\s+shift)\b",
            re.IGNORECASE,
        ),
        "Delete press-release idiom and state the concrete mechanism or trade-off.",
    ),
    (
        "EN-T1-SEAMLESS",
        re.compile(
            r"\b(?:seamless(?:ly)?|effortless(?:ly)?|automagic(?:ally)?|frictionless(?:ly)?)\b",
            re.IGNORECASE,
        ),
        "Avoid 'magic' adjectives; explain how integration or configuration actually works.",
    ),
    (
        "EN-T1-ELEVATE",
        re.compile(
            r"\b(?:elevate\s+your|take\s+your\s+\w+\s+to\s+the\s+next\s+level|"
            r"redefin(?:e[ds]?|ing)\s+the\s+way|say\s+goodbye\s+to|look\s+no\s+further)\b",
            re.IGNORECASE,
        ),
        "Remove ad-copy phrasing and describe the engineering problem directly.",
    ),
    (
        "EN-T1-CUTTING",
        re.compile(
            r"\b(?:cutting[- ]edge|groundbreaking|next[- ]gen(?:eration)?|"
            r"world[- ]class|best[- ]in[- ]class|enterprise[- ]grade)\b",
            re.IGNORECASE,
        ),
        "Replace unverifiable prestige adjective with specific architecture or guarantees.",
    ),
    (
        "EN-T1-SOLUTION",
        re.compile(
            r"\b(?:comprehensive\s+solution|all[- ]in[- ]one\s+solution|"
            r"robust\s+and\s+scalable|scalable\s+and\s+robust|"
            r"crafted\s+with\s+(?:precision|care|love))\b",
            re.IGNORECASE,
        ),
        "Replace corporate filler with the concrete category and scope of the project.",
    ),
    (
        "EN-T1-DIVE",
        re.compile(
            r"\b(?:dive\s+(?:right\s+)?in(?:to)?|delve(?:\s+into)?|"
            r"in\s+today'?s\s+(?:fast[- ]paced|modern|ever[- ]evolving)|"
            r"it'?s\s+worth\s+noting\s+that|serves?\s+as\s+a\s+testament\s+to)\b",
            re.IGNORECASE,
        ),
        "Delete LLM throat-clearing opener and start directly with the technical fact.",
    ),
    (
        "EN-T1-WHETHER",
        re.compile(
            r"\bwhether\s+you'?re\s+a\s+[^.,;\n]{3,45}\s+or\s+a\s+",
            re.IGNORECASE,
        ),
        "Delete generic audience padding ('whether you're a ... or a ...').",
    ),
)

# Tier-1 Chinese hard slop patterns
ZH_T1_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "ZH-T1-ALLINONE",
        re.compile(r"(?:一站式|全链路|全方位|全栈赋能|生态闭环)"),
        "删除空泛套壳词，直接列出实际包含的具体模块或能力。",
    ),
    (
        "ZH-T1-EMPOWER",
        re.compile(
            r"(?:全面赋能|深度赋能|AI\s*赋能|赋能.{0,6}(?:开发|工作流|业务|团队|生态|效率)|助力开发者)"
        ),
        "删除大厂 PPT 式“赋能”话术，改为具体动作动词（生成、校验、索引、调度等）。",
    ),
    (
        "ZH-T1-SEAMLESS",
        re.compile(r"(?:无缝衔接|无缝集成|无缝对接|开箱即用的极致体验|极致体验|丝滑体验)"),
        "删除“无缝/极致体验”等空洞修饰，改为写明前置条件、依赖数和实际执行步骤。",
    ),
    (
        "ZH-T1-ELEGANT",
        re.compile(r"(?:强大而优雅|优雅而强大|简洁而不简单|小而美|不可或缺的利器|得力助手)"),
        "删除 AI 抒情/润色腔形容词，直接陈述技术特性与设计取舍。",
    ),
    (
        "ZH-T1-GRAND",
        re.compile(
            r"(?:应运而生|保驾护航|颠覆性|颠覆传统|降本增效|重新定义|划时代|开启.{0,6}新时代|释放.{0,6}潜能)"
        ),
        "删除宏大叙事或融资 BP 话术，改为平实的工程描述。",
    ),
    (
        "ZH-T1-OPENER",
        re.compile(
            r"(?:在.{0,14}(?:飞速|迅猛|快速|蓬勃)发展的今天|随着.{0,12}的不断发展|痛点直击|告别繁琐)"
        ),
        "删除模板化废话开头，第一句直接说明项目是什么及解决什么具体问题。",
    ),
)

# Negation prefixes (prevent false positives on humility disclaimers)
_EN_NEGATION_RE = re.compile(
    r"\b(?:not|no|never|isn'?t|is\s+not|aren'?t|are\s+not|without|"
    r"avoid(?:s|ing)?|neither|nor|non-|anti-|"
    r"don'?t\s+claim\s+to\s+be|doesn'?t\s+claim\s+to\s+be|"
    r"do\s+not\s+claim\s+to\s+be|does\s+not\s+claim\s+to\s+be)\s*"
    r"(?:(?:a|an|the|another|truly|really|strictly|yet|"
    r"trying\s+to\s+be|meant\s+to\s+be|intended\s+to\s+be|"
    r"designed\s+to\s+be|claiming\s+to\s+be)\s+){0,3}$",
    re.IGNORECASE,
)
_ZH_NEGATION_RE = re.compile(
    r"(?:不是|并非|并不|不算|拒绝|远离|没有|无需|不做|不追求|谈不上|而非)\s*(?:什么|一个|所谓|那种)?$"
)

# Metric-proximity exemption for ST-T2-VAGUE-ADJECTIVES
_METRIC_EXEMPT_RE = re.compile(
    r"(?:"
    r"\b\d+(?:\.\d+)?\s*(?:ms|µs|us|ns|s|sec|seconds?|MB|KB|GB|KiB|MiB|B|bytes?|"
    r"MB/s|GB/s|req/s|ops/s|LOC|lines?|deps?|dependencies|k|K|M|%)\b|"
    r"\b(?:zero|0|no)\s+(?:external\s+|runtime\s+)?(?:deps?|dependencies)\b|"
    r"\d+(?:\.\d+)?\s*(?:毫秒|微秒|秒|MB|KB|GB|字节|行|个依赖|倍|%)|"
    r"(?:零|0|无)(?:外部|运行时)?依赖"
    r")",
    re.IGNORECASE,
)

# Vague adjectives (ST-T2-VAGUE-ADJECTIVES)
_VAGUE_EN_RE = re.compile(
    r"(?<!fail-)\b(?:"
    r"fast(?!-forward)|"
    r"lightweight|"
    r"minimal(?!\s+(?:working\s+)?(?:example|repro|reproduction|case|test|subset|change|diff|config(?:uration)?))|"
    r"tiny|"
    r"high[- ]performance|"
    r"zero[- ]overhead|"
    r"out\s+of\s+the\s+box"
    r")\b",
    re.IGNORECASE,
)
_VAGUE_ZH_RE = re.compile(r"(?:轻量级|高性能|极速|开箱即用)")

# Benchmark multiplier claims (TD-T3-UNBACKED-BENCH)
_BENCH_CLAIM_RE = re.compile(
    r"(?:"
    r"\b\d+(?:\.\d+)?x\s+(?:faster|slower|smaller|lighter|less\s+memory|quicker|speedup)\b|"
    r"\b\d+(?:\.\d+)?%\s+(?:faster|smaller|less\s+memory|reduction|speedup|improvement)\b|"
    r"(?:快|小|低|省)\s*\d+(?:\.\d+)?\s*倍|"
    r"(?:提升|降低|减少|加速)\s*\d+(?:\.\d+)?%"
    r")",
    re.IGNORECASE,
)
_BENCH_LINK_RE = re.compile(
    r"\[[^\]]*(?:bench|perf|eval|report|result|基准|性能)[^\]]*\]\([^)]+\)|"
    r"\[[^\]]+\]\([^)]*(?:bench|benchmark|perf|eval|\.py|\.sh|\.rs|\.go|\.js|docs/)[^)]*\)",
    re.IGNORECASE,
)
_BENCH_HARDWARE_RE = re.compile(
    r"(?:"
    r"\b(?:M[1-4](?:\s+(?:Pro|Max|Ultra))?|Apple\s+Silicon|Intel\s+Core|i[3579]-\d+|"
    r"AMD\s+Ryzen|Xeon|EPYC|RTX\s*\d+|A100|H100|MacBook|Ubuntu\s*\d+|Debian|"
    r"measured\s+on|tested\s+on|benchmarked\s+on)\b|"
    r"(?:实测|基准测试|测试环境).{0,20}(?:M[1-4]|CPU|GPU|Linux|macOS|Windows|核心|核)"
    r")",
    re.IGNORECASE,
)

# Suppression pragma: <!-- repo-craft:ignore RULE_ID ... -->
_IGNORE_PRAGMA_RE = re.compile(
    r"<!--\s*repo-craft:ignore\s+([^>]+?)-->",
    re.IGNORECASE,
)
_RULE_TOKEN_RE = re.compile(r"\b(?:ALL|[A-Z]{2,3}-[A-Z0-9]+-[A-Z0-9-]+)\b")

# Checkmark / boolean cell classifiers for TD-T3-RIGGED-TABLE
_AFFIRMATIVE_CELL_RE = re.compile(
    r"^(?:✅|✔️|✔|✓|☑|:white_check_mark:|:heavy_check_mark:|yes|true|supported|full|✓\s*yes|✅\s*yes)$",
    re.IGNORECASE,
)
_NEGATIVE_OR_PARTIAL_CELL_RE = re.compile(
    r"^(?:❌|✗|✘|✖|❎|⚠️|⚠|➖|:x:|:heavy_multiplication_x:|:warning:|no|false|none|n/?a|-|—|–|partial|limited|manual|planned)$",
    re.IGNORECASE,
)

# License patterns
_LICENSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AGPL-3.0", re.compile(r"\b(?:GNU\s+)?(?:AGPL|Affero\s+General\s+Public\s+License)[\s-]*v?3(?:\.0)?\b", re.IGNORECASE)),
    ("GPL-3.0", re.compile(r"\b(?:GNU\s+)?(?:GPL|General\s+Public\s+License)[\s-]*v?3(?:\.0)?\b", re.IGNORECASE)),
    ("GPL-2.0", re.compile(r"\b(?:GNU\s+)?(?:GPL|General\s+Public\s+License)[\s-]*v?2(?:\.0)?\b", re.IGNORECASE)),
    ("LGPL", re.compile(r"\b(?:GNU\s+)?(?:LGPL|Lesser\s+General\s+Public\s+License)\b", re.IGNORECASE)),
    ("APACHE-2.0", re.compile(r"\bApache(?:[\s-]+License)?[\s-]*v?2(?:\.0)?\b", re.IGNORECASE)),
    ("BSD-3-CLAUSE", re.compile(r"\bBSD[\s-]*3(?:[\s-]*Clause)?\b", re.IGNORECASE)),
    ("BSD-2-CLAUSE", re.compile(r"\bBSD[\s-]*2(?:[\s-]*Clause)?\b", re.IGNORECASE)),
    ("MPL-2.0", re.compile(r"\b(?:MPL|Mozilla\s+Public\s+License)[\s-]*v?2(?:\.0)?\b", re.IGNORECASE)),
    ("ISC", re.compile(r"\bISC\s+License\b|\blicensed?\s+under\s+(?:the\s+)?ISC\b", re.IGNORECASE)),
    ("MIT", re.compile(r"\bMIT\s+License\b|\blicensed?\s+under\s+(?:the\s+)?MIT\b|\bLICENSE\s*[-–:]\s*MIT\b|badge/license-MIT\b", re.IGNORECASE)),
    ("UNLICENSE", re.compile(r"\b(?:The\s+)?Unlicense\b", re.IGNORECASE)),
    ("CC0", re.compile(r"\bCC0(?:[\s-]*1\.0)?\b", re.IGNORECASE)),
)


# ============================================================================
# Data Models
# ============================================================================


@dataclass
class Finding:
    rule_id: str
    severity: str  # "ERROR" | "WARN" | "INFO"
    file: str
    line: int
    message: str
    fix_hint: str
    auto_fixable: bool = False


@dataclass
class FencedBlock:
    start_line: int
    end_line: int
    lang: str
    content: str


@dataclass
class Heading:
    level: int
    line: int
    text: str
    slug: str


@dataclass
class LinkRef:
    url: str
    label: str
    line: int
    source: str  # "md_link" | "md_ref" | "html_a"


@dataclass
class ImageRef:
    url: str
    alt: Optional[str]  # None means HTML <img> lacked alt attribute
    line: int
    source: str  # "md_image" | "html_img" | "picture_source" | "picture_img"
    theme_scope: str = "both"  # "both" | "dark" | "light"
    picture_id: Optional[int] = None
    width_attr: Optional[str] = None
    height_attr: Optional[str] = None
    is_badge: bool = False


@dataclass
class PictureBlock:
    picture_id: int
    line: int
    dark_sources: list[ImageRef] = field(default_factory=list)
    light_sources: list[ImageRef] = field(default_factory=list)
    other_sources: list[ImageRef] = field(default_factory=list)
    fallback_img: Optional[ImageRef] = None


@dataclass
class HtmlTagEvent:
    tag: str
    attrs: dict[str, Optional[str]]
    line: int
    raw_attrs: list[tuple[str, Optional[str]]]


@dataclass
class TableBlock:
    start_line: int
    end_line: int
    headers: list[str]
    rows: list[list[str]]


@dataclass
class ParsedMarkdown:
    raw_text: str
    lines: list[str]  # 0-indexed list of original lines (line_no = idx + 1)
    code_mask: list[bool]  # True if line is inside fenced code or $$ math block
    comment_mask: list[bool]  # True if entire line is inside HTML comment
    prose_lines: list[str]  # Masked prose per line (1:1 with lines)
    html_clean_lines: list[str]  # Code/inline-code replaced with spaces, comments preserved
    fenced_blocks: list[FencedBlock]
    headings: list[Heading]
    valid_anchors: set[str]
    links: list[LinkRef]
    images: list[ImageRef]
    pictures: list[PictureBlock]
    html_tags: list[HtmlTagEvent]
    video_sources: list[tuple[str, int, str]]
    tables: list[TableBlock]
    suppressions: dict[int, set[str]]  # 1-indexed line -> set of rule IDs (or "ALL")
    uncommented_lines: list[str] = field(default_factory=list)


@dataclass
class AuditReport:
    readme: str
    archetype: str
    lang: str
    summary: dict[str, Any]
    metrics: dict[str, Any]
    findings: list[Finding]

    def to_dict(self) -> dict[str, Any]:
        return {
            "readme": self.readme,
            "archetype": self.archetype,
            "lang": self.lang,
            "summary": self.summary,
            "metrics": self.metrics,
            "findings": [asdict(f) for f in self.findings],
        }


# ============================================================================
# Helper Utilities
# ============================================================================


def _is_external_url(url: str) -> bool:
    u = url.strip().lower()
    return (
        u.startswith("http://")
        or u.startswith("https://")
        or u.startswith("mailto:")
        or u.startswith("tel:")
        or u.startswith("data:")
        or u.startswith("ftp://")
        or u.startswith("irc:")
        or u.startswith("vscode:")
        or u.startswith("//")
    )


def _is_os_abs_path(url: str) -> bool:
    u = url.strip()
    if u.lower().startswith("file:///"):
        return True
    if re.match(r"^[A-Za-z]:[\\/]", u):
        return True
    if re.match(r"^/(?:Users|home)/", u):
        return True
    return False


def _is_badge_url(url: str) -> bool:
    u = url.strip()
    if not u:
        return False
    parsed = urlparse(u)
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    if any(host == bh or host.endswith("." + bh) for bh in _BADGE_EXACT_OR_SUBDOMAIN_HOSTS):
        return True
    path = parsed.path or ""
    for bh, path_pat in _BADGE_HOST_PATH_PATTERNS:
        if (host == bh or host.endswith("." + bh)) and path_pat.search(path):
            return True
    return False


def _strip_inline_code(line: str) -> str:
    """Replace inline code spans (`...` or ``...``) with equal-width spaces."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            ticks = j - i
            close = line.find("`" * ticks, j)
            if close != -1:
                out.append(" " * (close + ticks - i))
                i = close + ticks
                continue
        out.append(line[i])
        i += 1
    return "".join(out)


def _mask_prose_line(line: str) -> str:
    """Return prose-only text for a single line (no inline code, comments, HTML tags, URLs)."""
    s = _strip_inline_code(line)
    # Remove single-line HTML comments
    s = re.sub(r"<!--.*?-->", " ", s)
    # Remove Markdown images ![alt](url) entirely from prose scan
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    # Collapse Markdown links [label](url) -> label (keeping label prose, dropping URL)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    # Remove HTML tags (including attributes src/href/alt/etc.)
    s = re.sub(r"</?[A-Za-z][A-Za-z0-9-]*(?:\s+[^>]*)?/?>", " ", s)
    # Remove bare URLs
    s = re.sub(r"https?://[^\s<>)\"']+", " ", s)
    return s


_CLAUSE_BREAK_RE = re.compile(r"(?:\.(?=\s|$)|[!?;。！？；\n])")


def is_negated_match(text: str, start_idx: int) -> bool:
    """Return True if the match at start_idx is directly negated in the same clause."""
    # Look back to the start of the current sentence/clause (without splitting decimal points like 3.8)
    window_start = max(0, start_idx - 64)
    prefix = text[window_start:start_idx]
    breaks = list(_CLAUSE_BREAK_RE.finditer(prefix))
    if breaks:
        prefix = prefix[breaks[-1].end() :]
    if _EN_NEGATION_RE.search(prefix):
        return True
    if _ZH_NEGATION_RE.search(prefix):
        return True
    return False


def _extract_sentence(text: str, start_idx: int, end_idx: int) -> str:
    """Extract the sentence containing text[start_idx:end_idx] without splitting decimals (e.g. 3.8 MB)."""
    left = 0
    for m in _CLAUSE_BREAK_RE.finditer(text, 0, start_idx):
        left = m.end()
    m_right = _CLAUSE_BREAK_RE.search(text, end_idx)
    right = m_right.start() if m_right else len(text)
    return text[left:right]


def github_slug(text: str) -> str:
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"(\*\*|__|~~)(.*?)\1", r"\2", s)
    s = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", s)
    s = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", s)
    s = s.lower()
    out: list[str] = []
    for ch in s:
        if ch.isalnum() or ch in (" ", "-", "_"):
            out.append(ch)
    return "".join(out).replace(" ", "-")


def exists_case_sensitive(base_dir: Path, rel_path: str) -> tuple[bool, Optional[str]]:
    """
    Verify rel_path exists under base_dir with exact segment case matching,
    even on case-insensitive OSes (Windows / macOS).

    Returns (True, None) if exact match exists.
    Returns (False, actual_rel_path) if a case-mismatched match exists.
    Returns (False, None) if path does not exist at all.
    """
    norm = rel_path.replace("\\", "/")
    parts = [p for p in norm.split("/") if p and p != "."]
    current = base_dir.resolve()
    actual_parts: list[str] = []
    case_mismatch = False

    for part in parts:
        if part == "..":
            current = current.parent
            actual_parts.append("..")
            continue
        if not current.is_dir():
            return False, None
        try:
            entries = os.listdir(current)
        except OSError:
            return False, None
        if part in entries:
            current = current / part
            actual_parts.append(part)
        else:
            lower_map = {e.lower(): e for e in entries}
            matched = lower_map.get(part.lower())
            if matched is not None:
                case_mismatch = True
                current = current / matched
                actual_parts.append(matched)
            else:
                return False, None

    if case_mismatch:
        return False, "/".join(actual_parts)
    return True, None


def _rel_display(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return path.name or path.resolve().name


def _parse_srcset_urls(srcset: str) -> list[str]:
    """Parse HTML srcset attribute into URLs (handling descriptors like 1x / 2x / 800w)."""
    urls: list[str] = []
    for candidate in srcset.split(","):
        token = candidate.strip()
        if not token:
            continue
        url = token.split()[0].strip()
        if url:
            urls.append(url)
    return urls


def _split_md_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    # Split on unescaped pipes
    cells: list[str] = []
    buf: list[str] = []
    escaped = False
    in_code = False
    for ch in s:
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
            buf.append(ch)
        elif ch == "`":
            in_code = not in_code
            buf.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    return cells


_TABLE_SEP_CELL_RE = re.compile(r"^:?-{3,}:?$")


def _is_table_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = _split_md_table_row(line)
    if len(cells) < 2:
        return False
    return all(bool(_TABLE_SEP_CELL_RE.match(c.strip())) for c in cells if c.strip() or True) and all(
        bool(_TABLE_SEP_CELL_RE.match(c.strip())) for c in cells
    )


def _extract_md_links_and_images(
    line: str, line_no: int
) -> tuple[list[LinkRef], list[ImageRef]]:
    """Extract Markdown [label](url) links and ![alt](url) images cleanly (handles nested parens & badges)."""
    links: list[LinkRef] = []
    images: list[ImageRef] = []
    clean = _strip_inline_code(line)
    # Remove single-line HTML comments
    clean = re.sub(r"<!--.*?-->", lambda m: " " * len(m.group(0)), clean)

    n = len(clean)
    i = 0
    while i < n:
        is_img = False
        if clean[i] == "!" and i + 1 < n and clean[i + 1] == "[":
            is_img = True
            bracket_start = i + 1
        elif clean[i] == "[":
            bracket_start = i
        else:
            i += 1
            continue

        # Find matching ']' handling nested [...] (e.g. [![alt](img)](link))
        depth = 0
        j = bracket_start
        while j < n:
            if clean[j] == "\\" and j + 1 < n:
                j += 2
                continue
            if clean[j] == "[":
                depth += 1
            elif clean[j] == "]":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if j >= n or depth != 0:
            i += 1
            continue

        label = clean[bracket_start + 1 : j]
        # Check for immediate '('
        if j + 1 < n and clean[j + 1] == "(":
            p_start = j + 2
            p_depth = 1
            k = p_start
            while k < n and p_depth > 0:
                if clean[k] == "\\" and k + 1 < n:
                    k += 2
                    continue
                if clean[k] == "(":
                    p_depth += 1
                elif clean[k] == ")":
                    p_depth -= 1
                    if p_depth == 0:
                        break
                k += 1
            if p_depth == 0:
                raw_target = clean[p_start:k].strip()
                url = _extract_url_from_md_dest(raw_target)
                if url:
                    if is_img:
                        images.append(
                            ImageRef(
                                url=url,
                                alt=label,
                                line=line_no,
                                source="md_image",
                                is_badge=_is_badge_url(url),
                            )
                        )
                    else:
                        links.append(
                            LinkRef(
                                url=url,
                                label=label,
                                line=line_no,
                                source="md_link",
                            )
                        )
                        # If label itself contains a nested badge image ![alt](img_url), parse inside label too
                        if "![" in label:
                            _, nested_imgs = _extract_md_links_and_images(label, line_no)
                            images.extend(nested_imgs)
                i = k + 1
                continue
        i += 1
    return links, images


def _extract_url_from_md_dest(raw_dest: str) -> str:
    """Strip angle brackets and optional title from a Markdown link destination."""
    s = raw_dest.strip()
    if not s:
        return ""
    if s.startswith("<"):
        end = s.find(">")
        if end != -1:
            return s[1:end].strip()
    # Split off optional title ("..." or '...' or (...)) after whitespace
    parts = s.split()
    return parts[0] if parts else ""


# ============================================================================
# HTML Scanner (using stdlib html.parser)
# ============================================================================


class _ReadmeHTMLScanner(HTMLParser):
    """Collects HTML tags, <picture> blocks, <img>, <a>, <video>, headings, and anchors."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[HtmlTagEvent] = []
        self.pictures: list[PictureBlock] = []
        self.images: list[ImageRef] = []
        self.links: list[LinkRef] = []
        self.video_sources: list[tuple[str, int, str]] = []  # (src, line, tag_kind)
        self.anchor_ids: set[str] = set()
        self.html_headings: list[tuple[int, int, str]] = []

        self._active_picture: Optional[PictureBlock] = None
        self._picture_counter = 0
        self._active_heading: Optional[tuple[int, int, list[str]]] = None
        self._in_video = False
        self._in_inline_svg_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        line_no = self.getpos()[0]
        t = tag.lower()
        attr_dict: dict[str, Optional[str]] = {}
        for k, v in attrs:
            attr_dict[k.lower()] = v

        # Track inline <svg> nesting so inner SVG elements don't trigger unrelated HTML rules
        if t == "svg":
            if self._in_inline_svg_depth == 0:
                self.tags.append(HtmlTagEvent(tag=t, attrs=attr_dict, line=line_no, raw_attrs=attrs))
            self._in_inline_svg_depth += 1
            return
        if self._in_inline_svg_depth > 0:
            return

        self.tags.append(HtmlTagEvent(tag=t, attrs=attr_dict, line=line_no, raw_attrs=attrs))

        # Collect explicit id / name anchors
        for key in ("id", "name"):
            val = attr_dict.get(key)
            if val:
                self.anchor_ids.add(val)
                self.anchor_ids.add(val.lower())

        # HTML headings <h1>..<h6>
        if len(t) == 2 and t[0] == "h" and t[1] in "123456":
            self._active_heading = (int(t[1]), line_no, [])

        # <video> tracking
        if t == "video":
            self._in_video = True
            src = (attr_dict.get("src") or "").strip()
            if src:
                self.video_sources.append((src, line_no, "video"))
            return

        if t == "source" and self._in_video:
            src = (attr_dict.get("src") or "").strip()
            if src:
                self.video_sources.append((src, line_no, "video_source"))
            return

        # <picture> tracking
        if t == "picture":
            self._picture_counter += 1
            self._active_picture = PictureBlock(picture_id=self._picture_counter, line=line_no)
            self.pictures.append(self._active_picture)
            return

        if t == "source" and self._active_picture is not None:
            media = (attr_dict.get("media") or "").lower()
            srcset = attr_dict.get("srcset") or ""
            urls = _parse_srcset_urls(srcset)
            if re.search(r"prefers-color-scheme\s*:\s*dark", media):
                scope = "dark"
            elif re.search(r"prefers-color-scheme\s*:\s*light", media):
                scope = "light"
            else:
                scope = "both"
            for u in urls:
                ref = ImageRef(
                    url=u,
                    alt="",
                    line=line_no,
                    source="picture_source",
                    theme_scope=scope,
                    picture_id=self._active_picture.picture_id,
                    is_badge=_is_badge_url(u),
                )
                if scope == "dark":
                    self._active_picture.dark_sources.append(ref)
                elif scope == "light":
                    self._active_picture.light_sources.append(ref)
                else:
                    self._active_picture.other_sources.append(ref)
                self.images.append(ref)
            return

        if t == "img":
            src = (attr_dict.get("src") or "").strip()
            alt = attr_dict.get("alt") if "alt" in attr_dict else None
            ref = ImageRef(
                url=src,
                alt=alt,
                line=line_no,
                source="picture_img" if self._active_picture is not None else "html_img",
                theme_scope="both",
                picture_id=self._active_picture.picture_id if self._active_picture else None,
                width_attr=attr_dict.get("width"),
                height_attr=attr_dict.get("height"),
                is_badge=_is_badge_url(src),
            )
            if self._active_picture is not None:
                self._active_picture.fallback_img = ref
            if src:
                self.images.append(ref)
            return

        if t == "a":
            href = (attr_dict.get("href") or "").strip()
            if href:
                self.links.append(LinkRef(url=href, label="", line=line_no, source="html_a"))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "svg" and self._in_inline_svg_depth > 0:
            self._in_inline_svg_depth -= 1
            return
        if self._in_inline_svg_depth > 0:
            return
        if t == "video":
            self._in_video = False
            return
        if t == "picture" and self._active_picture is not None:
            # Finalize fallback <img> theme scope: if <picture> provides a dark <source>,
            # fallback <img> serves light/default readers, so scope it to "light".
            pic = self._active_picture
            if pic.fallback_img is not None:
                if pic.dark_sources and not pic.light_sources:
                    pic.fallback_img.theme_scope = "light"
                elif pic.dark_sources and pic.light_sources:
                    pic.fallback_img.theme_scope = "light"
                elif pic.light_sources and not pic.dark_sources:
                    pic.fallback_img.theme_scope = "both"
            self._active_picture = None
        elif (
            self._active_heading is not None
            and len(t) == 2
            and t[0] == "h"
            and t[1] == str(self._active_heading[0])
        ):
            lvl, lno, parts = self._active_heading
            text = "".join(parts).strip()
            self.html_headings.append((lvl, lno, text))
            self._active_heading = None

    def handle_data(self, data: str) -> None:
        if self._active_heading is not None and self._in_inline_svg_depth == 0:
            self._active_heading[2].append(data)


# ============================================================================
# Markdown Structural Parser
# ============================================================================


def _leading_indent_cols(line: str) -> int:
    cols = 0
    for ch in line:
        if ch == " ":
            cols += 1
        elif ch == "\t":
            cols += 4 - (cols % 4)
        else:
            break
    return cols


def parse_markdown(raw_text: str) -> ParsedMarkdown:
    lines = raw_text.splitlines()
    n = len(lines)

    code_mask = [False] * n
    comment_mask = [False] * n
    fenced_blocks: list[FencedBlock] = []
    suppressions: dict[int, set[str]] = {}

    # Pass 1: Fenced code blocks & $$ display math blocks
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_start = 0
    fence_lang = ""
    fence_buf: list[str] = []
    in_math_block = False

    for idx, line in enumerate(lines):
        lno = idx + 1
        if not in_fence:
            if not in_math_block:
                m_open = re.match(r"^\s{0,3}(`{3,}|~{3,})(.*)$", line)
                if m_open:
                    seq = m_open.group(1)
                    info = m_open.group(2).strip()
                    # Backtick info strings cannot contain backticks in CommonMark
                    if seq[0] == "`" and "`" in info:
                        pass
                    else:
                        in_fence = True
                        fence_char = seq[0]
                        fence_len = len(seq)
                        fence_start = lno
                        fence_lang = info.split()[0].lower() if info else ""
                        fence_buf = []
                        code_mask[idx] = True
                        continue
            if re.match(r"^\s*\$\$\s*$", line):
                in_math_block = not in_math_block
                code_mask[idx] = True
                continue
            if in_math_block:
                code_mask[idx] = True
                continue
        else:
            code_mask[idx] = True
            m_close = re.match(rf"^\s{{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", line)
            if m_close:
                fenced_blocks.append(
                    FencedBlock(
                        start_line=fence_start,
                        end_line=lno,
                        lang=fence_lang,
                        content="\n".join(fence_buf),
                    )
                )
                in_fence = False
            else:
                fence_buf.append(line)

    if in_fence:
        fenced_blocks.append(
            FencedBlock(
                start_line=fence_start,
                end_line=n,
                lang=fence_lang,
                content="\n".join(fence_buf),
            )
        )

    # Pass 1b: CommonMark 4-space indented code blocks (outside list continuations)
    list_stack: list[tuple[int, int]] = []
    in_indented_code = False
    prev_blank_or_start = True

    for idx, line in enumerate(lines):
        if code_mask[idx]:
            in_indented_code = False
            prev_blank_or_start = False
            continue

        if not line.strip():
            prev_blank_or_start = True
            continue

        indent = _leading_indent_cols(line)

        if not in_indented_code:
            while list_stack and indent < list_stack[-1][1]:
                if indent >= list_stack[-1][0] and re.match(
                    r"^[ \t]*(?:[-*+]|\d{1,9}[.)])(?:[ \t]+|$)", line
                ):
                    list_stack.pop()
                    break
                list_stack.pop()

        required_code_indent = (list_stack[-1][1] + 4) if list_stack else 4

        if in_indented_code:
            if indent >= required_code_indent:
                code_mask[idx] = True
                prev_blank_or_start = False
                continue
            in_indented_code = False

        if prev_blank_or_start and indent >= required_code_indent:
            code_mask[idx] = True
            in_indented_code = True
            prev_blank_or_start = False
            continue

        m_list = re.match(r"^[ \t]*((?:[-*+])|(?:\d{1,9}[.)]))([ \t]+|$)", line)
        if m_list:
            base_col = list_stack[-1][1] if list_stack else 0
            if indent < base_col + 4:
                marker_len = len(m_list.group(1))
                ws_after = len(m_list.group(2)) if m_list.group(2) else 1
                if "\t" in m_list.group(2) or ws_after > 4:
                    ws_after = 1
                content_col = indent + marker_len + ws_after
                list_stack.append((indent, content_col))

        prev_blank_or_start = False

    # Pass 2: HTML comments (including mid-line multi-line spans) & repo-craft:ignore pragmas
    uncommented_lines: list[str] = list(lines)
    in_comment = False
    pending_ignores: set[str] = set()

    for idx, line in enumerate(lines):
        lno = idx + 1
        if code_mask[idx]:
            uncommented_lines[idx] = ""
            continue

        pragma_tokens: set[str] = set()
        for pm in _IGNORE_PRAGMA_RE.finditer(line):
            for tok in _RULE_TOKEN_RE.findall(pm.group(1).upper()):
                pragma_tokens.add(tok)

        out_chars: list[str] = []
        i = 0
        m_len = len(line)
        saw_comment_on_line = in_comment

        while i < m_len:
            if not in_comment:
                if line[i] == "`":
                    j = i
                    while j < m_len and line[j] == "`":
                        j += 1
                    ticks = j - i
                    close = line.find("`" * ticks, j)
                    if close != -1:
                        out_chars.append(line[i : close + ticks])
                        i = close + ticks
                        continue
                if line.startswith("<!--", i):
                    in_comment = True
                    saw_comment_on_line = True
                    out_chars.append("    ")
                    i += 4
                    continue
                out_chars.append(line[i])
                i += 1
            else:
                if line.startswith("-->", i):
                    in_comment = False
                    out_chars.append("   ")
                    i += 3
                    continue
                out_chars.append(" ")
                i += 1

        uncommented = "".join(out_chars)
        uncommented_lines[idx] = uncommented

        has_visible_content = bool(uncommented.strip())
        if saw_comment_on_line and not has_visible_content:
            comment_mask[idx] = True

        if pragma_tokens:
            if has_visible_content:
                suppressions.setdefault(lno, set()).update(pragma_tokens)
            else:
                pending_ignores.update(pragma_tokens)
        elif has_visible_content and pending_ignores:
            suppressions.setdefault(lno, set()).update(pending_ignores)
            pending_ignores = set()

    # Pass 3: Masked prose lines & HTML-clean lines
    prose_lines: list[str] = [""] * n
    html_clean_lines: list[str] = [""] * n
    for idx in range(n):
        if code_mask[idx] or comment_mask[idx]:
            prose_lines[idx] = ""
            html_clean_lines[idx] = ""
            continue
        u_line = uncommented_lines[idx]
        html_clean_lines[idx] = _strip_inline_code(u_line)
        # Skip externally attributed blockquote lines (> "Quote..." or > “Quote...”)
        s_line = u_line.strip()
        if re.match(r'^>\s*["“「]', s_line):
            prose_lines[idx] = ""
        else:
            prose_lines[idx] = _mask_prose_line(u_line)

    # Pass 4: HTML parsing
    scanner = _ReadmeHTMLScanner()
    scanner.feed("\n".join(html_clean_lines))
    scanner.close()

    # Pass 5: Markdown headings, links, images, reference definitions, tables
    headings_raw: list[tuple[int, int, str]] = []
    links: list[LinkRef] = list(scanner.links)
    images: list[ImageRef] = list(scanner.images)
    ref_defs: dict[str, tuple[str, int]] = {}

    for idx in range(n):
        lno = idx + 1
        if code_mask[idx] or comment_mask[idx]:
            continue
        line = uncommented_lines[idx]

        # Reference link definition: [id]: url "title"
        m_ref = re.match(r"^\s{0,3}\[([^\]]+)\]:\s*(\S+)", line)
        if m_ref:
            ref_id = m_ref.group(1).strip().lower()
            ref_url = _extract_url_from_md_dest(m_ref.group(2))
            if ref_url:
                ref_defs[ref_id] = (ref_url, lno)
                links.append(LinkRef(url=ref_url, label=m_ref.group(1), line=lno, source="md_ref"))
            continue

        # ATX heading
        m_atx = re.match(r"^\s{0,3}(#{1,6})\s+(.+?)(?:\s+#+\s*)?$", line)
        if m_atx:
            headings_raw.append((len(m_atx.group(1)), lno, m_atx.group(2).strip()))

        # Setext heading (look ahead 1 line)
        elif (
            idx + 1 < n
            and not code_mask[idx + 1]
            and not comment_mask[idx + 1]
            and line.strip()
            and not line.lstrip().startswith(("-", "*", "+", ">", "|", "<", "#"))
            and re.match(r"^\s{0,3}(={2,}|-{2,})\s*$", uncommented_lines[idx + 1])
        ):
            lvl = 1 if "=" in uncommented_lines[idx + 1] else 2
            headings_raw.append((lvl, lno, line.strip()))

        # Inline Markdown links & images
        md_links, md_imgs = _extract_md_links_and_images(line, lno)
        links.extend(md_links)
        images.extend(md_imgs)

    # Resolve reference-style images ![alt][id] and links [text][id]
    for idx in range(n):
        lno = idx + 1
        if code_mask[idx] or comment_mask[idx]:
            continue
        clean = _strip_inline_code(uncommented_lines[idx])
        for m in re.finditer(r"(!?)\[([^\]]+)\]\[([^\]]*)\]", clean):
            is_img = m.group(1) == "!"
            label = m.group(2)
            ref_key = (m.group(3) or label).strip().lower()
            if ref_key in ref_defs:
                ref_url, _ = ref_defs[ref_key]
                if is_img:
                    images.append(
                        ImageRef(
                            url=ref_url,
                            alt=label,
                            line=lno,
                            source="md_image",
                            is_badge=_is_badge_url(ref_url),
                        )
                    )
                else:
                    links.append(LinkRef(url=ref_url, label=label, line=lno, source="md_link"))

    # Merge HTML headings with Markdown headings sorted by line
    headings_raw.extend(scanner.html_headings)
    headings_raw.sort(key=lambda h: h[1])

    # Build deduplicated GitHub slugs & valid anchor set
    slug_counts: Counter[str] = Counter()
    headings: list[Heading] = []
    valid_anchors: set[str] = {"top", "readme"}
    valid_anchors.update(scanner.anchor_ids)

    for lvl, lno, text in headings_raw:
        base = github_slug(text)
        if not base:
            continue
        count = slug_counts[base]
        slug_counts[base] += 1
        slug = base if count == 0 else f"{base}-{count}"
        headings.append(Heading(level=lvl, line=lno, text=text, slug=slug))
        valid_anchors.add(slug)
        # Also allow stripped leading hyphen variant (for emoji-prefixed headings)
        trimmed = slug.lstrip("-")
        if trimmed:
            valid_anchors.add(trimmed)

    # Sort links and images in document order
    links.sort(key=lambda lk: lk.line)
    images.sort(key=lambda im: im.line)

    # Pass 6: GFM Tables
    tables: list[TableBlock] = []
    idx = 0
    while idx < n - 1:
        if code_mask[idx] or comment_mask[idx]:
            idx += 1
            continue
        if (
            "|" in uncommented_lines[idx]
            and not code_mask[idx + 1]
            and not comment_mask[idx + 1]
            and _is_table_separator(uncommented_lines[idx + 1])
        ):
            headers = _split_md_table_row(uncommented_lines[idx])
            start_lno = idx + 1
            rows: list[list[str]] = []
            j = idx + 2
            while (
                j < n
                and not code_mask[j]
                and not comment_mask[j]
                and "|" in uncommented_lines[j]
                and uncommented_lines[j].strip()
            ):
                rows.append(_split_md_table_row(uncommented_lines[j]))
                j += 1
            tables.append(
                TableBlock(
                    start_line=start_lno,
                    end_line=j,
                    headers=headers,
                    rows=rows,
                )
            )
            idx = j
            continue
        idx += 1

    return ParsedMarkdown(
        raw_text=raw_text,
        lines=lines,
        code_mask=code_mask,
        comment_mask=comment_mask,
        prose_lines=prose_lines,
        html_clean_lines=html_clean_lines,
        fenced_blocks=fenced_blocks,
        headings=headings,
        valid_anchors=valid_anchors,
        links=links,
        images=images,
        pictures=scanner.pictures,
        html_tags=scanner.tags,
        video_sources=scanner.video_sources,
        tables=tables,
        suppressions=suppressions,
        uncommented_lines=uncommented_lines,
    )


# ============================================================================
# Archetype & Language Auto-Detection
# ============================================================================


def detect_lang(parsed: ParsedMarkdown) -> str:
    prose = "\n".join(parsed.prose_lines)
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", prose))
    ascii_words = len(re.findall(r"\b[A-Za-z]{2,}\b", prose))
    if cjk_count >= 20 and (ascii_words == 0 or (cjk_count / (cjk_count + ascii_words)) >= 0.25):
        return "zh"
    return "en"


def detect_archetype(repo_root: Path, parsed: ParsedMarkdown) -> str:
    # 1. Strong repository file signals
    if (
        (repo_root / "SKILL.md").exists()
        or (repo_root / "action.yml").exists()
        or (repo_root / "action.yaml").exists()
        or (repo_root / "plugin.json").exists()
        or (repo_root / ".claude-plugin").exists()
    ):
        return "plugin"

    if (
        (repo_root / "platformio.ini").exists()
        or any(repo_root.glob("*.kicad_pcb"))
        or any(repo_root.glob("*.ino"))
    ):
        return "hardware"

    pkg_json = repo_root / "package.json"
    if pkg_json.exists():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            engines = pkg.get("engines") or {}
            keywords = pkg.get("keywords") or []
            kw_low = [str(k).strip().lower() for k in keywords if isinstance(k, str)]
            has_plugin_kw = any(
                k in ("plugin", "dsh-plugin", "dsh-plugins", "cordis-plugin", "obsidian-plugin", "vscode-extension", "browser-extension", "chrome-extension", "firefox-extension", "agent-skill", "agent-skills")
                or k.endswith(("-plugin", "-plugins", "-extension"))
                for k in kw_low
            )
            if (
                (isinstance(engines, dict) and "vscode" in engines)
                or any(k in pkg for k in ("dsh", "contributes", "obsidian", "manifest_version"))
                or has_plugin_kw
            ):
                return "plugin"
            if pkg.get("bin"):
                return "cli"
        except (OSError, json.JSONDecodeError):
            pass

    if (
        (repo_root / "src-tauri").exists()
        or (repo_root / "index.html").exists()
        or any(repo_root.glob("vite.config.*"))
        or any(repo_root.glob("next.config.*"))
    ):
        return "app"

    pyproject = repo_root / "pyproject.toml"
    if pyproject.exists():
        try:
            txt = pyproject.read_text(encoding="utf-8", errors="ignore")
            if "[project.scripts]" in txt or "console_scripts" in txt:
                return "cli"
        except OSError:
            pass

    cargo = repo_root / "Cargo.toml"
    if cargo.exists():
        try:
            txt = cargo.read_text(encoding="utf-8", errors="ignore")
            if "[[bin]]" in txt or (repo_root / "src" / "main.rs").exists():
                return "cli"
        except OSError:
            pass

    # 2. README text signals (keep \b for ASCII terms; never wrap CJK terms in \b)
    head_text = "\n".join(parsed.prose_lines[:60]).lower()
    if re.search(
        r"\b(?:agent skill|github action|vs ?code extension|browser extension|ide plugin|dsh plugin|cordis plugin|obsidian plugin)\b|"
        r"(?:工作流插件|浏览器扩展|编辑器插件|一体化.{0,6}插件|主题.{0,6}插件|状态条插件|仪表盘.{0,6}插件)",
        head_text,
    ):
        return "plugin"
    if re.search(r"\b(?:stm32|esp32|arduino|pcb|firmware|gpio|microcontroller)\b|(?:嵌入式|固件|单片机)", head_text):
        return "hardware"
    if re.search(r"\b(?:mcp server|ai agent|llm|ollama|rag|multi-agent)\b|(?:多智能体|智能体)", head_text):
        return "ai-agent"
    if re.search(r"\b(?:desktop app|web app|self-hosted|dashboard|gui)\b|(?:浏览器应用|桌面应用|工作台)", head_text):
        return "app"
    if re.search(r"\b(?:cli|command-line|terminal|tui)\b|(?:命令行|终端工具)", head_text):
        return "cli"
    return "library"


# ============================================================================
# Rule Family 1: GFM & HTML Safety (RC-GFM-001 .. RC-GFM-006)
# ============================================================================


def check_gfm(parsed: ParsedMarkdown, readme_disp: str) -> list[Finding]:
    findings: list[Finding] = []

    # RC-GFM-001: Stripped HTML tags & attributes
    for ev in parsed.html_tags:
        if ev.tag in _STRIPPED_TAGS:
            findings.append(
                Finding(
                    rule_id="RC-GFM-001",
                    severity="ERROR",
                    file=readme_disp,
                    line=ev.line,
                    message=f"GitHub silently strips <{ev.tag}> tags from README Markdown.",
                    fix_hint="Remove the stripped HTML tag; use Primer-safe HTML or self-contained SVGs via <img>.",
                    auto_fixable=False,
                )
            )
            continue

        for attr_name, attr_val in ev.raw_attrs:
            an = attr_name.lower()
            av = (attr_val or "").strip().lower()
            if an in ("style", "class"):
                findings.append(
                    Finding(
                        rule_id="RC-GFM-001",
                        severity="ERROR",
                        file=readme_disp,
                        line=ev.line,
                        message=f"GitHub strips the '{an}=\"...\"' attribute on <{ev.tag}>.",
                        fix_hint=f"Remove '{an}='; use align/width/height attributes or bake styling into an SVG.",
                        auto_fixable=True,
                    )
                )
            elif an == "target" and av == "_blank":
                findings.append(
                    Finding(
                        rule_id="RC-GFM-001",
                        severity="ERROR",
                        file=readme_disp,
                        line=ev.line,
                        message=f"GitHub strips target=\"_blank\" on <{ev.tag}>.",
                        fix_hint='Remove target="_blank" from HTML links.',
                        auto_fixable=True,
                    )
                )

    # RC-GFM-002: Unsupported <video> source
    for src, lno, kind in parsed.video_sources:
        if not src.startswith("https://github.com/user-attachments/assets/"):
            tag_label = "<video>" if kind == "video" else "<video><source>"
            findings.append(
                Finding(
                    rule_id="RC-GFM-002",
                    severity="ERROR",
                    file=readme_disp,
                    line=lno,
                    message=f"Unsupported {tag_label} src '{src}': GitHub only renders github.com/user-attachments/assets/ videos.",
                    fix_hint="Upload the MP4 via GitHub web UI to obtain a https://github.com/user-attachments/assets/<uuid> URL.",
                    auto_fixable=False,
                )
            )

    # RC-GFM-003: CommonMark Blank-Line Trap
    _html_block_opener_re = re.compile(
        r"^\s*(?:"
        r"<(?:div|p|details)\b[^>]*>(?:\s*<summary\b[^>]*>.*?</summary>)?"
        r"|(?:<summary\b[^>]*>.*?)?</summary>"
        r")\s*$",
        re.IGNORECASE,
    )
    _md_block_or_inline_re = re.compile(
        r"^\s*(?:#{1,6}\s+|```|~~~|\|.+\||[-*+]\s+\S|\d+\.\s+\S|>\s+\S)|"
        r"(?:\*\*[^*\n]+\*\*|(?<!\w)__[^_\n]+__(?!\w)|!?\[[^\]\n]+\]\([^)\n]+\)|`[^`\n]+`)"
    )
    lines = parsed.uncommented_lines or parsed.lines
    n = len(lines)
    for idx in range(n - 1):
        if parsed.code_mask[idx] or parsed.comment_mask[idx]:
            continue
        cur = lines[idx]
        nxt = lines[idx + 1]
        if not nxt.strip() or parsed.comment_mask[idx + 1]:
            continue
        if _html_block_opener_re.match(cur):
            nxt_strip = nxt.strip()
            # Raw HTML tags on the next line are valid inside an HTML block
            if re.match(r"^</?[A-Za-z][A-Za-z0-9-]*[\s>/]", nxt_strip):
                continue
            if _md_block_or_inline_re.search(nxt):
                findings.append(
                    Finding(
                        rule_id="RC-GFM-003",
                        severity="ERROR",
                        file=readme_disp,
                        line=idx + 2,
                        message="CommonMark blank-line trap: Markdown syntax immediately follows an HTML block tag without a blank line and will render as literal text.",
                        fix_hint="Insert a blank line between the HTML tag (<div/p/details> or </summary>) and the Markdown content.",
                        auto_fixable=True,
                    )
                )

    # RC-GFM-004: GitHub Alerts integrity
    alert_spans: list[tuple[int, int, str]] = []  # (start_line, end_line, tag)
    idx = 0
    while idx < n:
        if parsed.code_mask[idx] or parsed.comment_mask[idx]:
            idx += 1
            continue
        line = lines[idx]
        lno = idx + 1
        # Check indented or nested alert (e.g. "  > [!NOTE]", "- > [!NOTE]", "> > [!NOTE]", ">> [!NOTE]")
        m_nested = re.match(
            r"^(?:(\s+)|(\s*(?:[-*+]|\d+\.)\s+)|(\s*>+\s*))>\s*\[!([A-Za-z0-9_-]+)\]",
            line,
        )
        if m_nested:
            tag = m_nested.group(4).upper()
            findings.append(
                Finding(
                    rule_id="RC-GFM-004",
                    severity="ERROR",
                    file=readme_disp,
                    line=lno,
                    message=f"GitHub Alert '[!{tag}]' is indented or nested inside a list/blockquote; GitHub renders it as raw text.",
                    fix_hint="Move the alert to column 0 outside lists and other blockquotes.",
                    auto_fixable=False,
                )
            )
            idx += 1
            continue

        m_alert = re.match(r"^>\s*\[!([A-Za-z0-9_-]+)\]\s*$", line)
        if m_alert:
            tag = m_alert.group(1).upper()
            if tag not in _VALID_ALERTS:
                findings.append(
                    Finding(
                        rule_id="RC-GFM-004",
                        severity="ERROR",
                        file=readme_disp,
                        line=lno,
                        message=f"Unrecognized GitHub Alert type '[!{m_alert.group(1)}]'. Valid types: NOTE, TIP, IMPORTANT, WARNING, CAUTION.",
                        fix_hint="Change alert tag to one of [!NOTE], [!TIP], [!IMPORTANT], [!WARNING], or [!CAUTION].",
                        auto_fixable=True,
                    )
                )
            end = idx
            while end + 1 < n and not parsed.code_mask[end + 1] and lines[end + 1].lstrip().startswith(">"):
                end += 1
            alert_spans.append((lno, end + 1, tag))
            idx = end + 1
            continue
        idx += 1

    # Consecutive alerts check
    for a_idx in range(1, len(alert_spans)):
        prev_end = alert_spans[a_idx - 1][1]
        curr_start = alert_spans[a_idx][0]
        between = lines[prev_end : curr_start - 1]
        if all(not b.strip() for b in between):
            findings.append(
                Finding(
                    rule_id="RC-GFM-004",
                    severity="WARN",
                    file=readme_disp,
                    line=curr_start,
                    message="Consecutive GitHub Alerts stacked with no prose or heading between them.",
                    fix_hint="Merge related callouts or separate alerts with body prose/headings.",
                    auto_fixable=False,
                )
            )

    if len(alert_spans) > 3:
        findings.append(
            Finding(
                rule_id="RC-GFM-004",
                severity="WARN",
                file=readme_disp,
                line=alert_spans[3][0],
                message=f"Too many GitHub Alerts ({len(alert_spans)} > 3), which degrades scannability.",
                fix_hint="Keep 1-2 high-signal alerts per README; convert informational callouts to regular prose.",
                auto_fixable=False,
            )
        )

    # RC-GFM-005: Unescaped dual-dollar currency collision
    para_lines: list[tuple[int, str]] = []

    def _flush_para(buf: list[tuple[int, str]]) -> None:
        if not buf:
            return
        joined = " ".join(text for _, text in buf)
        # Strip display math $$...$$ inline if any
        joined = re.sub(r"\$\$.*?\$\$", " ", joined)
        matches = list(re.finditer(r"(?<!\\)(?<!\$)\$\d[\d,.]*", joined))
        if len(matches) >= 2:
            # Find first line containing an unescaped $<digit>
            hit_line = buf[0][0]
            for lno, txt in buf:
                if re.search(r"(?<!\\)(?<!\$)\$\d", txt):
                    hit_line = lno
                    break
            findings.append(
                Finding(
                    rule_id="RC-GFM-005",
                    severity="WARN",
                    file=readme_disp,
                    line=hit_line,
                    message="Multiple unescaped '$' currency amounts in the same paragraph trigger GitHub MathJax rendering.",
                    fix_hint=r"Escape literal dollar signs as '\$' (e.g., '\$10') or wrap code/commands in backticks.",
                    auto_fixable=True,
                )
            )

    for idx, prose in enumerate(parsed.prose_lines):
        lno = idx + 1
        raw = lines[idx]
        if (
            parsed.code_mask[idx]
            or parsed.comment_mask[idx]
            or not raw.strip()
            or re.match(r"^\s{0,3}(?:#{1,6}\s|\||[-*+]\s|\d+\.\s)", raw)
        ):
            _flush_para(para_lines)
            para_lines = []
            if prose.strip() and not parsed.code_mask[idx] and not parsed.comment_mask[idx]:
                # Still check single-line list items / table rows individually
                _flush_para([(lno, prose)])
            continue
        para_lines.append((lno, prose))
    _flush_para(para_lines)

    # RC-GFM-006: Mermaid Safety & Limits
    for blk in parsed.fenced_blocks:
        if blk.lang != "mermaid":
            continue
        size = len(blk.content)
        if size > 50_000:
            findings.append(
                Finding(
                    rule_id="RC-GFM-006",
                    severity="ERROR",
                    file=readme_disp,
                    line=blk.start_line,
                    message=f"Mermaid diagram length ({size} chars) exceeds GitHub's 50,000-character maxTextSize limit.",
                    fix_hint="Split the diagram into smaller focused diagrams or render as a compact SVG.",
                    auto_fixable=False,
                )
            )
        elif size > 35_000:
            findings.append(
                Finding(
                    rule_id="RC-GFM-006",
                    severity="WARN",
                    file=readme_disp,
                    line=blk.start_line,
                    message=f"Mermaid diagram length ({size} chars) approaches GitHub's 50,000-character maxTextSize limit.",
                    fix_hint="Simplify diagram or extract sub-architectures to docs/.",
                    auto_fixable=False,
                )
            )

        # Hardcoded theme in %%{init: ...}%%
        if re.search(
            r"%%\{\s*init\s*:.*?['\"]?theme['\"]?\s*:\s*['\"](?:default|dark|forest|neutral|base)['\"]",
            blk.content,
            re.IGNORECASE | re.DOTALL,
        ):
            findings.append(
                Finding(
                    rule_id="RC-GFM-006",
                    severity="WARN",
                    file=readme_disp,
                    line=blk.start_line,
                    message="Mermaid %%{init:...}%% hardcodes a theme, breaking GitHub's automatic Light/Dark theme switching.",
                    fix_hint="Remove the hardcoded 'theme' override so GitHub matches the viewer's Light/Dark mode.",
                    auto_fixable=True,
                )
            )

        # Unpaired fill: without color: in classDef / style
        for offset, mline in enumerate(blk.content.splitlines(), start=1):
            if re.match(r"^\s*(?:classDef|style)\b", mline, re.IGNORECASE):
                if re.search(r"\bfill\s*:", mline, re.IGNORECASE) and not re.search(
                    r"\bcolor\s*:", mline, re.IGNORECASE
                ):
                    findings.append(
                        Finding(
                            rule_id="RC-GFM-006",
                            severity="WARN",
                            file=readme_disp,
                            line=blk.start_line + offset,
                            message="Mermaid classDef/style sets 'fill:' without paired 'color:', causing contrast failure in Light or Dark mode.",
                            fix_hint="Pair mid-luminance 'fill:' with explicit 'color:#ffffff' (or remove custom fills).",
                            auto_fixable=False,
                        )
                    )

        # Estimated node count > 18
        node_count = _estimate_mermaid_nodes(blk.content)
        if node_count > 18:
            findings.append(
                Finding(
                    rule_id="RC-GFM-006",
                    severity="WARN",
                    file=readme_disp,
                    line=blk.start_line,
                    message=f"Mermaid diagram has ~{node_count} nodes (> 18), making labels unreadable at GitHub's 838px column width.",
                    fix_hint="Keep Mermaid diagrams to <= 12-16 nodes or group components into higher-level subgraphs.",
                    auto_fixable=False,
                )
            )

    return findings


def _estimate_mermaid_nodes(content: str) -> int:
    """Estimate unique node count in a Mermaid diagram."""
    keywords = {
        "flowchart",
        "graph",
        "subgraph",
        "end",
        "classdef",
        "class",
        "style",
        "click",
        "linkstyle",
        "direction",
        "td",
        "tb",
        "lr",
        "rl",
        "bt",
        "sequencediagram",
        "participant",
        "actor",
        "note",
        "loop",
        "alt",
        "else",
        "opt",
        "par",
        "and",
        "rect",
        "activate",
        "deactivate",
        "statediagram",
        "statediagram-v2",
        "state",
    }
    nodes: set[str] = set()
    edge_re = re.compile(
        r"([A-Za-z_][A-Za-z0-9_-]*)\s*(?:\[[^\]]*\]|\([^)]*\)|\{[^}]*\})?\s*"
        r"(?:-->|---|-\.->|==>|-->>|->>|<-->|o--o|x--x)\s*(?:\|[^|]*\|)?\s*"
        r"([A-Za-z_][A-Za-z0-9_-]*)"
    )
    def_re = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_-]*)\s*(?:\[|\(|\{)")
    part_re = re.compile(r"^\s*(?:participant|actor)\s+([A-Za-z_][A-Za-z0-9_-]*)")

    for line in content.splitlines():
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        low_first = s.split()[0].lower()
        if low_first in ("classdef", "style", "linkstyle", "class", "click", "subgraph", "direction"):
            continue
        for m in edge_re.finditer(s):
            for tok in (m.group(1), m.group(2)):
                if tok.lower() not in keywords:
                    nodes.add(tok)
        mp = part_re.match(s)
        if mp:
            nodes.add(mp.group(1))
        md = def_re.match(s)
        if md and md.group(1).lower() not in keywords:
            nodes.add(md.group(1))
    return len(nodes)


# ============================================================================
# Rule Family 2: Visual & Dark/Light Mode (RC-VIS-001 .. RC-VIS-006)
# ============================================================================


def _resolve_local_asset(url: str, readme_dir: Path, repo_root: Path) -> Optional[Path]:
    """Resolve a relative URL to an existing local Path (case-sensitive), else None."""
    if not url or _is_external_url(url) or url.startswith("#") or _is_os_abs_path(url):
        return None
    clean = unquote(url.split("#", 1)[0].split("?", 1)[0]).strip()
    if not clean:
        return None
    if clean.startswith("/"):
        base = repo_root
        rel = clean.lstrip("/")
    else:
        base = readme_dir
        rel = clean
    ok, _ = exists_case_sensitive(base, rel)
    if not ok:
        return None
    p = (base / rel).resolve()
    return p if p.is_file() else None


def _get_asset_dimensions(path: Path) -> Optional[tuple[float, float]]:
    """Return (width, height) for local SVG or raster image."""
    suf = path.suffix.lower()
    if suf == ".svg":
        try:
            root = ET.fromstring(path.read_text(encoding="utf-8", errors="ignore"))
        except (OSError, ET.ParseError):
            return None
        vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
        if vb:
            nums = re.findall(r"[-+]?\d*\.?\d+", vb)
            if len(nums) == 4:
                w, h = float(nums[2]), float(nums[3])
                if w > 0 and h > 0:
                    return (w, h)
        w_s = root.attrib.get("width", "")
        h_s = root.attrib.get("height", "")
        mw = re.match(r"^\s*(\d+(?:\.\d+)?)", w_s)
        mh = re.match(r"^\s*(\d+(?:\.\d+)?)", h_s)
        if mw and mh:
            w, h = float(mw.group(1)), float(mh.group(1))
            if w > 0 and h > 0:
                return (w, h)
        return None

    if HAS_PIL and suf in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
        try:
            with Image.open(path) as im:
                return (float(im.width), float(im.height))
        except Exception:
            return None
    return None


def _analyze_transparent_png(path: Path) -> Optional[dict[str, float]]:
    """Compute transparency & WCAG dark/light contrast metrics for an RGBA PNG/WebP."""
    if not HAS_PIL:
        return None
    try:
        with Image.open(path) as raw_im:
            im = raw_im.convert("RGBA")
            w, h = im.size
            if w <= 0 or h <= 0:
                return None
            # Downsample very large images using NEAREST so pixel colors/alphas aren't interpolated
            if w * h > 512 * 512:
                im.thumbnail((512, 512), Image.Resampling.NEAREST)
            raw_pixels = (
                im.get_flattened_data()
                if hasattr(im, "get_flattened_data")
                else im.getdata()
            )
            pixels = list(raw_pixels)
    except Exception:
        return None

    total = len(pixels)
    if total == 0:
        return None

    transparent_count = 0
    opaque_lums: list[float] = []
    for r, g, b, a in pixels:
        if a < 128:
            transparent_count += 1
        else:
            opaque_lums.append(_rgb_luminance(r, g, b))

    transparent_ratio = transparent_count / total
    if not opaque_lums:
        return {
            "transparent_ratio": transparent_ratio,
            "opaque_count": 0.0,
            "mean_l": 0.0,
            "median_l": 0.0,
            "low_dark_frac": 1.0,
            "low_light_frac": 1.0,
        }

    low_dark = sum(1 for lum in opaque_lums if _contrast_ratio(lum, _LUM_DARK_DEFAULT) < 3.0)
    low_light = sum(1 for lum in opaque_lums if _contrast_ratio(lum, _LUM_LIGHT_DEFAULT) < 3.0)
    n_op = len(opaque_lums)
    return {
        "transparent_ratio": transparent_ratio,
        "opaque_count": float(n_op),
        "mean_l": sum(opaque_lums) / n_op,
        "median_l": statistics.median(opaque_lums),
        "low_dark_frac": low_dark / n_op,
        "low_light_frac": low_light / n_op,
    }


def check_visual(
    parsed: ParsedMarkdown,
    readme_path: Path,
    repo_root: Path,
    readme_disp: str,
    social_preview_path: Optional[Path] = None,
) -> list[Finding]:
    findings: list[Finding] = []
    readme_dir = readme_path.parent
    pil_notice_emitted = False

    def _maybe_emit_pil_info(line_no: int) -> None:
        nonlocal pil_notice_emitted
        if not HAS_PIL and not pil_notice_emitted:
            pil_notice_emitted = True
            findings.append(
                Finding(
                    rule_id="RC-VIS-001",
                    severity="INFO",
                    file=readme_disp,
                    line=line_no,
                    message="Pillow (PIL) is not installed; RGBA transparent PNG contrast and raster dimension checks were skipped.",
                    fix_hint="Install Pillow (`pip install pillow`) to enable pixel-accurate dark/light contrast verification.",
                    auto_fixable=False,
                )
            )

    # RC-VIS-002: Deprecated #gh-dark-mode-only / #gh-light-mode-only fragments
    gh_frag_re = re.compile(r"#gh-(?:dark|light)-mode-only\b", re.IGNORECASE)
    seen_frag_lines: set[int] = set()
    for img in parsed.images:
        if gh_frag_re.search(img.url) and img.line not in seen_frag_lines:
            seen_frag_lines.add(img.line)
            findings.append(
                Finding(
                    rule_id="RC-VIS-002",
                    severity="ERROR",
                    file=readme_disp,
                    line=img.line,
                    message=f"Deprecated GitHub theme fragment in '{img.url}'. It breaks on npm/PyPI/local renderers.",
                    fix_hint='Replace with <picture><source media="(prefers-color-scheme: dark)" srcset="..."><source media="(prefers-color-scheme: light)" srcset="..."><img alt="..." src="..."></picture>.',
                    auto_fixable=True,
                )
            )

    # RC-VIS-003 & RC-VIS-004: <picture> completeness & aspect-ratio drift
    for pic in parsed.pictures:
        has_dark = bool(pic.dark_sources)
        has_light = bool(pic.light_sources)
        has_fallback = pic.fallback_img is not None and bool(pic.fallback_img.url)

        if (has_dark and not has_light) or (has_light and not has_dark) or not has_fallback:
            missing: list[str] = []
            if not has_dark:
                missing.append('dark <source media="(prefers-color-scheme: dark)">')
            if not has_light:
                missing.append('light <source media="(prefers-color-scheme: light)">')
            if not has_fallback:
                missing.append('fallback <img src="..." alt="...">')
            findings.append(
                Finding(
                    rule_id="RC-VIS-003",
                    severity="WARN",
                    file=readme_disp,
                    line=pic.line,
                    message=f"Incomplete <picture> element: missing {', '.join(missing)}.",
                    fix_hint="Include both dark and light <source> elements plus a fallback <img>.",
                    auto_fixable=True,
                )
            )

        # RC-VIS-004: Aspect-ratio drift between dark & light local images
        if has_dark and (has_light or has_fallback):
            dark_path = _resolve_local_asset(pic.dark_sources[0].url, readme_dir, repo_root)
            light_ref = pic.light_sources[0] if has_light else pic.fallback_img
            light_path = (
                _resolve_local_asset(light_ref.url, readme_dir, repo_root)
                if light_ref is not None
                else None
            )
            if dark_path and light_path:
                if (dark_path.suffix.lower() != ".svg" or light_path.suffix.lower() != ".svg") and not HAS_PIL:
                    _maybe_emit_pil_info(pic.line)
                d_dim = _get_asset_dimensions(dark_path)
                l_dim = _get_asset_dimensions(light_path)
                if d_dim and l_dim and d_dim[1] > 0 and l_dim[1] > 0:
                    r_dark = d_dim[0] / d_dim[1]
                    r_light = l_dim[0] / l_dim[1]
                    drift = abs(r_dark - r_light) / r_light
                    if drift > 0.05:
                        findings.append(
                            Finding(
                                rule_id="RC-VIS-004",
                                severity="WARN",
                                file=readme_disp,
                                line=pic.line,
                                message=(
                                    f"<picture> dark ({int(d_dim[0])}x{int(d_dim[1])}) and light "
                                    f"({int(l_dim[0])}x{int(l_dim[1])}) images have {drift:.0%} aspect-ratio drift (> 5%)."
                                ),
                                fix_hint="Export both light and dark variants with identical dimensions/viewBox.",
                                auto_fixable=False,
                            )
                        )

    # RC-VIS-001: Transparent PNG/WebP Dark/Light Invisibility Check
    seen_vis1: set[tuple[str, str, str]] = set()
    for img in parsed.images:
        if img.is_badge:
            continue
        asset_path = _resolve_local_asset(img.url, readme_dir, repo_root)
        if asset_path is None:
            continue
        if asset_path.suffix.lower() not in (".png", ".webp"):
            continue
        if not HAS_PIL:
            _maybe_emit_pil_info(img.line)
            continue

        metrics = _analyze_transparent_png(asset_path)
        if metrics is None or metrics["transparent_ratio"] < 0.15:
            continue

        asset_disp = _rel_display(asset_path, repo_root)

        # Dark-mode invisibility check (skip if explicitly scoped to light mode)
        if img.theme_scope != "light" and (
            metrics["low_dark_frac"] >= 0.65 or metrics["median_l"] < 0.16
        ):
            key = (asset_disp, img.theme_scope, "dark")
            if key not in seen_vis1:
                seen_vis1.add(key)
                findings.append(
                    Finding(
                        rule_id="RC-VIS-001",
                        severity="ERROR",
                        file=asset_disp,
                        line=img.line,
                        message=(
                            f"Transparent {asset_path.suffix.upper().lstrip('.')} has dark foreground "
                            f"(mean L={metrics['mean_l']:.2f}, {metrics['low_dark_frac']:.0%} opaque pixels < 3:1 vs #0d1117) "
                            "and becomes invisible on GitHub Dark Mode."
                        ),
                        fix_hint="Wrap in <picture> with a dark-mode variant, or bake an opaque #ffffff card with padding and 1px #d1d9e0 border.",
                        auto_fixable=True,
                    )
                )

        # Light-mode invisibility check (skip if explicitly scoped to dark mode)
        if img.theme_scope != "dark" and (
            metrics["low_light_frac"] >= 0.65 or metrics["median_l"] > 0.84
        ):
            key = (asset_disp, img.theme_scope, "light")
            if key not in seen_vis1:
                seen_vis1.add(key)
                findings.append(
                    Finding(
                        rule_id="RC-VIS-001",
                        severity="ERROR",
                        file=asset_disp,
                        line=img.line,
                        message=(
                            f"Transparent {asset_path.suffix.upper().lstrip('.')} has bright/white foreground "
                            f"(mean L={metrics['mean_l']:.2f}, {metrics['low_light_frac']:.0%} opaque pixels < 3:1 vs #ffffff) "
                            "and disappears on GitHub Light Mode."
                        ),
                        fix_hint="Wrap in <picture> with a light-mode variant, or bake an opaque #151b23 card frame.",
                        auto_fixable=True,
                    )
                )

    # RC-VIS-005: Hero / Banner Aspect & Resolution Bounds
    for img in parsed.images:
        if img.line > 40 or img.is_badge:
            continue
        # Skip dark-only duplicate if we'll inspect light/fallback or vice versa (check first non-badge hero)
        asset_path = _resolve_local_asset(img.url, readme_dir, repo_root)
        if asset_path is None:
            continue
        # Skip explicitly small icons/emblems (e.g. craft-badge 72x72)
        if img.width_attr:
            mw = re.match(r"^\s*(\d+)\s*(?:px)?$", img.width_attr)
            if mw and int(mw.group(1)) <= 160:
                continue
        dim = _get_asset_dimensions(asset_path)
        if dim is None:
            if asset_path.suffix.lower() != ".svg" and not HAS_PIL:
                _maybe_emit_pil_info(img.line)
            continue
        w, h = dim
        if w <= 160 and h <= 160:
            # Small square logo/emblem, not a full-width hero banner
            continue

        asset_disp = _rel_display(asset_path, repo_root)
        name_and_alt = f"{asset_path.name} {img.alt or ''}".lower()
        is_screenshot_or_demo = bool(
            re.search(
                r"(?:screenshot|showcase|overview|demo|preview|terminal|window|hud|cockpit|panel|workspace|ui|app|dashboard|arch|diagram|\bflow\b|gif)|"
                r"(?:全景|实机|截图|预览|界面|仪表盘|工作台)",
                name_and_alt,
            )
        )
        is_explicit_banner = bool(re.search(r"(?:banner|header|cover|hero[-_]?banner)", name_and_alt))
        is_banner = is_explicit_banner or (
            asset_path.suffix.lower() == ".svg" and not is_screenshot_or_demo
        )

        if w < 800:
            findings.append(
                Finding(
                    rule_id="RC-VIS-005",
                    severity="WARN",
                    file=asset_disp,
                    line=img.line,
                    message=f"Hero image width ({int(w)}px) is below 800px and may appear blurry on Retina displays.",
                    fix_hint="Export hero visual at >= 1280px wide (or 2x Retina 1600px for UI screenshots).",
                    auto_fixable=False,
                )
            )
        elif is_banner and not is_screenshot_or_demo and (h / w) > 0.35:
            findings.append(
                Finding(
                    rule_id="RC-VIS-005",
                    severity="WARN",
                    file=asset_disp,
                    line=img.line,
                    message=f"Hero banner height-to-width ratio ({h / w:.2f} > 0.35, {int(w)}x{int(h)}) pushes key pitch below the fold.",
                    fix_hint="Keep hero banner aspect ratio at ~4:1 (e.g., 1280x320) or slimmer.",
                    auto_fixable=False,
                )
            )
        break  # Evaluate first hero image in top 40 lines

    # RC-VIS-006: Optional Social Preview Verification (--check-social-preview)
    if social_preview_path is not None:
        sp_disp = _rel_display(social_preview_path, repo_root)
        if social_preview_path.is_dir():
            findings.append(
                Finding(
                    rule_id="RC-VIS-006",
                    severity="ERROR",
                    file=sp_disp,
                    line=1,
                    message=f"Social preview path is a directory, not an image file: {sp_disp}.",
                    fix_hint="Pass a 1280x640 opaque PNG file path (e.g., assets/social-preview.png), not a directory.",
                    auto_fixable=False,
                )
            )
        elif not social_preview_path.is_file():
            findings.append(
                Finding(
                    rule_id="RC-VIS-006",
                    severity="ERROR",
                    file=sp_disp,
                    line=1,
                    message=f"Social preview image not found: {sp_disp}",
                    fix_hint="Generate a 1280x640 opaque PNG (< 1 MB) at assets/social-preview.png.",
                    auto_fixable=False,
                )
            )
        else:
            size_bytes = social_preview_path.stat().st_size
            suf = social_preview_path.suffix.lower()
            if suf not in (".png", ".jpg", ".jpeg"):
                findings.append(
                    Finding(
                        rule_id="RC-VIS-006",
                        severity="ERROR",
                        file=sp_disp,
                        line=1,
                        message=f"Social preview must be PNG or JPG (got '{suf}').",
                        fix_hint="Export social preview as an opaque 1280x640 PNG.",
                        auto_fixable=True,
                    )
                )
            if size_bytes >= 1_048_576:
                findings.append(
                    Finding(
                        rule_id="RC-VIS-006",
                        severity="ERROR",
                        file=sp_disp,
                        line=1,
                        message=f"Social preview file size ({size_bytes / 1024:.0f} KB) must be strictly < 1 MB (1,048,576 bytes).",
                        fix_hint="Optimize/quantize PNG with Pillow optimize=True or pngquant/oxipng.",
                        auto_fixable=True,
                    )
                )
            if not HAS_PIL:
                _maybe_emit_pil_info(1)
            else:
                try:
                    with Image.open(social_preview_path) as raw_sp:
                        if raw_sp.format not in ("PNG", "JPEG"):
                            findings.append(
                                Finding(
                                    rule_id="RC-VIS-006",
                                    severity="ERROR",
                                    file=sp_disp,
                                    line=1,
                                    message=f"Social preview image format must be PNG or JPEG (detected '{raw_sp.format}').",
                                    fix_hint="Re-save as lossless opaque PNG.",
                                    auto_fixable=True,
                                )
                            )
                        w, h = raw_sp.size
                        if (w, h) != (1280, 640):
                            findings.append(
                                Finding(
                                    rule_id="RC-VIS-006",
                                    severity="ERROR",
                                    file=sp_disp,
                                    line=1,
                                    message=f"Social preview dimensions are {w}x{h}; GitHub requires exact 1280x640.",
                                    fix_hint="Re-render social preview at exact 1280x640 px.",
                                    auto_fixable=True,
                                )
                            )
                        rgba = raw_sp.convert("RGBA")
                        min_alpha, _ = rgba.getchannel("A").getextrema()
                        if min_alpha < 255:
                            findings.append(
                                Finding(
                                    rule_id="RC-VIS-006",
                                    severity="ERROR",
                                    file=sp_disp,
                                    line=1,
                                    message=f"Social preview contains transparent pixels (min alpha={min_alpha}); must be 100% opaque.",
                                    fix_hint="Composite onto an opaque solid background so social feeds render consistently.",
                                    auto_fixable=True,
                                )
                            )
                except Exception as exc:
                    err_msg = str(exc)
                    for path_variant in {
                        str(social_preview_path),
                        str(social_preview_path.resolve()),
                        social_preview_path.as_posix(),
                        social_preview_path.resolve().as_posix(),
                    }:
                        if path_variant:
                            err_msg = err_msg.replace(path_variant, sp_disp)
                    err_msg = re.sub(
                        r"[A-Za-z]:\\[^\s'\"]+|/(?:Users|home|tmp|var)/[^\s'\"]+",
                        lambda m: Path(m.group(0)).name,
                        err_msg,
                    )
                    findings.append(
                        Finding(
                            rule_id="RC-VIS-006",
                            severity="ERROR",
                            file=sp_disp,
                            line=1,
                            message=f"Could not decode social preview image: {err_msg}",
                            fix_hint="Regenerate a valid 1280x640 opaque PNG at assets/social-preview.png.",
                            auto_fixable=False,
                        )
                    )

    return findings


# ============================================================================
# Rule Family 3: SVG Sanitizer & Portability (RC-SVG-001 .. RC-SVG-005)
# ============================================================================


def _local_name(tag_or_attr: str) -> str:
    if "}" in tag_or_attr:
        return tag_or_attr.rsplit("}", 1)[1].lower()
    return tag_or_attr.lower()


def _check_font_family_unbacked(font_family_value: str) -> Optional[str]:
    """Return offending font name if font-family specifies a web/custom font without system fallback."""
    parts = [p.strip().strip("'\"").lower() for p in font_family_value.split(",") if p.strip()]
    if not parts:
        return None
    has_system_fallback = any(p in _SYSTEM_FONT_FALLBACKS for p in parts)
    if has_system_fallback:
        return None
    # Flag explicit known web fonts or any non-system font lacking a fallback
    for p in parts:
        if p in _KNOWN_WEB_FONTS:
            return p
    return parts[0]


def check_svg(
    parsed: ParsedMarkdown,
    readme_path: Path,
    repo_root: Path,
    readme_disp: str,
) -> list[Finding]:
    findings: list[Finding] = []
    readme_dir = readme_path.parent

    # RC-SVG-001: Inline <svg> in Markdown
    for ev in parsed.html_tags:
        if ev.tag == "svg":
            findings.append(
                Finding(
                    rule_id="RC-SVG-001",
                    severity="ERROR",
                    file=readme_disp,
                    line=ev.line,
                    message="Inline <svg> in Markdown is completely stripped by GitHub's sanitizer.",
                    fix_hint="Save the graphic as a standalone .svg file (e.g., docs/assets/banner.svg) and embed via <picture> / <img>.",
                    auto_fixable=False,
                )
            )

    # Audit every unique local .svg referenced by README
    audited_svgs: set[Path] = set()
    for img in parsed.images:
        if img.is_badge:
            continue
        asset_path = _resolve_local_asset(img.url, readme_dir, repo_root)
        if asset_path is None or asset_path.suffix.lower() != ".svg":
            continue
        if asset_path in audited_svgs:
            continue
        audited_svgs.add(asset_path)

        svg_disp = _rel_display(asset_path, repo_root)
        size_bytes = asset_path.stat().st_size

        # RC-SVG-004 weight check
        if size_bytes > 250 * 1024:
            findings.append(
                Finding(
                    rule_id="RC-SVG-004",
                    severity="ERROR",
                    file=svg_disp,
                    line=img.line,
                    message=f"SVG size ({size_bytes / 1024:.1f} KB) exceeds 250 KB limit.",
                    fix_hint="Simplify vector paths, remove embedded bitmaps, or optimize with svgo.",
                    auto_fixable=False,
                )
            )
        elif size_bytes > 50 * 1024:
            findings.append(
                Finding(
                    rule_id="RC-SVG-004",
                    severity="WARN",
                    file=svg_disp,
                    line=img.line,
                    message=f"SVG size ({size_bytes / 1024:.1f} KB) exceeds 50 KB budget.",
                    fix_hint="Optimize vector geometry and keep README SVGs <= 30-50 KB.",
                    auto_fixable=False,
                )
            )

        try:
            raw_svg = asset_path.read_text(encoding="utf-8", errors="ignore")
            root = ET.fromstring(raw_svg)
        except (OSError, ET.ParseError) as exc:
            findings.append(
                Finding(
                    rule_id="RC-SVG-002",
                    severity="ERROR",
                    file=svg_disp,
                    line=img.line,
                    message=f"Local SVG is not valid XML: {exc}",
                    fix_hint="Fix malformed XML syntax in the SVG file.",
                    auto_fixable=False,
                )
            )
            continue

        # RC-SVG-004: viewBox & <title>
        root_attrs_lower = {_local_name(k): v for k, v in root.attrib.items()}
        if "viewbox" not in root_attrs_lower:
            findings.append(
                Finding(
                    rule_id="RC-SVG-004",
                    severity="ERROR",
                    file=svg_disp,
                    line=img.line,
                    message="SVG root element is missing a 'viewBox' attribute (breaks responsive scaling).",
                    fix_hint='Add viewBox="0 0 <width> <height>" to the root <svg> tag.',
                    auto_fixable=True,
                )
            )

        has_title = False
        blocked_found: set[str] = set()
        ext_res_found: set[str] = set()
        anim_found = False

        for elem in root.iter():
            tag = _local_name(elem.tag)
            if tag == "title" and (elem.text or "").strip():
                has_title = True

            # RC-SVG-002: Blocked elements / active content
            if tag in ("foreignobject", "script", "iframe"):
                blocked_found.add(f"<{tag}>")

            # RC-SVG-003: <link> element
            if tag == "link":
                ext_res_found.add("<link>")

            # RC-SVG-005: SMIL animation tags
            if tag in ("animate", "animatetransform", "animatemotion"):
                anim_found = True

            # Check attributes
            for ak, av in elem.attrib.items():
                an = _local_name(ak)
                val = (av or "").strip()
                if re.match(r"^on[a-z]+$", an):
                    blocked_found.add(f"event attribute '{an}'")
                if re.search(r"javascript\s*:", val, re.IGNORECASE):
                    blocked_found.add("javascript: URI")

                if an == "href" and re.match(r"^(?:https?:)?//", val, re.IGNORECASE):
                    if tag in ("image", "use", "script", "link", "feimage"):
                        ext_res_found.add(f"external <{tag} href=\"{val[:40]}\">")

                if an == "font-family":
                    bad_font = _check_font_family_unbacked(val)
                    if bad_font:
                        ext_res_found.add(f"unbacked font-family '{bad_font}'")

                if an == "style":
                    if re.search(r"url\(\s*['\"]?https?://", val, re.IGNORECASE):
                        ext_res_found.add("external url(http...) in inline style")
                    for mff in re.finditer(r"font-family\s*:\s*([^;]+)", val, re.IGNORECASE):
                        bad_font = _check_font_family_unbacked(mff.group(1))
                        if bad_font:
                            ext_res_found.add(f"unbacked font-family '{bad_font}'")

            # Inspect <style> blocks inside SVG
            if tag == "style" and elem.text:
                css = elem.text
                if re.search(r"@import\b", css, re.IGNORECASE):
                    ext_res_found.add("CSS @import")
                if re.search(r"url\(\s*['\"]?https?://", css, re.IGNORECASE):
                    ext_res_found.add("external url(http...) in <style>")
                if re.search(r"@keyframes\b", css, re.IGNORECASE):
                    anim_found = True
                for mff in re.finditer(r"font-family\s*:\s*([^;}\n]+)", css, re.IGNORECASE):
                    bad_font = _check_font_family_unbacked(mff.group(1))
                    if bad_font:
                        ext_res_found.add(f"unbacked font-family '{bad_font}'")

        if not has_title:
            findings.append(
                Finding(
                    rule_id="RC-SVG-004",
                    severity="WARN",
                    file=svg_disp,
                    line=img.line,
                    message="SVG is missing a <title> element for accessibility.",
                    fix_hint="Add <title>Concise graphic title</title> inside the root <svg>.",
                    auto_fixable=True,
                )
            )

        if blocked_found:
            findings.append(
                Finding(
                    rule_id="RC-SVG-002",
                    severity="ERROR",
                    file=svg_disp,
                    line=img.line,
                    message=f"SVG contains blocked active/unsafe constructs: {', '.join(sorted(blocked_found))}.",
                    fix_hint="Remove <foreignObject>, <script>, javascript: URIs, and on* handlers; use pure SVG primitives.",
                    auto_fixable=False,
                )
            )

        if ext_res_found:
            findings.append(
                Finding(
                    rule_id="RC-SVG-003",
                    severity="ERROR",
                    file=svg_disp,
                    line=img.line,
                    message=f"SVG relies on external resources/web fonts blocked inside <img>: {', '.join(sorted(ext_res_found))}.",
                    fix_hint="Remove @import / external URLs and use system font stacks (e.g., -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif).",
                    auto_fixable=True,
                )
            )

        if anim_found:
            findings.append(
                Finding(
                    rule_id="RC-SVG-005",
                    severity="WARN",
                    file=svg_disp,
                    line=img.line,
                    message="SVG contains SMIL (<animate*>) or CSS @keyframes animations.",
                    fix_hint="Keep README SVGs static; use user-attachments MP4 or small GIFs for motion demos.",
                    auto_fixable=False,
                )
            )

    return findings


# ============================================================================
# Rule Family 4: Links, Anchors & Privacy Hygiene (RC-LNK-001 .. RC-LNK-004)
# ============================================================================

_PLACEHOLDER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "placeholder username/repo",
        re.compile(
            r"\b(?:your[-_]?username|your[-_]?repo(?:sitory)?|your[-_]?name|YOUR_ORG)\b|"
            r"example\.com/your|path/to/(?:image|screenshot|demo|logo|video)",
            re.IGNORECASE,
        ),
    ),
    (
        "unresolved template token",
        re.compile(r"\[insert\s+[^\]]+\]|\b(?:TODO|TBD|FIXME)\s*:", re.IGNORECASE),
    ),
)

_OS_PATH_LEAK_RE = re.compile(
    r"(?:file:///[^\s\"'`<>)]+|"
    r"(?<![A-Za-z0-9_])[A-Za-z]:\\(?:Users|Documents|Desktop|Program\s+Files|Work|[A-Za-z0-9_.-]+)(?:\\[^\s\"'`<>)]+)*|"
    r"(?<![A-Za-z0-9_/])/(?:Users|home)/[A-Za-z0-9_.-]+(?:/[^\s\"'`<>)]*)?)"
)


def _validate_anchor_target(
    frag: str,
    raw_url: str,
    line_no: int,
    valid_anchors: set[str],
    readme_disp: str,
    seen_lnk2: set[tuple[str, int]],
    findings: list[Finding],
    target_disp: Optional[str] = None,
) -> None:
    if re.match(r"^gh-(?:dark|light)-mode-only$", frag, re.IGNORECASE):
        return  # Reported by RC-VIS-002
    if not frag:
        return
    frag_norm = frag.lower()
    if (
        frag not in valid_anchors
        and frag_norm not in valid_anchors
        and frag_norm.lstrip("-") not in valid_anchors
    ):
        key = (raw_url, line_no)
        if key not in seen_lnk2:
            seen_lnk2.add(key)
            if target_disp is not None:
                msg = (
                    f"Broken anchor link '{raw_url}' "
                    f"(no matching heading or HTML id/name in '{target_disp}')."
                )
            else:
                msg = (
                    f"Broken internal anchor link '{raw_url}' "
                    "(no matching heading or HTML id/name)."
                )
            findings.append(
                Finding(
                    rule_id="RC-LNK-002",
                    severity="ERROR",
                    file=readme_disp,
                    line=line_no,
                    message=msg,
                    fix_hint="Update the fragment to match an existing heading slug or add an explicit <a id=\"...\">.",
                    auto_fixable=False,
                )
            )


def _get_markdown_anchors(
    target_path: Path,
    cache: dict[Path, Optional[set[str]]],
) -> Optional[set[str]]:
    """Parse and cache valid GitHub anchor slugs and HTML id/name anchors for a Markdown file."""
    resolved = target_path.resolve()
    if resolved in cache:
        return cache[resolved]
    try:
        raw_text = _read_readme_text(resolved)
    except ReadmeDecodeError:
        cache[resolved] = None
        return None
    parsed_target = parse_markdown(raw_text)
    cache[resolved] = parsed_target.valid_anchors
    return parsed_target.valid_anchors


def check_links(
    parsed: ParsedMarkdown,
    readme_path: Path,
    repo_root: Path,
    readme_disp: str,
) -> list[Finding]:
    findings: list[Finding] = []
    readme_dir = readme_path.parent
    readme_resolved = readme_path.resolve()
    anchor_cache: dict[Path, Optional[set[str]]] = {
        readme_resolved: parsed.valid_anchors,
    }

    # Collect all targets (links + images) for RC-LNK-001, RC-LNK-002, RC-LNK-003
    all_targets: list[tuple[str, int, str]] = []
    for lk in parsed.links:
        all_targets.append((lk.url, lk.line, "link"))
    for im in parsed.images:
        all_targets.append((im.url, im.line, "image"))

    seen_lnk1: set[tuple[str, int]] = set()
    seen_lnk2: set[tuple[str, int]] = set()
    seen_lnk3_lines: set[int] = set()

    for url, line_no, kind in all_targets:
        u = url.strip()
        if not u:
            continue

        # Localhost link/image target -> RC-LNK-003
        if re.match(r"^https?://(?:localhost|127\.0\.0\.1)(?::\d+)?(?:/|$)", u, re.IGNORECASE):
            if line_no not in seen_lnk3_lines:
                seen_lnk3_lines.add(line_no)
                findings.append(
                    Finding(
                        rule_id="RC-LNK-003",
                        severity="ERROR",
                        file=readme_disp,
                        line=line_no,
                        message=f"Localhost URL '{u}' used as a clickable {kind} target.",
                        fix_hint="Use backticks for local dev URLs instead of hyperlinks, or link to a live hosted URL.",
                        auto_fixable=False,
                    )
                )
            continue

        # OS absolute path inside link/image target -> RC-LNK-003
        if _is_os_abs_path(u):
            if line_no not in seen_lnk3_lines:
                seen_lnk3_lines.add(line_no)
                findings.append(
                    Finding(
                        rule_id="RC-LNK-003",
                        severity="ERROR",
                        file=readme_disp,
                        line=line_no,
                        message=f"Local OS absolute path leaked in {kind}: '{u}'.",
                        fix_hint="Replace with a repository-relative path (e.g., docs/assets/demo.png).",
                        auto_fixable=False,
                    )
                )
            continue

        # Internal #anchor link -> RC-LNK-002
        if u.startswith("#"):
            frag = unquote(u[1:]).strip()
            _validate_anchor_target(
                frag, u, line_no, parsed.valid_anchors, readme_disp, seen_lnk2, findings
            )
            continue

        if _is_external_url(u):
            continue

        # Skip obvious placeholder paths (flagged by RC-LNK-003)
        if re.search(r"path/to/(?:image|screenshot|demo|logo|video)", u, re.IGNORECASE):
            continue

        raw_path, _, raw_frag = u.partition("#")
        clean_path = unquote(raw_path.split("?", 1)[0]).strip()
        if not clean_path:
            continue

        # Reject Windows backslash separators in local relative paths
        if "\\" in clean_path:
            key = (clean_path, line_no)
            if key not in seen_lnk1:
                seen_lnk1.add(key)
                posix_candidate = clean_path.replace("\\", "/")
                findings.append(
                    Finding(
                        rule_id="RC-LNK-001",
                        severity="ERROR",
                        file=readme_disp,
                        line=line_no,
                        message=(
                            f"Windows backslash in relative {kind} path '{clean_path}': "
                            "Use POSIX forward slashes '/' instead of Windows backslashes '\\' so links resolve on GitHub Linux."
                        ),
                        fix_hint=f"Replace backslashes with POSIX forward slashes: '{posix_candidate}'.",
                        auto_fixable=True,
                    )
                )
            continue

        # RC-LNK-001: Relative file/asset link (case-sensitive!)
        if clean_path.startswith("/"):
            base = repo_root
            rel = clean_path.lstrip("/")
        else:
            base = readme_dir
            rel = clean_path

        ok, actual = exists_case_sensitive(base, rel)
        if not ok:
            key = (clean_path, line_no)
            if key not in seen_lnk1:
                seen_lnk1.add(key)
                if actual is not None:
                    msg = (
                        f"Case-mismatched relative path '{clean_path}' "
                        f"(actual path on disk is '{actual}'). Works on Windows/macOS but 404s on GitHub Linux."
                    )
                    hint = f"Change '{clean_path}' to exact case '{actual}'."
                else:
                    msg = f"Broken relative {kind} path '{clean_path}' does not exist in repository."
                    hint = "Fix the relative path or commit the missing file/asset."
                findings.append(
                    Finding(
                        rule_id="RC-LNK-001",
                        severity="ERROR",
                        file=readme_disp,
                        line=line_no,
                        message=msg,
                        fix_hint=hint,
                        auto_fixable=actual is not None,
                    )
                )
        elif raw_frag:
            target_path = (base / rel).resolve()
            if (
                target_path.is_file()
                and target_path.suffix.lower() in (".md", ".markdown")
                and not re.search(r"(?:^|[?&])plain=1(?:&|$)", raw_path)
            ):
                target_anchors = _get_markdown_anchors(target_path, anchor_cache)
                if target_anchors is not None:
                    frag = unquote(raw_frag).strip()
                    target_disp = (
                        None
                        if target_path == readme_resolved
                        else _rel_display(target_path, repo_root)
                    )
                    _validate_anchor_target(
                        frag,
                        u,
                        line_no,
                        target_anchors,
                        readme_disp,
                        seen_lnk2,
                        findings,
                        target_disp=target_disp,
                    )

    # RC-LNK-003: Placeholders & OS absolute path leaks across non-code lines
    scan_lines = parsed.uncommented_lines or parsed.lines
    for idx, line in enumerate(scan_lines):
        lno = idx + 1
        if parsed.code_mask[idx] or parsed.comment_mask[idx] or lno in seen_lnk3_lines:
            continue
        no_comments = re.sub(r"<!--.*?-->", " ", line)
        no_inline_code = _strip_inline_code(no_comments)

        # Check OS absolute path leaks (also check raw non-code text so `C:\Users\me` leaks are caught)
        m_os = _OS_PATH_LEAK_RE.search(no_comments)
        if m_os:
            seen_lnk3_lines.add(lno)
            findings.append(
                Finding(
                    rule_id="RC-LNK-003",
                    severity="ERROR",
                    file=readme_disp,
                    line=lno,
                    message=f"Personal/OS absolute path leaked: '{m_os.group(0)}'.",
                    fix_hint="Replace local filesystem paths with repo-relative paths or generic placeholders inside fenced code blocks.",
                    auto_fixable=False,
                )
            )
            continue

        # Check unresolved placeholders (outside inline code spans)
        for label, pat in _PLACEHOLDER_PATTERNS:
            m_ph = pat.search(no_inline_code)
            if m_ph:
                seen_lnk3_lines.add(lno)
                findings.append(
                    Finding(
                        rule_id="RC-LNK-003",
                        severity="ERROR",
                        file=readme_disp,
                        line=lno,
                        message=f"Unresolved {label} found: '{m_ph.group(0)}'.",
                        fix_hint="Replace placeholder tokens with the real owner/repo, URL, or asset path.",
                        auto_fixable=False,
                    )
                )
                break

    # RC-LNK-004: Fragile external image hosts
    seen_lnk4: set[tuple[str, int]] = set()
    for img in parsed.images:
        if not _is_external_url(img.url):
            continue
        host = (urlparse(img.url).hostname or "").lower()
        if any(host == fh or host.endswith("." + fh) for fh in _FRAGILE_HOSTS):
            key = (host, img.line)
            if key not in seen_lnk4:
                seen_lnk4.add(key)
                findings.append(
                    Finding(
                        rule_id="RC-LNK-004",
                        severity="WARN",
                        file=readme_disp,
                        line=img.line,
                        message=f"Image hosted on fragile/ephemeral host '{host}' (risk of link rot or rate-limiting).",
                        fix_hint="Commit static images in the repo (docs/assets/) or upload via GitHub user-attachments.",
                        auto_fixable=False,
                    )
                )

    return findings


# ============================================================================
# Rule Family 5: Layout, Density & Storefront Hygiene (RC-LAY-001 .. RC-LAY-006)
# ============================================================================


def check_layout(
    parsed: ParsedMarkdown,
    readme_path: Path,
    repo_root: Path,
    readme_disp: str,
    archetype: str,
) -> list[Finding]:
    findings: list[Finding] = []
    readme_dir = readme_path.parent

    # RC-LAY-001: Badge bloat, mixed styles, vanity badges (top 50 lines)
    hero_badges = [im for im in parsed.images if im.is_badge and im.line <= 50]
    if len(hero_badges) > 10:
        findings.append(
            Finding(
                rule_id="RC-LAY-001",
                severity="ERROR",
                file=readme_disp,
                line=hero_badges[0].line,
                message=f"Badge wall overload: {len(hero_badges)} badges in hero zone (> 10).",
                fix_hint="Trim to 0-5 high-signal dynamic badges (CI, Registry Version, License).",
                auto_fixable=False,
            )
        )
    elif len(hero_badges) > 6:
        findings.append(
            Finding(
                rule_id="RC-LAY-001",
                severity="WARN",
                file=readme_disp,
                line=hero_badges[0].line,
                message=f"Badge bloat: {len(hero_badges)} badges in hero zone (> 6).",
                fix_hint="Keep <= 5 cohesive, high-signal badges so hero stays scannable.",
                auto_fixable=False,
            )
        )

    badge_styles: set[str] = set()
    vanity_reported = False
    for b in hero_badges:
        qs = parse_qs(urlparse(b.url).query)
        if "style" in qs and qs["style"]:
            badge_styles.add(qs["style"][0].lower())
        if not vanity_reported and (
            _VANITY_BADGE_RE.search(b.url) or _VANITY_BADGE_RE.search(b.alt or "")
        ):
            vanity_reported = True
            findings.append(
                Finding(
                    rule_id="RC-LAY-001",
                    severity="WARN",
                    file=readme_disp,
                    line=b.line,
                    message=f"Vanity badge detected ('{b.alt or b.url[:40]}').",
                    fix_hint="Remove vanity badges (PRs Welcome, Made with Love, hit counters) and keep functional badges only.",
                    auto_fixable=False,
                )
            )
    if len(badge_styles) > 1:
        findings.append(
            Finding(
                rule_id="RC-LAY-001",
                severity="WARN",
                file=readme_disp,
                line=hero_badges[0].line,
                message=f"Mixed badge styles in hero row: {', '.join(sorted(badge_styles))}.",
                fix_hint="Use one consistent Shields.io style (e.g., all 'flat' or all 'flat-square').",
                auto_fixable=True,
            )
        )

    # RC-LAY-002: Above-the-fold value budget (first 45 lines, archetype-aware)
    top_limit = min(45, len(parsed.lines))
    has_title = any(h.level == 1 and h.line <= top_limit for h in parsed.headings) or any(
        (not im.is_badge) and im.line <= 20 for im in parsed.images
    )
    # Concise description: at least one non-heading prose line in top 45 lines
    heading_lines = {h.line for h in parsed.headings}
    desc_lines = [
        lno
        for lno in range(1, top_limit + 1)
        if lno not in heading_lines
        and not parsed.code_mask[lno - 1]
        and not parsed.comment_mask[lno - 1]
        and (
            len(parsed.prose_lines[lno - 1].strip()) >= 12
            or len(re.findall(r"[\u4e00-\u9fff]", parsed.prose_lines[lno - 1])) >= 8
        )
    ]
    has_desc = bool(desc_lines)

    layout_lines = parsed.uncommented_lines or parsed.lines
    has_visual_above_fold = any(
        (not im.is_badge) and im.line <= top_limit for im in parsed.images
    ) or any(
        ev.tag == "video" and ev.line <= top_limit for ev in parsed.html_tags
    ) or any(
        "https://github.com/user-attachments/assets/" in layout_lines[i]
        for i in range(top_limit)
    ) or any(
        blk.lang == "mermaid" and blk.start_line <= top_limit for blk in parsed.fenced_blocks
    )
    has_code_above_fold = any(blk.start_line <= top_limit for blk in parsed.fenced_blocks)
    # Primary nav bar: >= 2 internal #anchor links on one line in top 45 lines
    anchor_links_by_line: Counter[int] = Counter(
        lk.line for lk in parsed.links if lk.url.startswith("#") and lk.line <= top_limit
    )
    has_nav_above_fold = any(cnt >= 2 for cnt in anchor_links_by_line.values())

    # Oversized ASCII art block (> 12 lines) in top 45 lines
    for blk in parsed.fenced_blocks:
        if blk.start_line <= top_limit and blk.lang in ("", "text", "ascii", "txt"):
            blk_lines = blk.content.splitlines()
            if len(blk_lines) > 12:
                art_chars = sum(len(re.findall(r"[|/\\_=*#+\-─│┌┐└┘╔╗╚╝█▓▒░]", ln)) for ln in blk_lines)
                total_chars = max(1, sum(len(ln.strip()) for ln in blk_lines))
                if art_chars / total_chars >= 0.45:
                    findings.append(
                        Finding(
                            rule_id="RC-LAY-002",
                            severity="WARN",
                            file=readme_disp,
                            line=blk.start_line,
                            message=f"Oversized ASCII art block ({len(blk_lines)} lines) pushes value proposition below the fold.",
                            fix_hint="Replace tall ASCII banners with a compact SVG header or concise H1 + pitch.",
                            auto_fixable=False,
                        )
                    )

    non_empty_lines = [ln for ln in parsed.lines if ln.strip()]
    if not non_empty_lines:
        findings.append(
            Finding(
                rule_id="RC-LAY-002",
                severity="ERROR",
                file=readme_disp,
                line=1,
                message="README is empty.",
                fix_hint="Add project title (H1), concise 1-2 sentence description, and visual/code proof.",
                auto_fixable=False,
            )
        )
    else:
        missing_atf: list[str] = []
        if not has_title:
            missing_atf.append("project title (H1)")
        if not has_desc:
            missing_atf.append("concise description")
        if not (has_visual_above_fold or has_code_above_fold or has_nav_above_fold):
            missing_atf.append("concrete proof or action (visual, code snippet, or quick-nav)")
        if missing_atf:
            findings.append(
                Finding(
                    rule_id="RC-LAY-002",
                    severity="WARN",
                    file=readme_disp,
                    line=1,
                    message=f"Above-the-fold budget (first 45 lines) missing: {', '.join(missing_atf)}.",
                    fix_hint="Open with title + 1-2 sentence pitch + immediate visual, code example, or nav bar.",
                    auto_fixable=False,
                )
            )

        # RC-VIS-007: Long visual-first README with zero visual proof anywhere
        has_any_visual = (
            any(not im.is_badge for im in parsed.images)
            or any(ev.tag == "video" for ev in parsed.html_tags)
            or any("https://github.com/user-attachments/assets/" in ln for ln in layout_lines)
            or any(blk.lang == "mermaid" for blk in parsed.fenced_blocks)
        )
        if archetype in ("app", "plugin", "cli", "ai-agent") and len(parsed.lines) >= 100 and not has_any_visual:
            findings.append(
                Finding(
                    rule_id="RC-VIS-007",
                    severity="WARN",
                    file=readme_disp,
                    line=1,
                    message=f"No visual proof found in a {len(parsed.lines)}-line {archetype} README (0 images/demos).",
                    fix_hint="Add a <picture> light/dark banner, real CLI terminal SVG card (gen_assets.py), or UI screenshot above the fold.",
                    auto_fixable=False,
                )
            )
        elif archetype == "app" and not has_visual_above_fold:
            findings.append(
                Finding(
                    rule_id="RC-LAY-002",
                    severity="WARN",
                    file=readme_disp,
                    line=1,
                    message="App archetype README has no visual (screenshot, GIF, or video demo) in the first 45 lines.",
                    fix_hint="Place a crisp framed screenshot or short demo above the fold right after the 1-sentence pitch.",
                    auto_fixable=False,
                )
            )

    # RC-LAY-003: Heading hierarchy
    h1s = [h for h in parsed.headings if h.level == 1]
    if len(h1s) > 1:
        findings.append(
            Finding(
                rule_id="RC-LAY-003",
                severity="WARN",
                file=readme_disp,
                line=h1s[1].line,
                message=f"Multiple H1 headings found ({len(h1s)}); a README should have a single top-level H1.",
                fix_hint="Demote secondary H1 headings to H2 (##).",
                auto_fixable=True,
            )
        )
    elif len(h1s) == 0 and len(parsed.headings) > 0:
        findings.append(
            Finding(
                rule_id="RC-LAY-003",
                severity="WARN",
                file=readme_disp,
                line=parsed.headings[0].line,
                message="README has section headings but no top-level H1 heading.",
                fix_hint="Add a single '# Project Name' (or '<h1 align=\"center\">') at the top.",
                auto_fixable=False,
            )
        )

    for i in range(1, len(parsed.headings)):
        prev_h = parsed.headings[i - 1]
        curr_h = parsed.headings[i]
        if curr_h.level > prev_h.level + 1:
            findings.append(
                Finding(
                    rule_id="RC-LAY-003",
                    severity="WARN",
                    file=readme_disp,
                    line=curr_h.line,
                    message=f"Skipped heading level: H{prev_h.level} jumped directly to H{curr_h.level} ('{curr_h.text}').",
                    fix_hint=f"Use H{prev_h.level + 1} instead of H{curr_h.level} to preserve outline hierarchy.",
                    auto_fixable=True,
                )
            )

    # RC-LAY-004: Wide table overflow risk
    for tbl in parsed.tables:
        if len(tbl.headers) > 6:
            findings.append(
                Finding(
                    rule_id="RC-LAY-004",
                    severity="WARN",
                    file=readme_disp,
                    line=tbl.start_line,
                    message=f"Table has {len(tbl.headers)} columns (> 6), risking horizontal scroll overflow on desktop/mobile.",
                    fix_hint="Trim columns to <= 6 or split into two focused tables.",
                    auto_fixable=False,
                )
            )
        overflow_found = False
        for r_idx, row in enumerate([tbl.headers] + tbl.rows):
            for cell in row:
                # Visible cell text: collapse [label](url) -> label so hidden URLs don't false-positive
                visible = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cell)
                visible = re.sub(r"<[^>]+>", " ", visible).replace("`", "")
                for tok in visible.split():
                    if len(tok) > 60:
                        findings.append(
                            Finding(
                                rule_id="RC-LAY-004",
                                severity="WARN",
                                file=readme_disp,
                                line=tbl.start_line + (0 if r_idx == 0 else r_idx + 1),
                                message=f"Table cell contains an unbreakable {len(tok)}-char token (> 60 chars), forcing horizontal overflow.",
                                fix_hint="Wrap long URLs as short Markdown links [label](url) or break long flags.",
                                auto_fixable=False,
                            )
                        )
                        overflow_found = True
                        break
                if overflow_found:
                    break
            if overflow_found:
                break

    # RC-LAY-005: Oversized local binary assets
    checked_assets: set[Path] = set()
    video_exts = {".mp4", ".mov", ".webm", ".mkv", ".avi"}
    img_exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff", ".ico"}

    asset_refs: list[tuple[str, int]] = [(im.url, im.line) for im in parsed.images]
    asset_refs.extend((lk.url, lk.line) for lk in parsed.links)
    for ev in parsed.html_tags:
        if ev.tag in ("video", "source") and ev.attrs.get("src"):
            asset_refs.append((ev.attrs["src"] or "", ev.line))

    for url, lno in asset_refs:
        asset_path = _resolve_local_asset(url, readme_dir, repo_root)
        if asset_path is None or asset_path in checked_assets:
            continue
        checked_assets.add(asset_path)
        suf = asset_path.suffix.lower()
        size_bytes = asset_path.stat().st_size
        asset_disp = _rel_display(asset_path, repo_root)

        if suf in video_exts and size_bytes > 2 * 1024 * 1024:
            findings.append(
                Finding(
                    rule_id="RC-LAY-005",
                    severity="ERROR",
                    file=asset_disp,
                    line=lno,
                    message=f"Local video asset is {size_bytes / (1024 * 1024):.1f} MB (> 2 MB); committing large videos bloats git history.",
                    fix_hint="Upload MP4 via GitHub web UI to obtain a user-attachments/assets URL instead of committing to git.",
                    auto_fixable=False,
                )
            )
        elif suf in img_exts:
            if size_bytes > 5 * 1024 * 1024:
                findings.append(
                    Finding(
                        rule_id="RC-LAY-005",
                        severity="ERROR",
                        file=asset_disp,
                        line=lno,
                        message=f"Local image asset is {size_bytes / (1024 * 1024):.1f} MB (> 5 MB Camo proxy ceiling).",
                        fix_hint="Compress/resize PNG/GIF to <= 500 KB - 1.5 MB (or use MP4 via user-attachments).",
                        auto_fixable=False,
                    )
                )
            elif size_bytes > 2 * 1024 * 1024:
                findings.append(
                    Finding(
                        rule_id="RC-LAY-005",
                        severity="WARN",
                        file=asset_disp,
                        line=lno,
                        message=f"Local image asset is {size_bytes / (1024 * 1024):.1f} MB (> 2 MB).",
                        fix_hint="Compress PNG/GIF (target <= 500 KB for screenshots, <= 1.5 MB for GIFs).",
                        auto_fixable=False,
                    )
                )

    # RC-LAY-006: Missing or generic image alt text
    for im in parsed.images:
        if im.is_badge or im.source == "picture_source":
            continue
        if im.alt is None:
            findings.append(
                Finding(
                    rule_id="RC-LAY-006",
                    severity="WARN",
                    file=readme_disp,
                    line=im.line,
                    message=f"<img> referencing '{im.url}' is missing an 'alt' attribute.",
                    fix_hint='Add a descriptive alt="..." summarizing what the visual proves.',
                    auto_fixable=False,
                )
            )
            continue
        alt_clean = im.alt.strip()
        alt_norm = re.sub(r"[^\w\u4e00-\u9fff\s-]", "", alt_clean).strip().lower()
        if not alt_clean:
            findings.append(
                Finding(
                    rule_id="RC-LAY-006",
                    severity="WARN",
                    file=readme_disp,
                    line=im.line,
                    message=f"Image '{im.url}' has empty alt text.",
                    fix_hint="Provide concise, descriptive alt text for screen readers and broken-image fallback.",
                    auto_fixable=False,
                )
            )
        elif alt_norm in _GENERIC_ALT_SET or _GENERIC_ALT_NUM_RE.match(alt_norm):
            findings.append(
                Finding(
                    rule_id="RC-LAY-006",
                    severity="WARN",
                    file=readme_disp,
                    line=im.line,
                    message=f"Generic placeholder alt text '{alt_clean}' on image '{im.url}'.",
                    fix_hint="Replace generic alt text with a concrete description of the image content.",
                    auto_fixable=False,
                )
            )

    return findings


# ============================================================================
# Rule Family 6: Anti-Slop (EN-T1, ZH-T1, ST-T2, TD-T3)
# ============================================================================


_COMPARATIVE_OR_NEGATED_LICENSE_RE = re.compile(
    r"(?:"
    r"\b(?:unlike|instead\s+of|rather\s+than|compared\s+(?:to|with)|versus|vs\.?|"
    r"incompatible\s+with|alternative\s+to)\b|"
    r"\b(?:not|no\s+longer|never|without)\s+(?:licensed\s+under|released\s+under|"
    r"distributed\s+under|using|the\s+)?(?:GNU|AGPL|GPL|LGPL|Apache|BSD|MPL|ISC|MIT|Unlicense|CC0)\b|"
    r"\bnot\s+(?:licensed|released|distributed)\b|"
    r"(?:不同于|相比|相较|而不是|而非|并非|不再(?:采用|使用)|区别于)"
    r")",
    re.IGNORECASE,
)

_ATTRIBUTION_LICENSE_RE = re.compile(
    r"(?:"
    r"\b(?:drew\s+reference\s+from|reference(?:d)?\s+from|adapted\s+from|based\s+on|"
    r"inspired\s+by|derived\s+from|borrowed\s+from|absorbed\s+from|forked\s+from|"
    r"ported\s+from|credits?\s+to|attribution)\b|"
    r"(?:参考了?|借鉴了?|改编自|派生自|源自|并入|致谢)"
    r")",
    re.IGNORECASE,
)

_SEAMLESS_TECHNICAL_RE = re.compile(
    r"\bseamless(?:ly)?\s+(?:[a-z0-9-]+\s+){0,2}"
    r"(?:gradient|loop|looping|tile|tiling|texture|pattern|blend|blending|transition|scroll|scrolling|audio|playback)\b",
    re.IGNORECASE,
)

_LICENSE_SECTION_PATS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AGPL-3.0", re.compile(r"\bAGPL\b", re.IGNORECASE)),
    ("GPL-3.0", re.compile(r"\bGPL[\s-]*v?3\b", re.IGNORECASE)),
    ("GPL-2.0", re.compile(r"\bGPL[\s-]*v?2\b", re.IGNORECASE)),
    ("APACHE-2.0", re.compile(r"\bApache\b", re.IGNORECASE)),
    ("BSD-3-CLAUSE", re.compile(r"\bBSD[\s-]*3\b", re.IGNORECASE)),
    ("BSD-2-CLAUSE", re.compile(r"\bBSD[\s-]*2\b", re.IGNORECASE)),
    ("MPL-2.0", re.compile(r"\bMPL\b", re.IGNORECASE)),
    ("ISC", re.compile(r"\bISC\b")),
    ("MIT", re.compile(r"\bMIT\b")),
)


def _is_comparative_license_mention(text: str, start: int, end: int) -> bool:
    clause_sep = re.compile(r"[,.;!?()\[\]\n，。；！？（）]")
    left = 0
    for m in clause_sep.finditer(text, 0, start):
        left = m.end()
    m_right = clause_sep.search(text, end)
    right = m_right.start() if m_right else len(text)
    clause = text[left:right]
    if _COMPARATIVE_OR_NEGATED_LICENSE_RE.search(clause):
        return True
    # Check third-party credit/attribution in the enclosing sentence (preserving parentheses)
    sent_sep = re.compile(r"[.!?;；。\n！？]")
    s_left = 0
    for m in sent_sep.finditer(text, 0, start):
        s_left = m.end()
    before_in_sent = text[s_left:start]
    if _ATTRIBUTION_LICENSE_RE.search(before_in_sent):
        return True
    after = text[end : min(len(text), end + 24)]
    if re.match(r"^\s*(?:vs\.?|versus|instead|相比)\b", after, re.IGNORECASE):
        return True
    return False


def _extract_license_families(
    text: str,
    allow_bare: bool = True,
    check_comparative: bool = True,
) -> list[str]:
    """Return all distinct normalized license families mentioned in text, ordered by first appearance."""
    norm = text.replace("--", "-").replace("_", " ").replace("%20", " ")
    earliest_pos: dict[str, int] = {}
    patterns = list(_LICENSE_PATTERNS) + (list(_LICENSE_SECTION_PATS) if allow_bare else [])
    for fam, pat in patterns:
        for m in pat.finditer(norm):
            if check_comparative and _is_comparative_license_mention(norm, m.start(), m.end()):
                continue
            prev = earliest_pos.get(fam)
            if prev is None or m.start() < prev:
                earliest_pos[fam] = m.start()
            break
    return [fam for fam, _ in sorted(earliest_pos.items(), key=lambda kv: kv[1])]


def _match_license_family(text: str, allow_bare: bool = False) -> Optional[str]:
    fams = _extract_license_families(text, allow_bare=allow_bare, check_comparative=True)
    return fams[0] if fams else None


def _detect_license_from_text(text: str, in_license_section: bool = False) -> Optional[str]:
    return _match_license_family(text, allow_bare=in_license_section)


def _detect_license_fallback(line: str) -> Optional[str]:
    """Detect license only from explicit license declarations or license badges."""
    # 1. Shields.io / Badgen license badge URLs
    for m in re.finditer(r"badge/licen[cs]e[-/]([^/\s?&)\"'>]+)", line, re.IGNORECASE):
        if not _is_comparative_license_mention(line, m.start(), m.end()):
            fam = _match_license_family(m.group(1), allow_bare=True)
            if fam:
                return fam

    # 2. Explicit 'License: <LIC>' or 'License - <LIC>' (including [![License: MIT](...)])
    for m in re.finditer(
        r"(?:^|[\s\[(/*])licen[cs]e(?:\*\*)?\s*[:：\-–]\s*(?:\*\*|`)?([A-Za-z0-9_. -]{2,35})",
        line,
        re.IGNORECASE,
    ):
        if not _is_comparative_license_mention(line, m.start(), m.end()):
            fam = _match_license_family(m.group(1), allow_bare=True)
            if fam:
                return fam

    # 3. Explicit English declaration phrases ('licensed under ...', 'under the <LIC> license')
    for m in re.finditer(
        r"\b(?:(?:licen[cs]ed?|released|distributed|published|available)\s+under(?:\s+the)?|under\s+the)\s+([^.,;!?()\n]{2,50})",
        line,
        re.IGNORECASE,
    ):
        if not _is_comparative_license_mention(line, m.start(), m.end()):
            fam = _match_license_family(m.group(1), allow_bare=True)
            if fam:
                return fam

    # 4. Explicit Chinese declaration phrases ('开源协议/许可协议/许可证', '遵循/采用 <LIC>')
    zh_pats = (
        re.compile(r"(?:遵循|采用|基于|使用)\s*(?:\[|\*\*|`)?([^\s，。；！？,.\n\]`]{2,30})"),
        re.compile(r"(?:开源协议|许可协议|许可证)\s*[:：是为]?\s*(?:\[|\*\*|`)?([A-Za-z0-9_.\- ]{2,30})"),
        re.compile(r"([A-Za-z0-9_.\- ]{2,30})\s*(?:开源协议|许可协议|许可证)"),
    )
    for pat in zh_pats:
        for m in pat.finditer(line):
            if not _is_comparative_license_mention(line, m.start(), m.end()):
                fam = _match_license_family(m.group(1), allow_bare=True)
                if fam:
                    return fam

    # 5. Direct link to LICENSE file whose link text names the license (e.g., [MIT](LICENSE))
    for m in re.finditer(
        r"\[([^\]]{2,30})\]\((?:\./)?LICEN[CS]E(?:\.[A-Za-z0-9]+)?\)",
        line,
        re.IGNORECASE,
    ):
        if not _is_comparative_license_mention(line, m.start(), m.end()):
            fam = _match_license_family(m.group(1), allow_bare=True)
            if fam:
                return fam

    return None


def _detect_license_from_file(path: Path) -> Optional[str]:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    low = content.lower()
    if "permission is hereby granted, free of charge" in low or "mit license" in low:
        return "MIT"
    if "apache license" in low and "version 2.0" in low:
        return "APACHE-2.0"
    if "gnu affero general public license" in low and "version 3" in low:
        return "AGPL-3.0"
    if "gnu general public license" in low:
        if "version 3" in low:
            return "GPL-3.0"
        if "version 2" in low:
            return "GPL-2.0"
    if "gnu lesser general public license" in low:
        return "LGPL"
    if "mozilla public license" in low and "2.0" in low:
        return "MPL-2.0"
    if "isc license" in low or "permission to use, copy, modify, and/or distribute" in low:
        return "ISC"
    if "redistribution and use in source and binary forms" in low:
        if "neither the name" in low or "nor the names of its contributors" in low:
            return "BSD-3-CLAUSE"
        return "BSD-2-CLAUSE"
    if "this is free and unencumbered software released into the public domain" in low:
        return "UNLICENSE"
    if "creative commons" in low and "cc0" in low:
        return "CC0"
    return _detect_license_from_text(content[:800])


def _find_repo_license_file(repo_root: Path) -> Optional[Path]:
    try:
        entries = list(repo_root.iterdir())
    except OSError:
        return None
    for p in entries:
        if p.is_file() and re.match(r"^(?:licen[cs]e|copying)(?:\.[a-z0-9]+)?$", p.name, re.IGNORECASE):
            return p
    return None


def _strip_toml_comment(line: str) -> str:
    in_quote: Optional[str] = None
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_quote == '"' and ch == "\\":
            escaped = True
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None:
            return line[:idx]
    return line


def _fallback_toml_license(text: str, kind: str) -> Optional[str]:
    """Minimal Python 3.10 TOML license extractor when stdlib tomllib is unavailable."""
    section = ""
    for raw_line in text.splitlines():
        line = _strip_toml_comment(raw_line).strip()
        if not line:
            continue
        m_sec = re.match(r"^\[([^\[\]]+)\]$", line)
        if m_sec:
            section = m_sec.group(1).strip()
            continue
        if kind == "pyproject":
            if section in ("", "project", "tool.poetry"):
                m_str = re.match(r'^license\s*=\s*(?:"([^"]*)"|\'([^\']*)\')\s*$', line)
                if m_str:
                    val = (m_str.group(1) or m_str.group(2) or "").strip()
                    if val:
                        return val
                m_tbl = re.match(
                    r'^license\s*=\s*\{[^}]*\btext\s*=\s*(?:"([^"]*)"|\'([^\']*)\')',
                    line,
                )
                if m_tbl:
                    val = (m_tbl.group(1) or m_tbl.group(2) or "").strip()
                    if val:
                        return val
            elif section == "project.license":
                m_txt = re.match(r'^text\s*=\s*(?:"([^"]*)"|\'([^\']*)\')\s*$', line)
                if m_txt:
                    val = (m_txt.group(1) or m_txt.group(2) or "").strip()
                    if val:
                        return val
        elif kind == "cargo" and section in ("", "package", "workspace.package"):
            m_str = re.match(r'^license\s*=\s*(?:"([^"]*)"|\'([^\']*)\')\s*$', line)
            if m_str:
                val = (m_str.group(1) or m_str.group(2) or "").strip()
                if val:
                    return val
    return None


def _parse_toml_file(path: Path) -> Optional[dict[str, Any]]:
    if tomllib is None:
        return None
    try:
        text = path.read_bytes().decode("utf-8-sig")
        data = tomllib.loads(text)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _extract_pyproject_license(path: Path) -> Optional[str]:
    if tomllib is not None:
        data = _parse_toml_file(path)
        if data is None:
            return None
        for container in (data.get("project"), data):
            if isinstance(container, dict):
                lic = container.get("license")
                if isinstance(lic, str) and lic.strip():
                    return lic.strip()
                if isinstance(lic, dict):
                    txt = lic.get("text")
                    if isinstance(txt, str) and txt.strip():
                        return txt.strip()
        tool = data.get("tool")
        if isinstance(tool, dict):
            poetry = tool.get("poetry")
            if isinstance(poetry, dict):
                lic = poetry.get("license")
                if isinstance(lic, str) and lic.strip():
                    return lic.strip()
        return None
    try:
        return _fallback_toml_license(path.read_text(encoding="utf-8-sig", errors="ignore"), "pyproject")
    except OSError:
        return None


def _extract_cargo_license(path: Path) -> Optional[str]:
    if tomllib is not None:
        data = _parse_toml_file(path)
        if data is None:
            return None
        workspace = data.get("workspace")
        workspace_pkg = workspace.get("package") if isinstance(workspace, dict) else None
        for container in (data.get("package"), workspace_pkg, data):
            if isinstance(container, dict):
                lic = container.get("license")
                if isinstance(lic, str) and lic.strip():
                    return lic.strip()
        return None
    try:
        return _fallback_toml_license(path.read_text(encoding="utf-8-sig", errors="ignore"), "cargo")
    except OSError:
        return None


def _extract_manifest_licenses(repo_root: Path) -> list[tuple[str, str]]:
    """Extract explicit license strings from root package.json, pyproject.toml, and Cargo.toml."""
    manifests: list[tuple[str, str]] = []

    pkg_path = repo_root / "package.json"
    if pkg_path.is_file():
        try:
            data = json.loads(pkg_path.read_text(encoding="utf-8-sig", errors="ignore"))
            if isinstance(data, dict):
                lic = data.get("license")
                if isinstance(lic, str) and lic.strip():
                    manifests.append(("package.json", lic.strip()))
        except (OSError, json.JSONDecodeError):
            pass

    pyproject_path = repo_root / "pyproject.toml"
    if pyproject_path.is_file():
        lic = _extract_pyproject_license(pyproject_path)
        if lic:
            manifests.append(("pyproject.toml", lic))

    cargo_path = repo_root / "Cargo.toml"
    if cargo_path.is_file():
        lic = _extract_cargo_license(cargo_path)
        if lic:
            manifests.append(("Cargo.toml", lic))

    return manifests


def _section_ranges(parsed: ParsedMarkdown) -> list[tuple[Heading, int, int]]:
    """Return (heading, start_line, end_line_inclusive) for each heading section."""
    result: list[tuple[Heading, int, int]] = []
    n_lines = len(parsed.lines)
    hs = parsed.headings
    for i, h in enumerate(hs):
        end = n_lines
        for j in range(i + 1, len(hs)):
            if hs[j].level <= h.level:
                end = hs[j].line - 1
                break
        result.append((h, h.line, end))
    return result


def check_antislop(
    parsed: ParsedMarkdown,
    repo_root: Path,
    readme_disp: str,
    requested_lang: str,
    detected_lang: str,
) -> list[Finding]:
    findings: list[Finding] = []
    run_en = requested_lang in ("auto", "en")
    run_zh = requested_lang in ("auto", "zh")

    # ------------------------------------------------------------------
    # Tier 1: EN-T1-* and ZH-T1-* hard slop clichés (ERROR)
    # ------------------------------------------------------------------
    for idx, prose in enumerate(parsed.prose_lines):
        if not prose.strip():
            continue
        lno = idx + 1

        if run_en:
            for rule_id, pat, hint in EN_T1_RULES:
                for m in pat.finditer(prose):
                    if is_negated_match(prose, m.start()):
                        continue
                    if rule_id == "EN-T1-SEAMLESS" and _SEAMLESS_TECHNICAL_RE.match(prose[m.start() :]):
                        continue
                    findings.append(
                        Finding(
                            rule_id=rule_id,
                            severity="ERROR",
                            file=readme_disp,
                            line=lno,
                            message=f"Tier-1 English AI slop cliché detected: '{m.group(0)}'.",
                            fix_hint=hint,
                            auto_fixable=False,
                        )
                    )
                    break  # Once per rule per line

        if run_zh:
            for rule_id, pat, hint in ZH_T1_RULES:
                for m in pat.finditer(prose):
                    if is_negated_match(prose, m.start()):
                        continue
                    findings.append(
                        Finding(
                            rule_id=rule_id,
                            severity="ERROR",
                            file=readme_disp,
                            line=lno,
                            message=f"Tier-1 Chinese AI slop cliché detected: '{m.group(0)}'.",
                            fix_hint=hint,
                            auto_fixable=False,
                        )
                    )
                    break

    # ------------------------------------------------------------------
    # Tier 2: Structural AI tells (WARN)
    # ------------------------------------------------------------------

    # ST-T2-EMOJI-BULLETS: >= 4 consecutive `🚀 **Bold**:` list items
    scan_lines = parsed.uncommented_lines or parsed.lines
    run_count = 0
    run_start_line = 0
    reported_emoji_bullet = False
    for idx, line in enumerate(scan_lines):
        lno = idx + 1
        if parsed.code_mask[idx] or parsed.comment_mask[idx]:
            run_count = 0
            continue
        if not line.strip():
            # Allow a single blank line inside a loose list
            continue
        if _EMOJI_BULLET_RE.match(line):
            if run_count == 0:
                run_start_line = lno
            run_count += 1
            if run_count == 4 and not reported_emoji_bullet:
                reported_emoji_bullet = True
                findings.append(
                    Finding(
                        rule_id="ST-T2-EMOJI-BULLETS",
                        severity="WARN",
                        file=readme_disp,
                        line=run_start_line,
                        message="Uniform emoji-bold bullet wall (>= 4 consecutive '🚀 **Label**: ...' items).",
                        fix_hint="Remove decorative leading emojis; vary rhythm or use plain bold-lead bullets / a concise table.",
                        auto_fixable=True,
                    )
                )
        else:
            run_count = 0

    # ST-T2-HEADING-EMOJIS: >= 4 H2/H3 headings with emoji, OR > 40% (when >= 3 H2/H3)
    h23 = [h for h in parsed.headings if h.level in (2, 3)]
    emoji_h23 = [h for h in h23 if _EMOJI_RE.search(h.text)]
    if len(emoji_h23) >= 4 or (len(h23) >= 3 and (len(emoji_h23) / len(h23)) > 0.40):
        findings.append(
            Finding(
                rule_id="ST-T2-HEADING-EMOJIS",
                severity="WARN",
                file=readme_disp,
                line=emoji_h23[0].line,
                message=f"Emoji-stuffed headings ({len(emoji_h23)}/{len(h23)} H2/H3 headings contain emojis).",
                fix_hint="Use plain typographic headings (e.g., '## Installation', '## Non-Goals').",
                auto_fixable=True,
            )
        )

    # ST-T2-FOLDER-PARAPHRASE & ST-T2-FAKE-WHY (section-based checks)
    sections = _section_ranges(parsed)
    hygiene_label_re = re.compile(
        r"^\s*[-*]\s*(?:[\U0001F300-\U0001FAFF\u2600-\u27BF][\uFE0F\u200D]*\s*)?"
        r"(?:\*\*)?"
        r"(?:modular\s+architecture|clean\s+code|typescript\s+support|easy\s+configuration|"
        r"error\s+handling|cross[- ]platform|well\s+documented|extensible\s+architecture|"
        r"maintainable\s+code|easy\s+to\s+use|developer\s+friendly|user\s+friendly|"
        r"highly\s+configurable|模块化架构|代码清晰|易于扩展|高度可配置|跨平台支持|完善的文档|错误处理)"
        r"(?:\*\*)?\b",
        re.IGNORECASE,
    )
    for h, s_line, e_line in sections:
        h_low = h.text.lower()
        # Folder-paraphrase features
        if re.search(r"(?:features?|highlights?|特性|核心特性|主要功能|功能特点)", h_low):
            hits = [
                lno
                for lno in range(s_line + 1, e_line + 1)
                if not parsed.code_mask[lno - 1] and hygiene_label_re.match(scan_lines[lno - 1])
            ]
            if len(hits) >= 2:
                findings.append(
                    Finding(
                        rule_id="ST-T2-FOLDER-PARAPHRASE",
                        severity="WARN",
                        file=readme_disp,
                        line=hits[0],
                        message=f"Features section lists {len(hits)} generic code-hygiene bullets instead of user-visible capabilities.",
                        fix_hint="Delete generic hygiene filler (Modular Architecture, Clean Code, etc.) and describe concrete user outcomes.",
                        auto_fixable=False,
                    )
                )

        # Fake "Why X?" section
        if re.match(r"^(?:[\U0001F300-\U0001FAFF\u2600-\u27BF]\s*)?(?:why\s+|为什么)", h_low):
            body = " ".join(
                parsed.prose_lines[lno - 1].strip()
                for lno in range(s_line + 1, e_line + 1)
                if parsed.prose_lines[lno - 1].strip()
            )
            has_comparison = bool(
                re.search(
                    r"(?:\bunlike\b|\binstead\s+of\b|\bwhereas\b|\bcompared\s+to\b|\brather\s+than\b|"
                    r"\bexisting\b|\btraditional\b|\bproblem\b|\bwithout\b|相比|不同于|而不是|传统|现有)",
                    body,
                    re.IGNORECASE,
                )
            )
            has_number = bool(re.search(r"\d+", body))
            cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", body))
            effective_len = len(body) + 2 * cjk_chars
            if effective_len < 120 or (not has_comparison and not has_number):
                findings.append(
                    Finding(
                        rule_id="ST-T2-FAKE-WHY",
                        severity="WARN",
                        file=readme_disp,
                        line=h.line,
                        message=f"'Why' section ('{h.text}') is too short or lacks concrete comparison against alternatives.",
                        fix_hint="State the specific failure of existing tools with concrete deltas, or remove the section.",
                        auto_fixable=False,
                    )
                )

    # ST-T2-TEMPLATE-ROT: Boilerplate leftovers
    non_code_text_lines = [
        (idx + 1, scan_lines[idx])
        for idx in range(len(scan_lines))
        if not parsed.code_mask[idx] and not parsed.comment_mask[idx]
    ]
    template_line_re = re.compile(
        r"(?:(?:Built|Made)\s+with\s+(?:❤️|❤|:heart:)|Happy\s+coding!?|"
        r"-\s*\[\s*\]\s*(?:Add\s+more\s+features|Improve\s+documentation|Write\s+more\s+tests))",
        re.IGNORECASE,
    )
    template_hit = False
    for lno, raw_ln in non_code_text_lines:
        m = template_line_re.search(_strip_inline_code(raw_ln))
        if m:
            template_hit = True
            findings.append(
                Finding(
                    rule_id="ST-T2-TEMPLATE-ROT",
                    severity="WARN",
                    file=readme_disp,
                    line=lno,
                    message=f"Boilerplate template rot detected: '{m.group(0)}'.",
                    fix_hint="Delete generic README template leftovers.",
                    auto_fixable=False,
                )
            )
            break
    if not template_hit:
        joined_non_code = "\n".join(raw_ln for _, raw_ln in non_code_text_lines)
        m_fork = re.search(
            r"Fork\s+the\s+Project[\s\S]{0,160}Create\s+your\s+Feature\s+Branch",
            joined_non_code,
            re.IGNORECASE,
        )
        if m_fork:
            # Find approximate line
            hit_lno = next(
                (lno for lno, raw_ln in non_code_text_lines if re.search(r"Fork\s+the\s+Project", raw_ln, re.IGNORECASE)),
                1,
            )
            findings.append(
                Finding(
                    rule_id="ST-T2-TEMPLATE-ROT",
                    severity="WARN",
                    file=readme_disp,
                    line=hit_lno,
                    message="Boilerplate Best-README-Template Contributing checklist detected ('Fork the Project...').",
                    fix_hint="Replace generic Git fork instructions with project-specific test/PR commands or link CONTRIBUTING.md.",
                    auto_fixable=False,
                )
            )

    # ST-T2-VAGUE-ADJECTIVES (H1 + intro + feature/overview sections, metric-proximity exempt)
    first_h2_line = next((h.line for h in parsed.headings if h.level == 2), len(parsed.lines) + 1)
    vague_scan_lines: set[int] = set(range(1, first_h2_line))
    for h, s_line, e_line in sections:
        if re.search(
            r"(?:features?|overview|about|summary|highlights?|why|特性|功能|简介|特点|优势|为什么)",
            h.text,
            re.IGNORECASE,
        ):
            vague_scan_lines.update(range(s_line, e_line + 1))

    vague_reported = 0
    for lno in sorted(vague_scan_lines):
        if lno < 1 or lno > len(parsed.prose_lines):
            continue
        prose = parsed.prose_lines[lno - 1]
        if not prose.strip():
            continue
        pats: list[re.Pattern[str]] = []
        if run_en:
            pats.append(_VAGUE_EN_RE)
        if run_zh:
            pats.append(_VAGUE_ZH_RE)

        hit_word: Optional[str] = None
        for pat in pats:
            for m in pat.finditer(prose):
                if is_negated_match(prose, m.start()):
                    continue
                sentence = _extract_sentence(prose, m.start(), m.end())
                if _METRIC_EXEMPT_RE.search(sentence):
                    continue
                hit_word = m.group(0)
                break
            if hit_word:
                break

        if hit_word:
            vague_reported += 1
            findings.append(
                Finding(
                    rule_id="ST-T2-VAGUE-ADJECTIVES",
                    severity="WARN",
                    file=readme_disp,
                    line=lno,
                    message=f"Unquantified adjective '{hit_word}' without a concrete metric in the same sentence.",
                    fix_hint="Pair with a real number/unit (e.g., '18 ms', '3.8 MB binary', '0 runtime deps') or delete the adjective.",
                    auto_fixable=False,
                )
            )
            if vague_reported >= 3:
                break

    # ST-T2-ANTITHESIS: >= 2 occurrences of formulaic AI contrast cadence
    antithesis_en = re.compile(
        r"\b(?:not\s+just|isn'?t\s+just|more\s+than\s+just)\s+[^.\n]{2,45}[,—–-]\s*(?:it'?s|but)\b",
        re.IGNORECASE,
    )
    antithesis_zh = re.compile(r"(?:不只是|不仅是)[^。\n]{2,25}(?:更是|而是)")
    anti_hits: list[int] = []
    for idx, prose in enumerate(parsed.prose_lines):
        if not prose.strip():
            continue
        if run_en:
            for _ in antithesis_en.finditer(prose):
                anti_hits.append(idx + 1)
        if run_zh:
            for _ in antithesis_zh.finditer(prose):
                anti_hits.append(idx + 1)
    if len(anti_hits) >= 2:
        findings.append(
            Finding(
                rule_id="ST-T2-ANTITHESIS",
                severity="WARN",
                file=readme_disp,
                line=anti_hits[0],
                message=f"Formulaic AI antithesis cadence repeated {len(anti_hits)} times ('not just X — it's Y').",
                fix_hint="Rewrite as direct declarative statements of what the tool does.",
                auto_fixable=False,
            )
        )

    # ST-T2-EMDASH-SPAM (English prose only; ignore Chinese ——)
    if detected_lang == "en" and run_en:
        all_prose = "\n".join(parsed.prose_lines)
        word_count = len(re.findall(r"\b[A-Za-z0-9_'-]+\b", all_prose))
        emdash_lines: list[int] = []
        emdash_total = 0
        for idx, prose in enumerate(parsed.prose_lines):
            # Ignore double em-dash (Chinese style) and table cells
            cleaned = prose.replace("——", "")
            cnt = cleaned.count("\u2014")
            if cnt > 0:
                emdash_total += cnt
                emdash_lines.append(idx + 1)
        budget = max(3.0, word_count / 120.0)
        if emdash_total > budget:
            findings.append(
                Finding(
                    rule_id="ST-T2-EMDASH-SPAM",
                    severity="WARN",
                    file=readme_disp,
                    line=emdash_lines[0],
                    message=f"Excessive em-dash ('—') cadence: {emdash_total} uses across {word_count} words (budget <= {int(budget)}).",
                    fix_hint="Replace stacked em-dashes with periods, colons, or parentheses.",
                    auto_fixable=False,
                )
            )

    # ST-T2-README-BLOAT: > 500 lines without docs/ link or <details>
    if len(parsed.lines) > 500:
        has_details = any(ev.tag == "details" for ev in parsed.html_tags)
        has_docs_link = any(
            re.search(r"(?:^|/)docs/", lk.url, re.IGNORECASE)
            for lk in parsed.links
            if not _is_external_url(lk.url)
        )
        if not has_details and not has_docs_link:
            findings.append(
                Finding(
                    rule_id="ST-T2-README-BLOAT",
                    severity="WARN",
                    file=readme_disp,
                    line=1,
                    message=f"Monolithic README ({len(parsed.lines)} lines > 500) with no <details> folding or docs/ links.",
                    fix_hint="Move deep API/config reference into docs/ or fold lengthy tables inside <details>.",
                    auto_fixable=False,
                )
            )

    # ------------------------------------------------------------------
    # Tier 3: Trust Destroyers (ERROR)
    # ------------------------------------------------------------------

    # TD-T3-UNBACKED-BENCH: Unsourced multiplier claims without table/link/hardware within +-15 lines
    for idx, prose in enumerate(parsed.prose_lines):
        if not prose.strip():
            continue
        lno = idx + 1
        m_bench = _BENCH_CLAIM_RE.search(prose)
        if not m_bench:
            continue
        if is_negated_match(prose, m_bench.start()):
            continue
        if not _has_benchmark_backing(parsed, lno, window=15):
            findings.append(
                Finding(
                    rule_id="TD-T3-UNBACKED-BENCH",
                    severity="ERROR",
                    file=readme_disp,
                    line=lno,
                    message=f"Unbacked performance/size multiplier claim '{m_bench.group(0)}' with no table, benchmark link, or hardware note within +/-15 lines.",
                    fix_hint="Add a reproducible benchmark table, link to bench script, or hardware/dataset footnote — or remove the multiplier claim.",
                    auto_fixable=False,
                )
            )

    # TD-T3-LICENSE-MISMATCH: Missing or conflicting LICENSE
    readme_license: Optional[str] = None
    readme_license_line = 1
    # Check License section first
    for h, s_line, e_line in sections:
        if re.search(r"(?:licen[cs]e|开源协议|许可协议|许可证|许可(?:与|及|和|\s|$))", h.text, re.IGNORECASE):
            sec_text = "\n".join(
                scan_lines[lno - 1]
                for lno in range(s_line + 1, e_line + 1)
                if not parsed.code_mask[lno - 1] and not parsed.comment_mask[lno - 1]
            )
            lic = _detect_license_from_text(sec_text, in_license_section=True)
            if lic:
                readme_license = lic
                readme_license_line = h.line
                break
    # Fallback: check explicit license declarations or badges across README
    if readme_license is None:
        for idx, line in enumerate(scan_lines):
            if parsed.code_mask[idx] or parsed.comment_mask[idx]:
                continue
            lic = _detect_license_fallback(line)
            if lic:
                readme_license = lic
                readme_license_line = idx + 1
                break

    if readme_license is not None:
        lic_file = _find_repo_license_file(repo_root)
        if lic_file is None:
            findings.append(
                Finding(
                    rule_id="TD-T3-LICENSE-MISMATCH",
                    severity="ERROR",
                    file=readme_disp,
                    line=readme_license_line,
                    message=f"README claims '{readme_license}' license, but no LICENSE file exists in repository root.",
                    fix_hint=f"Commit a matching LICENSE ({readme_license}) file in the repo root.",
                    auto_fixable=False,
                )
            )
        else:
            actual_lic = _detect_license_from_file(lic_file)
            if actual_lic is not None and actual_lic != readme_license:
                findings.append(
                    Finding(
                        rule_id="TD-T3-LICENSE-MISMATCH",
                        severity="ERROR",
                        file=readme_disp,
                        line=readme_license_line,
                        message=f"License mismatch: README states '{readme_license}' while {lic_file.name} is '{actual_lic}'.",
                        fix_hint=f"Align README license claim with {lic_file.name} ('{actual_lic}').",
                        auto_fixable=False,
                    )
                )

        for manifest_name, manifest_lic_raw in _extract_manifest_licenses(repo_root):
            manifest_fams = _extract_license_families(
                manifest_lic_raw, allow_bare=True, check_comparative=False
            )
            if manifest_fams and readme_license not in manifest_fams:
                manifest_spec = (
                    manifest_fams[0]
                    if len(manifest_fams) == 1
                    else " / ".join(manifest_fams)
                )
                findings.append(
                    Finding(
                        rule_id="TD-T3-LICENSE-MISMATCH",
                        severity="ERROR",
                        file=readme_disp,
                        line=readme_license_line,
                        message=(
                            f"License mismatch: README states '{readme_license}' "
                            f"while {manifest_name} specifies '{manifest_spec}'."
                        ),
                        fix_hint=f"Align README license claim with {manifest_name} ('{manifest_spec}').",
                        auto_fixable=False,
                    )
                )

    # TD-T3-RIGGED-TABLE: Rigged all-✅ comparison matrix
    for tbl in parsed.tables:
        num_cols = len(tbl.headers)
        num_rows = len(tbl.rows)
        if num_cols < 3 or num_rows < 3:
            continue
        # Evaluate each candidate tool column (cols 1..num_cols-1)
        col_stats: list[tuple[int, int, int]] = []  # (aff_count, neg_count, total)
        for c in range(1, num_cols):
            aff = 0
            neg = 0
            for row in tbl.rows:
                val = row[c].strip() if c < len(row) else ""
                if _AFFIRMATIVE_CELL_RE.match(val):
                    aff += 1
                elif _NEGATIVE_OR_PARTIAL_CELL_RE.match(val):
                    neg += 1
            col_stats.append((aff, neg, num_rows))

        # Must look like a boolean/checkmark comparison matrix across tool columns
        is_matrix = all((aff + neg) / max(1, tot) >= 0.60 for aff, neg, tot in col_stats)
        if not is_matrix:
            continue

        # Check if one column has 100% checkmarks while ALL other tool columns have < 35%
        for winner_idx, (w_aff, _, w_tot) in enumerate(col_stats):
            if w_aff == w_tot:
                others = [st for j, st in enumerate(col_stats) if j != winner_idx]
                if others and all((o_aff / max(1, o_tot)) < 0.35 for o_aff, _, o_tot in others):
                    winner_name = tbl.headers[winner_idx + 1]
                    findings.append(
                        Finding(
                            rule_id="TD-T3-RIGGED-TABLE",
                            severity="ERROR",
                            file=readme_disp,
                            line=tbl.start_line,
                            message=(
                                f"Rigged comparison table: '{winner_name}' has 100% checkmarks while every competitor "
                                "column has < 35%."
                            ),
                            fix_hint="Concede 1-2 genuine axes where incumbents win, or replace checkmarks with factual descriptors.",
                            auto_fixable=False,
                        )
                    )
                    break

    return findings


def _has_benchmark_backing(parsed: ParsedMarkdown, line_no: int, window: int = 15) -> bool:
    """Return True if a benchmark table, benchmark link, or hardware note appears within +-window lines."""
    lo = max(1, line_no - window)
    hi = min(len(parsed.lines), line_no + window)

    # 1. Markdown table intersecting [lo, hi] that contains numeric measurement data
    for tbl in parsed.tables:
        if tbl.end_line >= lo and tbl.start_line <= hi:
            has_numeric_cell = any(
                re.search(r"\d", cell)
                for row in tbl.rows
                for cell in row
            )
            if has_numeric_cell:
                return True

    # 2. Benchmark link or hardware/dataset footnote inside [lo, hi]
    chunk_lines = parsed.uncommented_lines or parsed.lines
    chunk = "\n".join(chunk_lines[lo - 1 : hi])
    if _BENCH_LINK_RE.search(chunk):
        return True
    if _BENCH_HARDWARE_RE.search(chunk):
        return True
    return False


# ============================================================================
# Orchestrator, Scoring & Formatters
# ============================================================================


def _is_suppressed(finding: Finding, suppressions: dict[int, set[str]]) -> bool:
    rules = suppressions.get(finding.line)
    if not rules:
        return False
    return "ALL" in rules or finding.rule_id.upper() in rules


def compute_score(findings: list[Finding]) -> int:
    penalty = 0
    for f in findings:
        if f.severity == "ERROR":
            if f.rule_id.startswith("TD-T3-"):
                penalty += 25
            else:
                penalty += 15
        elif f.severity == "WARN":
            penalty += 5
    return max(0, 100 - penalty)


class ReadmeDecodeError(ValueError):
    """Raised when a README file appears to be binary or invalidly encoded."""


def _has_control_garbage(text: str) -> bool:
    for ch in text:
        code = ord(ch)
        if code < 32 and ch not in ("\n", "\r", "\t"):
            return True
        if 0x7F <= code <= 0x9F:
            return True
        if code in (0xFFFE, 0xFFFF, 0xFFFD) or 0xD800 <= code <= 0xDFFF:
            return True
    return False


def _read_readme_text(readme_path: Path, display_path: Optional[Path] = None) -> str:
    label = display_path if display_path is not None else readme_path
    try:
        raw = readme_path.read_bytes()
    except OSError as exc:
        raise ReadmeDecodeError(f"Error: Unable to read {label}: {exc}") from exc

    if not raw:
        return ""

    if raw.startswith(b"\xef\xbb\xbf"):
        if b"\x00" in raw:
            raise ReadmeDecodeError(
                f"Error: {label} appears to be a binary or non-UTF-8 file."
            )
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ReadmeDecodeError(
                f"Error: {label} appears to be a binary or non-UTF-8 file."
            ) from exc

    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        raise ReadmeDecodeError(
            f"Error: {label} appears to be a binary or non-UTF-8 file."
        )

    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise ReadmeDecodeError(
                f"Error: {label} appears to be a binary or non-UTF-8 file."
            ) from exc
        if (
            _has_control_garbage(text)
            or (len(text) < 2 and not text.isascii())
            or any(unicodedata.category(ch) in ("Cn", "Cs") for ch in text)
        ):
            raise ReadmeDecodeError(
                f"Error: {label} appears to be a binary or non-UTF-8 file."
            )
        return text

    if b"\x00" in raw:
        raise ReadmeDecodeError(
            f"Error: {label} appears to be a binary or non-UTF-8 file."
        )

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ReadmeDecodeError(
            f"Error: {label} appears to be a binary or non-UTF-8 file."
        ) from exc


def check_bilingual_sync(
    parsed: ParsedMarkdown,
    peer_path: Path,
    repo_root: Path,
    readme_disp: str,
) -> list[Finding]:
    """Compare primary README against its bilingual peer for structural, visual, and version drift."""
    findings: list[Finding] = []
    peer_disp = _rel_display(peer_path.resolve(), repo_root)
    if not peer_path.is_file():
        findings.append(
            Finding(
                rule_id="RC-I18N-001",
                severity="ERROR",
                file=readme_disp,
                line=1,
                message=f"Bilingual peer README not found: {peer_disp}.",
                fix_hint="Provide an existing bilingual README path (e.g., README.en.md, README_ZH.md, or README.zh-CN.md).",
                auto_fixable=False,
            )
        )
        return findings

    peer_text = _read_readme_text(peer_path.resolve(), display_path=peer_path)
    peer_parsed = parse_markdown(peer_text)

    h2_a = sum(1 for h in parsed.headings if h.level == 2)
    h2_b = sum(1 for h in peer_parsed.headings if h.level == 2)
    if abs(h2_a - h2_b) > 1:
        findings.append(
            Finding(
                rule_id="RC-I18N-001",
                severity="WARN",
                file=readme_disp,
                line=1,
                message=f"Bilingual H2 section drift: {readme_disp} has {h2_a} H2 headings vs {peer_disp} ({h2_b}).",
                fix_hint="Keep major H2 sections aligned across bilingual READMEs so readers get parity.",
                auto_fixable=False,
            )
        )

    imgs_a = {im.url.split("#")[0].strip() for im in parsed.images if not im.is_badge and not _is_external_url(im.url)}
    imgs_b = {im.url.split("#")[0].strip() for im in peer_parsed.images if not im.is_badge and not _is_external_url(im.url)}
    if imgs_a != imgs_b:
        only_a = sorted(imgs_a - imgs_b)
        only_b = sorted(imgs_b - imgs_a)
        parts = []
        if only_a:
            parts.append(f"only in {readme_disp}: {', '.join(only_a[:3])}")
        if only_b:
            parts.append(f"only in {peer_disp}: {', '.join(only_b[:3])}")
        findings.append(
            Finding(
                rule_id="RC-I18N-001",
                severity="WARN",
                file=readme_disp,
                line=1,
                message=f"Bilingual local image drift ({'; '.join(parts)}).",
                fix_hint="Ensure both bilingual READMEs embed the same visual assets.",
                auto_fixable=False,
            )
        )

    badges_a = sum(1 for im in parsed.images if im.is_badge and im.line <= 50)
    badges_b = sum(1 for im in peer_parsed.images if im.is_badge and im.line <= 50)
    if abs(badges_a - badges_b) > 1:
        findings.append(
            Finding(
                rule_id="RC-I18N-001",
                severity="WARN",
                file=readme_disp,
                line=1,
                message=f"Bilingual hero badge count drift: {readme_disp} has {badges_a} vs {peer_disp} ({badges_b}).",
                fix_hint="Sync hero badge rows between bilingual READMEs.",
                auto_fixable=False,
            )
        )

    semver_re = re.compile(r"\bv(\d+\.\d+\.\d+)\b")
    vers_a = sorted(set(semver_re.findall("\n".join(parsed.prose_lines))))
    vers_b = sorted(set(semver_re.findall("\n".join(peer_parsed.prose_lines))))
    if vers_a and vers_b and vers_a[-1] != vers_b[-1]:
        findings.append(
            Finding(
                rule_id="RC-I18N-001",
                severity="WARN",
                file=readme_disp,
                line=1,
                message=f"Bilingual version drift: {readme_disp} mentions v{vers_a[-1]} vs {peer_disp} (v{vers_b[-1]}).",
                fix_hint="Update stale version mentions across both bilingual READMEs.",
                auto_fixable=False,
            )
        )

    return findings


def audit_readme(
    readme_path: Path,
    repo_root: Optional[Path] = None,
    archetype: str = "auto",
    lang: str = "auto",
    social_preview_path: Optional[Path] = None,
    strict: bool = False,
    bilingual_peer: Optional[Path] = None,
) -> AuditReport:
    readme_resolved = readme_path.resolve()
    root_resolved = (repo_root or readme_resolved.parent).resolve()
    readme_disp = _rel_display(readme_resolved, root_resolved)

    raw_text = _read_readme_text(readme_resolved, display_path=readme_path)
    parsed = parse_markdown(raw_text)

    detected_lang = detect_lang(parsed) if lang == "auto" else lang
    resolved_archetype = (
        detect_archetype(root_resolved, parsed) if archetype == "auto" else archetype
    )

    all_findings: list[Finding] = []
    all_findings.extend(check_gfm(parsed, readme_disp))
    all_findings.extend(
        check_visual(parsed, readme_resolved, root_resolved, readme_disp, social_preview_path)
    )
    all_findings.extend(check_svg(parsed, readme_resolved, root_resolved, readme_disp))
    all_findings.extend(check_links(parsed, readme_resolved, root_resolved, readme_disp))
    all_findings.extend(
        check_layout(parsed, readme_resolved, root_resolved, readme_disp, resolved_archetype)
    )
    all_findings.extend(
        check_antislop(parsed, root_resolved, readme_disp, lang, detected_lang)
    )
    if bilingual_peer is not None:
        all_findings.extend(check_bilingual_sync(parsed, bilingual_peer, root_resolved, readme_disp))

    # Apply inline <!-- repo-craft:ignore RULE_ID --> suppressions
    filtered = [f for f in all_findings if not _is_suppressed(f, parsed.suppressions)]

    # Deterministic ordering: severity (ERROR -> WARN -> INFO), then line, then rule_id
    sev_order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    filtered.sort(key=lambda f: (sev_order.get(f.severity, 9), f.line, f.rule_id, f.file))

    error_count = sum(1 for f in filtered if f.severity == "ERROR")
    warning_count = sum(1 for f in filtered if f.severity == "WARN")
    info_count = sum(1 for f in filtered if f.severity == "INFO")
    score = compute_score(filtered)
    passed = (error_count == 0 and score >= 85) and (not strict or warning_count == 0)

    prose_joined = "\n".join(parsed.prose_lines)
    alert_scan_lines = parsed.uncommented_lines or parsed.lines
    metrics = {
        "line_count": len(parsed.lines),
        "word_count": len(re.findall(r"\b[A-Za-z0-9_'-]+\b", prose_joined)),
        "cjk_char_count": len(re.findall(r"[\u4e00-\u9fff]", prose_joined)),
        "heading_count": len(parsed.headings),
        "badge_count": sum(1 for im in parsed.images if im.is_badge),
        "alert_count": sum(
            1
            for idx, ln in enumerate(alert_scan_lines)
            if not parsed.code_mask[idx] and re.match(r"^>\s*\[![A-Za-z0-9_-]+\]\s*$", ln)
        ),
        "mermaid_count": sum(1 for b in parsed.fenced_blocks if b.lang == "mermaid"),
        "image_count": sum(1 for im in parsed.images if not im.is_badge),
        "picture_count": len(parsed.pictures),
        "table_count": len(parsed.tables),
        "pillow_available": HAS_PIL,
    }

    summary = {
        "score": score,
        "errors": error_count,
        "warnings": warning_count,
        "info": info_count,
        "passed": passed,
    }

    return AuditReport(
        readme=readme_disp,
        archetype=resolved_archetype,
        lang=detected_lang,
        summary=summary,
        metrics=metrics,
        findings=filtered,
    )


def format_text(report: AuditReport) -> str:
    s = report.summary
    status = "PASS" if s["passed"] else "FAIL"
    out: list[str] = [
        f"repo-craft audit: {report.readme} (archetype={report.archetype}, lang={report.lang})",
        "=" * 72,
    ]

    for sev in ("ERROR", "WARN", "INFO"):
        group = [f for f in report.findings if f.severity == sev]
        if not group:
            continue
        out.append(f"\n{sev} ({len(group)}):")
        for f in group:
            out.append(f"  [{f.rule_id}] {f.file}:{f.line} — {f.message}")
            out.append(f"      fix: {f.fix_hint}")

    if not report.findings:
        out.append("\nNo issues found.")

    out.append("")
    out.append("-" * 72)
    reason = ""
    if not s["passed"] and s["errors"] == 0:
        if s["score"] < 85:
            reason = f" (below 85/100 pass gate)"
        elif s["warnings"] > 0:
            reason = f" (strict mode: {s['warnings']} warning(s))"
    out.append(
        f"Scorecard: {status}{reason} | Score: {s['score']}/100 | "
        f"Errors: {s['errors']} | Warnings: {s['warnings']} | Info: {s['info']}"
    )
    return "\n".join(out)


def format_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


# ============================================================================
# CLI Entrypoint
# ============================================================================


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audit_readme.py",
        description="Deterministic README & Storefront Auditor for repo-craft.",
    )
    parser.add_argument("readme_path", help="Path to README Markdown file to audit.")
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Repository root directory (defaults to README's parent directory).",
    )
    parser.add_argument(
        "--archetype",
        choices=ARCHETYPES,
        default="auto",
        help="Project archetype (default: auto).",
    )
    parser.add_argument(
        "--lang",
        choices=LANGS,
        default="auto",
        help="Primary language for anti-slop checks (default: auto).",
    )
    parser.add_argument(
        "--check-social-preview",
        dest="social_preview",
        default=None,
        help="Optional path to 1280x640 social preview image to validate (RC-VIS-006).",
    )
    parser.add_argument(
        "--check-bilingual",
        dest="bilingual_peer",
        default=None,
        help="Optional path to translated peer README to check structural/visual/version sync (RC-I18N-001).",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--json",
        dest="json_flag",
        action="store_true",
        help="Alias for --format json.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Also exit 1 when any WARN finding is present.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    readme_path = Path(args.readme_path)
    if not readme_path.is_file():
        print(f"Error: README file not found: {readme_path}", file=sys.stderr)
        return 2

    repo_root = Path(args.repo_root) if args.repo_root else readme_path.resolve().parent
    social_preview = Path(args.social_preview) if args.social_preview else None
    bilingual_peer = Path(args.bilingual_peer) if args.bilingual_peer else None

    try:
        report = audit_readme(
            readme_path=readme_path,
            repo_root=repo_root,
            archetype=args.archetype,
            lang=args.lang,
            social_preview_path=social_preview,
            strict=args.strict,
            bilingual_peer=bilingual_peer,
        )
    except ReadmeDecodeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    out_fmt = "json" if args.json_flag else args.format
    if out_fmt == "json":
        print(format_json(report))
    else:
        print(format_text(report))

    return 0 if report.summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
