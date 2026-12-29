#!/usr/bin/env python3
"""
Empirical GitHub README & metadata miner for repo-craft Group 2 benchmark.
Categories:
  - app (~25 desktop/web/self-hosted breakout apps)
  - plugin (~20 editor/browser/platform extensions & plugins)
  - hardware (~12 hardware/embedded/robotics open-source repos)
  - contrast-low (~15 recently active 5-40 star repos, strictly anonymized)

Run with: python -B mine_group2.py
Token is obtained strictly in memory via `gh auth token` and NEVER printed or written.
"""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import datetime as dt
import email.utils
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Target repositories
# ---------------------------------------------------------------------------

APP_REPOS = [
    "immich-app/immich",
    "excalidraw/excalidraw",
    "usememos/memos",
    "louislam/uptime-kuma",
    "actualbudget/actual",
    "AppFlowy-IO/AppFlowy",
    "toeverything/AFFiNE",
    "marimo-team/marimo",
    "syncthing/syncthing",
    "localsend/localsend",
    "rustdesk/rustdesk",
    "lapce/lapce",
    "zed-industries/zed",
    "ghostty-org/ghostty",
    "alacritty/alacritty",
    "spacedriveapp/spacedrive",
    "hoppscotch/hoppscotch",
    "usebruno/bruno",
    "plausible/analytics",
    "umami-software/umami",
    "paperless-ngx/paperless-ngx",
    "mealie-recipes/mealie",
    "gethomepage/homepage",
    "glanceapp/glance",
    "Stirling-Tools/Stirling-PDF",
]

APP_BACKUPS = [
    "pocketbase/pocketbase",
    "open-webui/open-webui",
    "logseq/logseq",
]

PLUGIN_REPOS = [
    "folke/lazy.nvim",
    "folke/tokyonight.nvim",
    "folke/trouble.nvim",
    "catppuccin/catppuccin",
    "refined-github/refined-github",
    "darkreader/darkreader",
    "gorhill/uBlock",
    "zsviczian/obsidian-excalidraw-plugin",
    "blacksmithgu/obsidian-dataview",
    "gitkraken/vscode-gitlens",
    "usernamehw/vscode-error-lens",
    "raycast/extensions",
    "philc/vimium",
    "tridactyl/tridactyl",
    "ajayyy/SponsorBlock",
    "2dust/v2rayN",
    "clash-verge-rev/clash-verge-rev",
    "neovim/nvim-lspconfig",
    "nvim-telescope/telescope.nvim",
    "obsidian-tasks-group/obsidian-tasks",
]

PLUGIN_BACKUPS = [
    "mgmeyers/obsidian-kanban",
    "stevearc/oil.nvim",
    "eamodio/vscode-gitlens",
]

HARDWARE_REPOS = [
    "esphome/esphome",
    "Klipper3d/klipper",
    "qmk/qmk_firmware",
    "zmkfirmware/zmk",
    "flipperdevices/flipperzero-firmware",
    "meshtastic/firmware",
    "arendst/Tasmota",
    "micropython/micropython",
    "SlimeVR/SlimeVR-Tracker-ESP",
    "PX4/PX4-Autopilot",
    "betaflight/betaflight",
    "MarlinFirmware/Marlin",
]

HARDWARE_BACKUPS = [
    "Koenkk/zigbee2mqtt",
    "espressif/esp-idf",
]

CONTRAST_TARGET_COUNT = 16

OUTPUT_JSON = Path(__file__).resolve().parents[1] / "data" / "group2_app_plugin_hw.json"
SCRATCH_README_DIR: Path | None = None

# ---------------------------------------------------------------------------
# GitHub API helpers (token strictly in memory)
# ---------------------------------------------------------------------------


def get_gh_token() -> str:
    proc = subprocess.run(
        ["gh", "auth", "token"],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    token = proc.stdout.strip()
    if not token:
        raise RuntimeError("Empty token returned by `gh auth token`")
    return token


def gh_get_json(url: str, token: str, retries: int = 2) -> tuple[dict[str, Any] | None, int, dict[str, str]]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "repo-craft-research-miner/1.0",
    }
    last_status = 0
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body), resp.status, resp_headers
        except urllib.error.HTTPError as e:
            last_status = e.code
            resp_headers = {k.lower(): v for k, v in e.headers.items()} if e.headers else {}
            if e.code in (404, 451):
                return None, e.code, resp_headers
            if e.code in (403, 429) and attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            if e.code >= 500 and attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            return None, e.code, resp_headers
        except Exception:
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            return None, last_status, {}
    return None, last_status, {}


def get_github_server_date(token: str) -> dt.date:
    _, _, headers = gh_get_json("https://api.github.com/rate_limit", token)
    date_hdr = headers.get("date")
    if date_hdr:
        try:
            parsed = email.utils.parsedate_to_datetime(date_hdr)
            return parsed.date()
        except Exception:
            pass
    return dt.datetime.now(dt.timezone.utc).date()


# ---------------------------------------------------------------------------
# README feature extraction
# ---------------------------------------------------------------------------

BADGE_URL_PATTERNS = re.compile(
    r"(?:"
    r"img\.shields\.io|shields\.io|badgen\.net|codecov\.io|coveralls\.io|"
    r"badge\.fury\.io|goreportcard\.com/badge|api\.codeclimate\.com|"
    r"scrutinizer-ci\.com|sonarcloud\.io/api/project_badges|"
    r"travis-ci\.(?:org|com)|circleci\.com|ci\.appveyor\.com|"
    r"github\.com/[^/\s]+/[^/\s]+/(?:actions/)?workflows/[^/\s]+/badge\.svg|"
    r"repology\.org/badge|badges\.gitter\.im|opencollective\.com/[^/\s]+/badge|"
    r"buymeacoffee\.com|ko-fi\.com/img|discord\.com/api/guilds/[^/\s]+/widget|"
    r"discordapp\.com/api/guilds/[^/\s]+/widget|pepy\.tech/badge|static\.pepy\.tech|"
    r"trendshift\.io/api/badge|visitor-badge|hits\.seeyoufarm\.com|komarev\.com/ghpvc|"
    r"crowdin\.com/badges|weblate\.org/widgets|translate\.codeberg\.org/widgets|"
    r"flathub\.org/api/badge|f-droid\.org/badge|snapcraft\.io/[^/\s]+/badge|"
    r"play\.google\.com/intl/[^/\s]+/badges|wakatime\.com/badge|deepsource\.io|"
    r"snyk\.io/test/|bestpractices\.coreinfrastructure\.org|bestpractices\.dev|"
    r"api\.securityscorecards\.dev|app\.codacy\.com/project/badge|"
    r"gitpod\.io/button|vercel\.com/button|railway\.app/button|"
    r"render\.com/images/deploy|heroku\.com/images/deploy|replit\.com/badge|"
    r"liberapay\.com|paypalobjects\.com|custom-icon-badges|"
    r"img\.badgesize\.io|bundlephobia\.com|david-dm\.org|libraries\.io|"
    r"jitpack\.io/v/|img\.microbadger\.com|dockeri\.co|ghcr\.io/|"
    r"chrome-web-store.*badge|addons\.mozilla\.org.*badge|"
    r"dcbadge\.|zenodo\.org/badge/|inlang\.com/badge|deepwiki\.com/badge|"
    r"api\.scorecard\.dev/|insights\.linuxfoundation\.org/api/badge|"
    r"api\.star-history\.com/badge|"
    r"/(?:badges?|shields?)/[^/\s]+\.(?:svg|png)|/api/badge(?:/|\?|$)|"
    r"/badge(?:\.(?:svg|png)|/|\?|$)"
    r")",
    re.IGNORECASE,
)

AVATAR_OR_SPONSOR_TRACKER_PATTERNS = re.compile(
    r"(?:avatars\.githubusercontent\.com|contrib\.rocks|opencollective\.com/[^/\s]+/(?:sponsor|backer|individual)|"
    r"images\.opencollective\.com|pixel\.|analytics\.|scarf\.sh)",
    re.IGNORECASE,
)

LOGO_BANNER_HINT = re.compile(
    r"(?:logo|banner|hero|header|wordmark|icon|brand|title|cover|mascot|emblem)",
    re.IGNORECASE,
)

AI_SLOP_PHRASES: list[tuple[str, re.Pattern[str]]] = [
    ("delve", re.compile(r"\bdelve(?:s|d|ing)?\b", re.I)),
    ("tapestry", re.compile(r"\btapestry\b", re.I)),
    ("in today's fast-paced", re.compile(r"\bin today'?s fast[- ]paced\b", re.I)),
    ("look no further", re.compile(r"\blook no further\b", re.I)),
    ("harness the power", re.compile(r"\bharness(?:ing)? the power\b", re.I)),
    ("unlock the full potential", re.compile(r"\bunlock(?:ing)? the (?:full )?potential\b", re.I)),
    ("game-changer", re.compile(r"\bgame[- ]changer\b", re.I)),
    ("revolutionize", re.compile(r"\brevolutioniz(?:e|es|ing|ed)\b", re.I)),
    ("cutting-edge", re.compile(r"\bcutting[- ]edge\b", re.I)),
    ("state-of-the-art", re.compile(r"\bstate[- ]of[- ]the[- ]art\b", re.I)),
    ("next-generation", re.compile(r"\bnext[- ]gen(?:eration)?\b", re.I)),
    ("seamless", re.compile(r"\bseamless(?:ly)?\b", re.I)),
    ("effortlessly", re.compile(r"\beffortless(?:ly)?\b", re.I)),
    ("supercharge", re.compile(r"\bsupercharg(?:e|es|ing|ed)\b", re.I)),
    ("empower", re.compile(r"\bempower(?:s|ing|ed)?\b", re.I)),
    ("unleash", re.compile(r"\bunleash(?:es|ing|ed)?\b", re.I)),
    ("elevate your", re.compile(r"\belevat(?:e|ing) your\b", re.I)),
    ("streamline your", re.compile(r"\bstreamlin(?:e|ing) your\b", re.I)),
    ("robust and scalable", re.compile(r"\brobust and scalable\b", re.I)),
    ("comprehensive solution", re.compile(r"\bcomprehensive solution\b", re.I)),
    ("all-in-one solution", re.compile(r"\ball[- ]in[- ]one solution\b", re.I)),
    ("crafted with care", re.compile(r"\bcrafted with care\b", re.I)),
    ("next level", re.compile(r"\btake your .{1,35} to the next level\b", re.I)),
    ("blazing fast", re.compile(r"\bblazing(?:ly)? fast\b", re.I)),
    ("enterprise-grade", re.compile(r"\benterprise[- ]grade\b", re.I)),
]


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)


def extract_fenced_blocks(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Return (text_with_fenced_blocks_removed, list_of_(lang, content))."""
    blocks: list[tuple[str, str]] = []
    out_lines: list[str] = []
    lines = text.splitlines()
    in_fence = False
    fence_char = ""
    fence_len = 0
    cur_lang = ""
    cur_buf: list[str] = []

    for line in lines:
        stripped = line.lstrip()
        if not in_fence:
            m = re.match(r"^(`{3,}|~{3,})\s*([^\s`]*)", stripped)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                cur_lang = m.group(2).strip().lower()
                cur_buf = []
                continue
            out_lines.append(line)
        else:
            close_m = re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped)
            if close_m:
                blocks.append((cur_lang, "\n".join(cur_buf)))
                in_fence = False
                fence_char = ""
                fence_len = 0
                cur_lang = ""
                cur_buf = []
            else:
                cur_buf.append(line)
    if in_fence:
        blocks.append((cur_lang, "\n".join(cur_buf)))
    return "\n".join(out_lines), blocks


def build_ref_link_map(text: str) -> dict[str, str]:
    refs: dict[str, str] = {}
    for m in re.finditer(r"^\s*\[([^\]]+)\]:\s*<?([^\s>]+)>?", text, flags=re.MULTILINE):
        refs[m.group(1).strip().lower()] = m.group(2).strip()
    return refs


def clean_heading_text(raw: str) -> str:
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", raw)
    s = re.sub(r"<img\b[^>]*>", "", s, flags=re.I)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[*_`~]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_badge_image(url: str, alt: str = "", attrs: str = "") -> bool:
    u = url.strip()
    if BADGE_URL_PATTERNS.search(u):
        return True
    # Check small height badge heuristics (e.g., shields / buttons rendered at 18-32px height with badge-like alt)
    if attrs:
        hm = re.search(r'\bheight\s*=\s*["\']?(\d+)', attrs, re.I)
        if hm and int(hm.group(1)) <= 32:
            if re.search(r"(badge|shield|license|build|ci|version|release|download|discord|sponsor|donate|stars|chat|translate|matrix|store|app store|google play|f-droid)", alt + " " + u, re.I):
                return True
    return False


def extract_images_and_badges(text_no_code: str, refs: dict[str, str]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Return (non_badge_images, badges)."""
    images: list[dict[str, str]] = []
    badges: list[dict[str, str]] = []

    # 1. Inline markdown images: ![alt](url "title")
    for m in re.finditer(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+[^)]*)?\)", text_no_code):
        alt, url = m.group(1).strip(), m.group(2).strip()
        item = {"url": url, "alt": alt, "kind": "md_inline"}
        if is_badge_image(url, alt):
            badges.append(item)
        else:
            images.append(item)

    # 2. Reference markdown images: ![alt][ref] or ![alt][]
    for m in re.finditer(r"!\[([^\]]*)\]\[([^\]]*)\]", text_no_code):
        alt = m.group(1).strip()
        ref_key = (m.group(2).strip() or alt).lower()
        url = refs.get(ref_key, "")
        if not url:
            continue
        item = {"url": url, "alt": alt, "kind": "md_ref"}
        if is_badge_image(url, alt):
            badges.append(item)
        else:
            images.append(item)

    # 2b. Shorthand reference markdown images: ![ref] not followed by ( or [
    for m in re.finditer(r"(?<!\\)!\[([^\]]+)\](?![(\[])", text_no_code):
        alt = m.group(1).strip()
        url = refs.get(alt.lower(), "")
        if not url:
            continue
        item = {"url": url, "alt": alt, "kind": "md_ref_short"}
        if is_badge_image(url, alt):
            badges.append(item)
        else:
            images.append(item)

    # 3. HTML <img> tags (note: inside <picture>, only <img> is counted, not <source>, avoiding duplicates)
    for m in re.finditer(r"<img\b([^>]+)>", text_no_code, flags=re.IGNORECASE | re.DOTALL):
        attrs = m.group(1)
        src_m = re.search(r'\bsrc\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|([^\s>]+))', attrs, re.I)
        if not src_m:
            continue
        url = (src_m.group(1) or src_m.group(2) or src_m.group(3) or "").strip()
        alt_m = re.search(r'\balt\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.I)
        alt = (alt_m.group(1) or alt_m.group(2) or "").strip() if alt_m else ""
        item = {"url": url, "alt": alt, "kind": "html_img"}
        if is_badge_image(url, alt, attrs):
            badges.append(item)
        else:
            images.append(item)

    return images, badges


def count_videos(text_no_code: str) -> int:
    count = 0
    # <video> tags
    count += len(re.findall(r"<video\b", text_no_code, flags=re.IGNORECASE))

    # Bare GitHub drag-and-drop video URLs on their own line (not inside ![]() or src="...")
    # e.g. https://github.com/user-attachments/assets/<uuid>
    # or   https://github.com/<org>/<repo>/assets/<id>/<uuid>
    for line in text_no_code.splitlines():
        s = line.strip()
        if re.match(
            r"^https?://github\.com/(?:user-attachments/assets/[0-9a-f-]{16,}|[^/\s]+/[^/\s]+/assets/\d+/[0-9a-f-]{16,})/?$",
            s,
            flags=re.IGNORECASE,
        ):
            count += 1

    # Direct video file links (.mp4, .webm, .mov) not already counted inside <video>
    video_urls = set(
        re.findall(
            r"https?://[^\s)\"'>]+\.(?:mp4|webm|mov)(?:\?[^\s)\"'>]*)?",
            text_no_code,
            flags=re.IGNORECASE,
        )
    )
    # Subtract if inside <video>
    in_video_src = set(
        re.findall(
            r"<video\b[^>]*src\s*=\s*[\"']([^\"']+\.(?:mp4|webm|mov)[^\"']*)[\"']",
            text_no_code,
            flags=re.IGNORECASE,
        )
    )
    count += max(0, len(video_urls - in_video_src))

    # Embedded YouTube / Vimeo / Loom / Asciinema showcase links (deduplicated)
    embed_videos = set(
        re.findall(
            r"https?://(?:www\.)?(?:youtube\.com/watch\?v=[\w-]+|youtu\.be/[\w-]+|vimeo\.com/\d+|loom\.com/share/[\w-]+|asciinema\.org/a/[\w-]+)",
            text_no_code,
            flags=re.IGNORECASE,
        )
    )
    count += len(embed_videos)
    return count


def count_tables(text_no_code: str) -> int:
    # HTML tables
    html_tables = len(re.findall(r"<table\b", text_no_code, flags=re.IGNORECASE))

    # Markdown tables: count blocks with a separator line like |---|---| or | :-: | --- |
    lines = text_no_code.splitlines()
    md_tables = 0
    in_table = False
    sep_re = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(?:\|\s*:?-{1,}:?\s*)+\|?\s*$")
    for idx, line in enumerate(lines):
        if not in_table:
            if sep_re.match(line) and idx > 0 and "|" in lines[idx - 1]:
                md_tables += 1
                in_table = True
        else:
            if "|" not in line or not line.strip():
                in_table = False
    return html_tables + md_tables


def extract_headings(text_no_code: str) -> tuple[list[str], list[tuple[int, str]]]:
    """Return (h2_headings, all_headings_with_level)."""
    h2s: list[str] = []
    all_h: list[tuple[int, str]] = []
    lines = text_no_code.splitlines()

    for idx, line in enumerate(lines):
        # ATX heading
        m = re.match(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if m:
            lvl = len(m.group(1))
            cleaned = clean_heading_text(m.group(2))
            if cleaned:
                all_h.append((lvl, cleaned))
                if lvl == 2:
                    h2s.append(cleaned)
            continue

        # HTML heading h1-h4
        hm = re.search(r"<h([1-4])\b[^>]*>(.*?)</h\1>", line, flags=re.IGNORECASE)
        if hm:
            lvl = int(hm.group(1))
            cleaned = clean_heading_text(hm.group(2))
            if cleaned:
                all_h.append((lvl, cleaned))
                if lvl == 2:
                    h2s.append(cleaned)
            continue

        # Setext H2: non-empty line followed by --- (and preceded by blank or start, not table/hr)
        if idx > 0 and re.match(r"^\s*-{3,}\s*$", line):
            prev = lines[idx - 1].strip()
            if prev and not prev.startswith(("-", "*", ">", "|", "<", "#")) and len(prev) <= 100:
                cleaned = clean_heading_text(prev)
                if cleaned:
                    all_h.append((2, cleaned))
                    h2s.append(cleaned)

    return h2s, all_h


def analyze_readme(raw_text: str, repo_full_name: str, homepage: str) -> dict[str, Any]:
    if not raw_text:
        return {
            "readme_bytes": 0,
            "readme_lines": 0,
            "readme_words": 0,
            "hero_centered": False,
            "has_logo_or_banner": False,
            "has_dark_light_picture": False,
            "has_gh_theme_fragment": False,
            "badge_count": 0,
            "above_fold_has_visual": False,
            "above_fold_has_code": False,
            "above_fold_has_tagline": False,
            "image_count": 0,
            "gif_count": 0,
            "video_count": 0,
            "svg_count": 0,
            "mermaid_count": 0,
            "details_count": 0,
            "gh_alert_count": 0,
            "table_count": 0,
            "code_block_count": 0,
            "has_toc": False,
            "has_bilingual_links": False,
            "has_external_docs_link": False,
            "h2_headings": [],
            "has_install_section": False,
            "has_comparison_section": False,
            "has_nongoals_or_limitations": False,
            "ai_slop_hits": [],
        }

    readme_bytes = len(raw_text.encode("utf-8"))
    raw_lines = raw_text.splitlines()
    readme_lines = len(raw_lines)
    readme_words = len(re.findall(r"\S+", raw_text))

    no_comments = strip_html_comments(raw_text)
    refs = build_ref_link_map(no_comments)
    text_no_code, fenced_blocks = extract_fenced_blocks(no_comments)

    mermaid_count = sum(1 for lang, _ in fenced_blocks if lang == "mermaid")
    code_block_count = len(fenced_blocks)

    images, badges = extract_images_and_badges(text_no_code, refs)

    # Filter out pure 1x1 tracking pixels / GitHub avatar grids from visual count?
    # Keep images cleanly separated from badges; compute gif/svg on non-badge images.
    image_count = len(images)
    badge_count = len(badges)

    def url_ext(u: str) -> str:
        clean = u.split("#", 1)[0].split("?", 1)[0].lower()
        return clean

    gif_count = sum(
        1
        for img in images
        if url_ext(img["url"]).endswith(".gif") or "giphy.com" in img["url"].lower()
    )
    svg_count = sum(1 for img in images if url_ext(img["url"]).endswith(".svg"))
    video_count = count_videos(text_no_code)

    has_dark_light_picture = bool(
        re.search(r"<picture\b[^>]*>.*?prefers-color-scheme", no_comments, flags=re.IGNORECASE | re.DOTALL)
    )
    has_gh_theme_fragment = bool(
        re.search(r"#gh-(?:dark|light)-mode-only\b", no_comments, flags=re.IGNORECASE)
    )

    # Above-the-fold slice: first 45 non-empty lines (capped at ~5000 chars) of comment-stripped text
    non_empty_lines = [ln for ln in no_comments.splitlines() if ln.strip()]
    above_fold_raw = "\n".join(non_empty_lines[:45])[:5000]
    above_fold_no_code, af_blocks = extract_fenced_blocks(above_fold_raw)
    af_images, _ = extract_images_and_badges(above_fold_no_code, refs)
    af_videos = count_videos(above_fold_no_code)
    af_mermaid = sum(1 for lang, _ in af_blocks if lang == "mermaid")

    hero_centered = bool(
        re.search(r'align\s*=\s*["\']center["\']|<center\b', above_fold_raw, flags=re.IGNORECASE)
    )

    # Top 25 non-empty lines for logo/banner & tagline
    top_25_raw = "\n".join(non_empty_lines[:25])[:3000]
    top_25_no_code, _ = extract_fenced_blocks(top_25_raw)
    top_25_images, _ = extract_images_and_badges(top_25_no_code, refs)

    has_logo_or_banner = any(
        not AVATAR_OR_SPONSOR_TRACKER_PATTERNS.search(img["url"])
        and (
            LOGO_BANNER_HINT.search(img["url"] + " " + img["alt"])
            or idx == 0  # first non-badge visual inside the top 25 lines of the hero
        )
        for idx, img in enumerate(top_25_images)
    )

    non_avatar_af_images = [
        img for img in af_images if not AVATAR_OR_SPONSOR_TRACKER_PATTERNS.search(img["url"])
    ]
    above_fold_has_visual = bool(non_avatar_af_images or af_videos > 0 or af_mermaid > 0)
    above_fold_has_code = bool(
        any(lang != "mermaid" for lang, _ in af_blocks)
        or re.search(r"<pre\b", above_fold_no_code, flags=re.IGNORECASE)
    )

    # Tagline detection in top 45 non-empty lines
    above_fold_has_tagline = False
    repo_short = repo_full_name.split("/")[-1].lower()
    for ln in non_empty_lines[:45]:
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~") or s.startswith("---"):
            continue
        # Remove images, badges, HTML tags, markdown links (keeping label)
        plain = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", s)
        plain = re.sub(r"\[!\[[^\]]*\]\[[^\]]*\]\]\[[^\]]*\]", "", plain)
        plain = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", plain)
        plain = re.sub(r"!\[[^\]]*\]\[[^\]]*\]", "", plain)
        plain = re.sub(r"<img\b[^>]*>", "", plain, flags=re.I)
        plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
        plain = re.sub(r"<[^>]+>", " ", plain)
        plain = re.sub(r"^[#>\-*\s]+", "", plain)
        plain = re.sub(r"\s+", " ", plain).strip()
        # Exclude pure nav bars like "Website • Docs • Discord • Twitter"
        if plain.count("|") >= 2 or plain.count("•") >= 2 or plain.count("·") >= 2:
            continue
        if plain.lower() in (repo_short, repo_full_name.lower()):
            continue
        if re.match(r"^https?://", plain):
            continue
        words = re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", plain)
        if len(plain) >= 24 and len(words) >= 4:
            above_fold_has_tagline = True
            break

    details_count = len(re.findall(r"<details\b", text_no_code, flags=re.IGNORECASE))
    gh_alert_count = len(
        re.findall(
            r"^\s*>\s*\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]",
            text_no_code,
            flags=re.IGNORECASE | re.MULTILINE,
        )
    )
    table_count = count_tables(text_no_code)
    h2_headings, all_headings = extract_headings(text_no_code)

    # Table of Contents detection
    has_toc = bool(
        re.search(
            r"(?:^#+\s*.*(?:table of contents|contents)\b|<summary\b[^>]*>.*?(?:table of contents|contents))",
            text_no_code,
            flags=re.IGNORECASE | re.MULTILINE,
        )
    )
    if not has_toc:
        first_half = text_no_code[: max(2000, len(text_no_code) // 2)]
        anchor_links = re.findall(r"\[[^\]]+\]\(#[a-z0-9_-]+\)", first_half, flags=re.IGNORECASE)
        if len(anchor_links) >= 4:
            has_toc = True

    # Bilingual / i18n README links (require path boundaries & linked language labels)
    has_bilingual_links = bool(
        re.search(
            r"(?:readme[._-](?:zh|cn|zh[_-]cn|zh[_-]tw|ja|jp|ko|kr|es|fr|de|ru|pt|pt[_-]br|it|pl|tr|vi|ar|ua|fa|hi|en|chinese|japanese|spanish|traditional)(?:[._-]|(?=\.md))|"
            r"readme_i18n/|"
            r"/i18n/(?:zh|ja|ko|es|fr|de|ru|pt|en)/|"
            r"docs/(?:zh|zh-cn|zh-tw|ja|ko|es|fr|de|ru|pt|it|tr|ar|vi)/)",
            text_no_code,
            flags=re.IGNORECASE,
        )
    )
    if not has_bilingual_links:
        # Language switcher links only (markdown [Lang](...) or HTML <a ...>Lang</a>)
        linked_langs = re.findall(
            r"(?:\[|<a\b[^>]*>)\s*(?:\*\*|<b>)?\s*(简体中文|繁體中文|正體中文|中文|日本語|にほんご|한국어|Español|Français|Deutsch|Русский|Português|Italiano)\s*(?:\*\*|</b>)?\s*(?:\]|</a>)",
            text_no_code,
            flags=re.IGNORECASE,
        )
        if len(set(linked_langs)) >= 2:
            has_bilingual_links = True

    # External docs link
    repo_slug_re = re.escape(repo_full_name.lower())
    ext_links = re.findall(r"https?://[^\s)\"'>]+", text_no_code)
    has_external_docs_link = False
    for u in ext_links:
        ul = u.lower()
        if re.search(rf"github\.com/{repo_slug_re}(?:/(?:blob|tree|issues|pull|releases|actions))?", ul):
            if "/wiki" in ul:
                has_external_docs_link = True
                break
            continue
        if re.search(r"(?:^https?://docs\.|/docs(?:/|$)|readthedocs|gitbook|github\.io|mintlify|wiki\.|handbook|manual|documentation|\.dev(?:/|$))", ul):
            has_external_docs_link = True
            break
    if not has_external_docs_link:
        if re.search(
            r"\[[^\]]*(?:documentation|docs|user guide|manual|handbook|wiki|文档)[^\]]*\]\(https?://",
            text_no_code,
            flags=re.IGNORECASE,
        ):
            has_external_docs_link = True
    if not has_external_docs_link and homepage:
        hp_clean = homepage.strip().rstrip("/").lower()
        if hp_clean and hp_clean in text_no_code.lower() and "github.com/" not in hp_clean:
            has_external_docs_link = True

    # Semantic sections (check all headings + <summary> tags)
    summary_texts = [clean_heading_text(m.group(1)) for m in re.finditer(r"<summary\b[^>]*>(.*?)</summary>", text_no_code, flags=re.I | re.S)]
    section_labels = [h for _, h in all_headings] + summary_texts
    joined_headings = "\n".join(section_labels)

    has_install_section = bool(
        re.search(
            r"\b(?:install|installation|getting started|quick\s*start|setup|set up|"
            r"deploy|deployment|docker|download|downloads|usage|how to use|how to run|"
            r"running|build|building|compiling|flashing|flash|self[- ]host|requirements|try it)\b",
            joined_headings,
            flags=re.IGNORECASE,
        )
    )

    has_comparison_section = bool(
        re.search(
            r"\b(?:comparison|compare|alternatives?|vs\.?|versus|why\s+\w+|why use|"
            r"benchmarks?|differences|feature matrix|compared to|similar projects)\b",
            joined_headings,
            flags=re.IGNORECASE,
        )
    )
    if not has_comparison_section:
        # Also check inline bold/table comparison headers like "Comparison with ..."
        has_comparison_section = bool(
            re.search(
                r"(?:\*\*|\|)\s*(?:comparison with|compared to|vs\.?\s+[A-Z]|why choose|alternatives)\b",
                text_no_code,
                flags=re.IGNORECASE,
            )
        )

    has_nongoals_or_limitations = bool(
        re.search(
            r"\b(?:non[- ]goals?|limitations?|caveats?|known issues?|what .{1,25} is not|"
            r"not supported|trade[- ]?offs?|disclaimer|out of scope|anti[- ]features?|"
            r"security warning|experimental|breaking changes)\b",
            joined_headings,
            flags=re.IGNORECASE,
        )
    )
    if not has_nongoals_or_limitations:
        has_nongoals_or_limitations = bool(
            re.search(
                r"(?:>\s*\[!(?:WARNING|CAUTION)\].*?(?:experimental|beta|alpha|limitation|production|breaking|caveat|not ready|not supported)|"
                r"\b(?:non[- ]goals?|known limitations?|what it is not|caveats?)\s*:|"
                r"\b(?:no plans to|out of scope|not for production|use with caution|are not supported|is not supported)\b)",
                text_no_code,
                flags=re.IGNORECASE,
            )
        )

    # AI slop / marketing fluff scan on prose (remove URLs and code)
    prose_only = re.sub(r"https?://\S+", " ", text_no_code)
    prose_only = re.sub(r"`[^`]+`", " ", prose_only)
    ai_slop_hits = sorted(
        label for label, pat in AI_SLOP_PHRASES if pat.search(prose_only)
    )

    return {
        "readme_bytes": readme_bytes,
        "readme_lines": readme_lines,
        "readme_words": readme_words,
        "hero_centered": hero_centered,
        "has_logo_or_banner": has_logo_or_banner,
        "has_dark_light_picture": has_dark_light_picture,
        "has_gh_theme_fragment": has_gh_theme_fragment,
        "badge_count": badge_count,
        "above_fold_has_visual": above_fold_has_visual,
        "above_fold_has_code": above_fold_has_code,
        "above_fold_has_tagline": above_fold_has_tagline,
        "image_count": image_count,
        "gif_count": gif_count,
        "video_count": video_count,
        "svg_count": svg_count,
        "mermaid_count": mermaid_count,
        "details_count": details_count,
        "gh_alert_count": gh_alert_count,
        "table_count": table_count,
        "code_block_count": code_block_count,
        "has_toc": has_toc,
        "has_bilingual_links": has_bilingual_links,
        "has_external_docs_link": has_external_docs_link,
        "h2_headings": h2_headings,
        "has_install_section": has_install_section,
        "has_comparison_section": has_comparison_section,
        "has_nongoals_or_limitations": has_nongoals_or_limitations,
        "ai_slop_hits": ai_slop_hits,
    }


def sanitize_contrast_text(text: str, full_name: str) -> str:
    if not text:
        return ""
    owner, name = full_name.split("/", 1)
    out = re.sub(r"https?://\S+", "<redacted-url>", text)
    for tok in (full_name, owner, name):
        if len(tok) >= 3:
            out = re.sub(re.escape(tok), "<project>", out, flags=re.IGNORECASE)
    return out


# ---------------------------------------------------------------------------
# Fetch one repo + README
# ---------------------------------------------------------------------------


def fetch_repo_record(
    repo_full: str,
    category: str,
    token: str,
    anon_label: str | None = None,
    save_readme: bool = True,
    cache_dir: Path | None = None,
) -> dict[str, Any] | None:
    meta, status, _ = gh_get_json(f"https://api.github.com/repos/{repo_full}", token)
    if not meta or status != 200:
        print(f"  [SKIP] {anon_label or repo_full} ({category}): HTTP {status}", file=sys.stderr)
        return None

    actual_full = meta.get("full_name") or repo_full
    readme_meta, r_status, _ = gh_get_json(f"https://api.github.com/repos/{actual_full}/readme", token)

    readme_filename: str | None = None
    readme_text = ""
    if readme_meta and r_status == 200:
        readme_filename = readme_meta.get("name")
        enc = readme_meta.get("encoding")
        content_b64 = readme_meta.get("content") or ""
        if enc == "base64" and content_b64:
            try:
                readme_text = base64.b64decode(content_b64).decode("utf-8", errors="replace")
            except Exception:
                readme_text = ""

    description_raw = meta.get("description") or ""
    homepage_raw = meta.get("homepage") or ""
    topics_raw = meta.get("topics") or []
    license_obj = meta.get("license") or {}
    license_spdx = license_obj.get("spdx_id") if isinstance(license_obj, dict) else None
    if license_spdx == "NOASSERTION":
        license_spdx = license_obj.get("name") or "NOASSERTION"

    metrics = analyze_readme(readme_text, actual_full, homepage_raw)

    # Save raw README to optional cache dir if explicitly requested
    target_cache_dir = cache_dir if cache_dir is not None else SCRATCH_README_DIR
    if save_readme and readme_text and target_cache_dir is not None:
        target_cache_dir.mkdir(parents=True, exist_ok=True)
        safe_id = (anon_label or actual_full).replace("/", "__")
        cat_dir = target_cache_dir / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        (cat_dir / f"{safe_id}.md").write_text(readme_text, encoding="utf-8")

    # Apply strict anonymization for contrast-low before returning record
    if anon_label:
        # Strictly redact identifying metadata so no small developer can be reverse-searched
        clean_topics = [f"redacted-topic-{i + 1}" for i in range(len(topics_raw))]
        record_repo = anon_label
        record_desc = "[anonymized]" if description_raw.strip() else ""
        record_homepage = "[anonymized-url]" if homepage_raw.strip() else ""
        generic_h2_re = re.compile(
            r"^(?:about|overview|features?|highlights?|screenshots?|demo|preview|install(?:ation)?|"
            r"quick\s*start|getting\s*started|setup|usage|requirements?|prerequisites?|"
            r"configuration|architecture|tech\s*stack|documentation|docs|api|cli|commands?|"
            r"controls?|roadmap|status|known\s*issues?|limitations?|disclaimer|troubleshooting|"
            r"faq|contributing|development|building|testing|security|license|credits?|"
            r"acknowledgements?|table\s*of\s*contents|contents|references?|changelog|support|"
            r"project\s*structure|repository\s*(?:structure|layout)|benchmarks?|comparison|why)$",
            re.IGNORECASE,
        )
        record_h2s = []
        for h in metrics["h2_headings"]:
            h_clean = re.sub(r"^[^\w]+", "", h).strip()
            if generic_h2_re.match(h_clean):
                record_h2s.append(h_clean)
            else:
                record_h2s.append("[project-specific]")
    else:
        clean_topics = list(topics_raw)
        record_repo = actual_full
        record_desc = description_raw
        record_homepage = homepage_raw
        record_h2s = metrics["h2_headings"]

    return {
        "repo": record_repo,
        "category": category,
        "stars": int(meta.get("stargazers_count") or 0),
        "forks": int(meta.get("forks_count") or 0),
        "created_at": meta.get("created_at") or "",
        "pushed_at": meta.get("pushed_at") or "",
        "language": meta.get("language"),
        "description": record_desc,
        "description_len": len(description_raw),
        "topics": clean_topics,
        "topics_count": len(topics_raw),
        "homepage": record_homepage,
        "has_pages": bool(meta.get("has_pages")),
        "license": license_spdx,
        "readme_filename": readme_filename,
        "readme_bytes": metrics["readme_bytes"],
        "readme_lines": metrics["readme_lines"],
        "readme_words": metrics["readme_words"],
        "hero_centered": metrics["hero_centered"],
        "has_logo_or_banner": metrics["has_logo_or_banner"],
        "has_dark_light_picture": metrics["has_dark_light_picture"],
        "has_gh_theme_fragment": metrics["has_gh_theme_fragment"],
        "badge_count": metrics["badge_count"],
        "above_fold_has_visual": metrics["above_fold_has_visual"],
        "above_fold_has_code": metrics["above_fold_has_code"],
        "above_fold_has_tagline": metrics["above_fold_has_tagline"],
        "image_count": metrics["image_count"],
        "gif_count": metrics["gif_count"],
        "video_count": metrics["video_count"],
        "svg_count": metrics["svg_count"],
        "mermaid_count": metrics["mermaid_count"],
        "details_count": metrics["details_count"],
        "gh_alert_count": metrics["gh_alert_count"],
        "table_count": metrics["table_count"],
        "code_block_count": metrics["code_block_count"],
        "has_toc": metrics["has_toc"],
        "has_bilingual_links": metrics["has_bilingual_links"],
        "has_external_docs_link": metrics["has_external_docs_link"],
        "h2_headings": record_h2s,
        "has_install_section": metrics["has_install_section"],
        "has_comparison_section": metrics["has_comparison_section"],
        "has_nongoals_or_limitations": metrics["has_nongoals_or_limitations"],
        "ai_slop_hits": metrics["ai_slop_hits"],
    }


# ---------------------------------------------------------------------------
# Contrast-low discovery via GitHub Search API
# ---------------------------------------------------------------------------

EXCLUDE_CONTRAST_NAME = re.compile(
    r"(?:awesome|dotfiles|config|leetcode|homework|assignment|course|tutorial|"
    r"notes|blog|portfolio|resume|cv|mirror|backup|test|sandbox|demo-only|"
    r"template|starter-kit|boilerplate|practice|playground|study|exercise)",
    re.IGNORECASE,
)


def discover_contrast_repos(token: str, target_count: int = CONTRAST_TARGET_COUNT) -> list[str]:
    server_date = get_github_server_date(token)
    cutoff_date = (server_date - dt.timedelta(days=120)).isoformat()
    # Query across 4 language strata so the contrast group reflects real software across domains
    strata = [
        f"stars:6..38 size:>300 fork:false archived:false language:TypeScript pushed:>{cutoff_date}",
        f"stars:6..38 size:>300 fork:false archived:false language:Python pushed:>{cutoff_date}",
        f"stars:6..38 size:>300 fork:false archived:false language:Rust pushed:>{cutoff_date}",
        f"stars:6..38 size:>300 fork:false archived:false language:C++ pushed:>{cutoff_date}",
        f"stars:6..38 size:>300 fork:false archived:false language:Go pushed:>{cutoff_date}",
    ]
    per_stratum = 4
    selected: list[str] = []
    seen_owners: set[str] = set()

    for q in strata:
        if len(selected) >= target_count + 4:
            break
        encoded = urllib.parse.urlencode({"q": q, "sort": "updated", "order": "desc", "per_page": "30"})
        data, status, _ = gh_get_json(f"https://api.github.com/search/repositories?{encoded}", token)
        if not data or status != 200:
            print(f"  [WARN] Search query failed (HTTP {status}): {q}", file=sys.stderr)
            continue
        picked_here = 0
        for item in data.get("items") or []:
            if picked_here >= per_stratum:
                break
            full_name = item.get("full_name") or ""
            owner = (item.get("owner") or {}).get("login", "").lower()
            name = item.get("name") or ""
            desc = item.get("description") or ""
            stars = int(item.get("stargazers_count") or 0)
            size_kb = int(item.get("size") or 0)
            if not full_name or owner in seen_owners:
                continue
            if item.get("fork") or item.get("archived") or item.get("is_template") or item.get("disabled"):
                continue
            if not (5 <= stars <= 40) or size_kb < 250:
                continue
            if EXCLUDE_CONTRAST_NAME.search(name) or EXCLUDE_CONTRAST_NAME.search(desc):
                continue
            selected.append(full_name)
            seen_owners.add(owner)
            picked_here += 1
        time.sleep(0.4)

    return selected[: target_count + 2]


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------


def fetch_group(
    repos: list[str],
    backups: list[str],
    category: str,
    target_min: int,
    token: str,
    cache_dir: Path | None = None,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen_actual: set[str] = set()

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        fut_map = {ex.submit(fetch_repo_record, r, category, token, None, True, cache_dir): r for r in repos}
        for fut in concurrent.futures.as_completed(fut_map):
            rec = fut.result()
            if rec and rec["repo"].lower() not in seen_actual:
                seen_actual.add(rec["repo"].lower())
                results.append(rec)

    if len(results) < target_min and backups:
        for b in backups:
            if len(results) >= target_min:
                break
            rec = fetch_repo_record(b, category, token, None, True, cache_dir)
            if rec and rec["repo"].lower() not in seen_actual:
                seen_actual.add(rec["repo"].lower())
                results.append(rec)

    # Sort deterministically by stars descending
    results.sort(key=lambda x: (-x["stars"], x["repo"].lower()))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Mine group2 app/plugin/hardware/contrast-low repos.")
    parser.add_argument(
        "--out",
        default=str(OUTPUT_JSON),
        help="Output JSON path",
    )
    parser.add_argument(
        "--cache-dir",
        default="",
        help="Optional directory to cache raw README markdown files for qualitative inspection",
    )
    args = parser.parse_args()

    out_path = Path(args.out)
    cache_dir = Path(args.cache_dir) if args.cache_dir else None

    print("Authenticating via `gh auth token` (in memory only)...")
    token = get_gh_token()

    print("Fetching Group 2a: app...")
    app_recs = fetch_group(APP_REPOS, APP_BACKUPS, "app", target_min=20, token=token, cache_dir=cache_dir)
    print(f"  app collected: {len(app_recs)}")

    print("Fetching Group 2b: plugin...")
    plugin_recs = fetch_group(PLUGIN_REPOS, PLUGIN_BACKUPS, "plugin", target_min=18, token=token, cache_dir=cache_dir)
    print(f"  plugin collected: {len(plugin_recs)}")

    print("Fetching Group 2c: hardware...")
    hw_recs = fetch_group(HARDWARE_REPOS, HARDWARE_BACKUPS, "hardware", target_min=10, token=token, cache_dir=cache_dir)
    print(f"  hardware collected: {len(hw_recs)}")

    print("Discovering & fetching Group 2d: contrast-low (strictly anonymized)...")
    contrast_candidates = discover_contrast_repos(token, target_count=CONTRAST_TARGET_COUNT)
    contrast_recs: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = []
        for idx, repo_name in enumerate(contrast_candidates, start=1):
            anon_id = f"contrast/sample-{idx:02d}"
            futs.append(ex.submit(fetch_repo_record, repo_name, "contrast-low", token, anon_id, True, cache_dir))
        for fut in concurrent.futures.as_completed(futs):
            rec = fut.result()
            if rec:
                contrast_recs.append(rec)

    # Keep first CONTRAST_TARGET_COUNT valid entries and re-number cleanly 01..N
    contrast_recs.sort(key=lambda x: x["repo"])
    contrast_recs = contrast_recs[:CONTRAST_TARGET_COUNT]
    for idx, rec in enumerate(contrast_recs, start=1):
        rec["repo"] = f"contrast/sample-{idx:02d}"
    print(f"  contrast-low collected: {len(contrast_recs)}")

    all_records = app_recs + plugin_recs + hw_recs + contrast_recs
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(all_records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"\nWrote {len(all_records)} records to {out_path}")
    for cat in ("app", "plugin", "hardware", "contrast-low"):
        cnt = sum(1 for r in all_records if r["category"] == cat)
        print(f"  - {cat}: {cnt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
