#!/usr/bin/env python3
"""
Empirically mine and analyze ~75 breakout open-source GitHub repositories
across 3 archetypes: cli, library, ai-agent.

Uses authenticated GitHub API via `gh auth token` (kept strictly in memory;
never printed or persisted).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

# Target repositories with optional rename/move aliases
TARGETS: dict[str, list[list[str]]] = {
    "cli": [
        ["jesseduffield/lazygit"],
        ["sharkdp/bat"],
        ["junegunn/fzf"],
        ["atuinsh/atuin"],
        ["charmbracelet/glow"],
        ["charmbracelet/gum"],
        ["astral-sh/uv"],
        ["BurntSushi/ripgrep"],
        ["ajeetdsouza/zoxide"],
        ["sxyazi/yazi"],
        ["Wilfred/difftastic"],
        ["aristocratos/btop"],
        ["eza-community/eza"],
        ["casey/just"],
        ["starship/starship"],
        ["chmln/sd"],
        ["bootandy/dust"],
        ["dalance/procs"],
        ["zellij-org/zellij"],
        ["extrawurst/gitui"],
        ["Canop/broot"],
        ["yt-dlp/yt-dlp"],
        ["httpie/cli"],
        ["sharkdp/fd"],
        ["sharkdp/hyperfine"],
    ],
    "library": [
        ["pydantic/pydantic"],
        ["fastapi/fastapi"],
        ["Textualize/rich"],
        ["Textualize/textual"],
        ["colinhacks/zod"],
        ["honojs/hono"],
        ["trpc/trpc"],
        ["drizzle-team/drizzle-orm"],
        ["lucide-icons/lucide"],
        ["shadcn-ui/ui"],
        ["pmndrs/zustand"],
        ["TanStack/query"],
        ["astral-sh/ruff"],
        ["encode/httpx"],
        ["fastapi/typer", "tiangolo/typer"],
        ["pola-rs/polars"],
        ["duckdb/duckdb"],
        ["oven-sh/bun"],
        ["vitest-dev/vitest"],
        ["biomejs/biome"],
        ["evanw/esbuild"],
        ["immerjs/immer"],
        ["ai/nanostores"],
        ["unjs/nitro", "nitrojs/nitro"],
        ["Effect-TS/effect"],
    ],
    "ai-agent": [
        ["browser-use/browser-use"],
        ["modelcontextprotocol/servers"],
        ["Aider-AI/aider", "paul-gauthier/aider"],
        ["All-Hands-AI/OpenHands", "OpenHands/OpenHands"],
        ["cline/cline"],
        ["anomalyco/opencode", "sst/opencode", "opencode-ai/opencode"],
        ["run-llama/llama_index"],
        ["crewAIInc/crewAI"],
        ["anthropics/claude-code"],
        ["anthropics/skills"],
        ["vercel-labs/agent-skills"],
        ["langgenius/dify"],
        ["lobehub/lobe-chat"],
        ["open-webui/open-webui"],
        ["ollama/ollama"],
        ["ggml-org/llama.cpp", "ggerganov/llama.cpp"],
        ["vllm-project/vllm"],
        ["BerriAI/litellm"],
        ["pydantic/pydantic-ai"],
        ["openai/codex"],
        ["continuedev/continue"],
        ["block/goose"],
        ["ComposioHQ/composio"],
        ["langchain-ai/langgraph"],
        ["firecrawl/firecrawl", "mendableai/firecrawl"],
    ],
}

BACKUPS: dict[str, list[str]] = {
    "cli": ["dandavison/delta", "cli/cli", "nushell/nushell", "jqlang/jq"],
    "library": ["tokio-rs/tokio", "serde-rs/serde", "vitejs/vite", "axios/axios"],
    "ai-agent": [
        "langchain-ai/langchain",
        "microsoft/autogen",
        "agno-agi/agno",
        "mastra-ai/mastra",
    ],
}

BADGE_PATTERNS = [
    r"img\.shields\.io",
    r"(?:^|//|\.)shields\.io/",
    r"badgen\.net",
    r"badge\.fury\.io",
    r"codecov\.io",
    r"coveralls\.io",
    r"travis-ci\.(?:org|com)",
    r"circleci\.com/.*\.svg",
    r"ci\.appveyor\.com/api/projects/status",
    r"dev\.azure\.com/.*/_apis/build/status",
    r"github\.com/[^/\s]+/[^/\s]+/(?:actions/)?workflows/[^/\s]+/badge\.svg",
    r"pepy\.tech/badge",
    r"repology\.org/badge",
    r"deps\.rs/.*status\.svg",
    r"docs\.rs/.*badge\.svg",
    r"melpa\.org/.*badge\.svg",
    r"bestpractices\.(?:coreinfrastructure\.org|dev)/projects/\d+/badge",
    r"goreportcard\.com/badge",
    r"pkg\.go\.dev/badge",
    r"opencollective\.com/[^/\s]+(?:/tiers)?/badge",
    r"trendshift\.io/api/badge",
    r"api\.producthunt\.com/widgets/embed-image",
    r"vercel\.com/button",
    r"railway\.app/button",
    r"deploy\.workers\.cloudflare\.com/button",
    r"herokucdn\.com/deploy/button",
    r"discord(?:app)?\.com/api/guilds/\d+/widget\.png",
    r"dcbadge\.(?:limes\.pink|vercel\.app)",
    r"badges\.gitter\.im",
    r"komarev\.com/ghpvc",
    r"hits\.seeyoufarm\.com",
    r"deepwiki\.com/badge",
    r"socket\.dev/api/badge",
    r"snyk\.io/test/github/.*/badge",
    r"sonarcloud\.io/api/project_badges",
    r"codacy\.com/project/badge",
    r"codeclimate\.com/.*badges/",
    r"api\.securityscorecards\.dev",
    r"badge\.mcpx\.dev",
    r"glama\.ai/mcp/servers/.*/badge",
    r"smithery\.ai/badge",
    r"cursor\.com/deeplink/mcp-install",
    r"badges\.aleen42\.com",
    r"img\.buymeacoffee\.com/button-api",
    r"ko-fi\.com/img/githubbutton",
    r"cdn\.buymeacoffee\.com/buttons/",
    r"github\.com/[^/\s]+/[^/\s]+/actions/workflows/.+\.ya?ml/badge\.svg",
    r"(?:/|[-_])badge(?:\.svg|\.png)(?:\?|$)",
    r"/badges/[^/\s]+\.(?:svg|png)(?:\?|$)",
    r"actions-badge\.atrox\.dev",
    r"deno\.land/badge",
    r"jsr\.io/badges/",
    r"bundlephobia\.com/api/size",
    r"packagephobia\.com/badge",
    r"npmcharts\.com",
    r"app\.fossa\.com/api/projects/.*badge",
    r"ossf\.github\.io",
    r"gitpod\.io/button/",
    r"colab\.research\.google\.com/assets/colab-badge\.svg",
    r"huggingface\.co/datasets/huggingface/badges",
]
BADGE_RE = re.compile("|".join(BADGE_PATTERNS), re.IGNORECASE)

AI_SLOP_PHRASES = [
    "blazingly fast",
    "blazing fast",
    "seamless",
    "seamlessly",
    "unleash",
    "game-changer",
    "game changer",
    "game-changing",
    "harness the power",
    "one-stop",
    "supercharge",
    "dive in",
    "dive into",
    "comprehensive solution",
    "revolutionize",
    "revolutionary",
    "cutting-edge",
    "elevate",
    "empower",
    "effortless",
    "effortlessly",
    "next-generation",
    "next-gen",
    "unlock the power",
    "unlock the full potential",
    "streamline",
    "delve",
]
AI_SLOP_PATTERNS = [
    (phrase, re.compile(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", re.IGNORECASE))
    for phrase in AI_SLOP_PHRASES
]

BILINGUAL_URL_RE = re.compile(
    r"(?:readme[._-](?:zh|cn|ja|jp|ko|kr|es|fr|de|ru|pt|it|tr|vi|tw|hans|hant|en)|"
    r"/(?:i18n|translations|locales)/(?:zh|ja|ko|es|fr|de|ru|pt)|"
    r"docs/(?:zh|cn|ja|ko|es|fr|de|ru|pt)[\-/_.])",
    re.IGNORECASE,
)
BILINGUAL_TEXT_RE = re.compile(
    r"(?:中文|简体中文|繁體中文|日本語|한국어|Español|Français|Deutsch|Русский|Português|Italiano|Türkçe|Tiếng Việt|العربية)",
)

INSTALL_HEADING_RE = re.compile(
    r"\b(?:install(?:ation|ing)?|getting\s+started|quick\s*start|setup|set\s+up|"
    r"download(?:s|ing)?|building|build\s+from\s+source|how\s+to\s+use|"
    r"deployment|deploy|try\s+it|run\s+locally|prerequisites)\b",
    re.IGNORECASE,
)

COMPARISON_HEADING_RE = re.compile(
    r"\b(?:comparison|compare|comparing|alternatives?|versus|vs\.?|benchmarks?|"
    r"performance|similar\s+(?:projects|tools)|feature\s+(?:matrix|comparison)|"
    r"why\s+\w+|how\s+(?:does\s+it|it)\s+compare|differences?)\b",
    re.IGNORECASE,
)

NONGOALS_RE = re.compile(
    r"\b(?:non[- ]?goals?|anti[- ]?goals?|limitations?|caveats?|known\s+issues?|"
    r"what\s+it(?:'s|\s+is)\s+not|what\s+this\s+is\s+not|when\s+not\s+to\s+use|"
    r"trade[- ]?offs?|out\s+of\s+scope|not\s+intended\s+for|disclaimer)\b",
    re.IGNORECASE,
)

GH_ALERT_RE = re.compile(
    r"^\s*>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$",
    re.IGNORECASE,
)

BARE_GH_VIDEO_RE = re.compile(
    r"^\s*<?(?:https?://github\.com/user-attachments/assets/[0-9a-fA-F-]+/?|"
    r"https?://github\.com/[^/\s]+/[^/\s]+/assets/\d+/[0-9a-fA-F-]+/?|"
    r"https?://\S+\.(?:mp4|mov|webm)(?:\?\S*)?)>?\s*$",
    re.IGNORECASE,
)

VIDEO_EXT_RE = re.compile(r"\.(?:mp4|mov|webm)(?:[?#\"'\)\s]|$)", re.IGNORECASE)
GIF_EXT_RE = re.compile(r"\.gif(?:[?#\"'\)\s]|$)", re.IGNORECASE)
SVG_EXT_RE = re.compile(r"\.svg(?:[?#\"'\)\s]|$)", re.IGNORECASE)


def get_gh_token() -> str:
    """Retrieve GitHub token strictly in memory via gh CLI."""
    try:
        token = subprocess.check_output(
            ["gh", "auth", "token"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if not token:
            raise RuntimeError("Empty token from `gh auth token`")
        return token
    except Exception as exc:
        raise RuntimeError(f"Failed to get gh auth token: {exc}") from exc


def api_get_json(url: str, token: str, retries: int = 2) -> tuple[int, dict[str, Any] | None]:
    """Perform authenticated GitHub API GET returning (status, json_body)."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "repo-craft-research-miner/1.0",
    }
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return resp.status, json.loads(body)
        except urllib.error.HTTPError as err:
            status = err.code
            if status in (403, 429, 500, 502, 503) and attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            return status, None
        except Exception:
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
                continue
            return 0, None
    return 0, None


def strip_html_comments_preserve_lines(text: str) -> str:
    """Replace HTML comments with equivalent newlines to preserve line numbers."""
    def _repl(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    return re.sub(r"<!--.*?-->", _repl, text, flags=re.DOTALL)


def split_code_mask(lines: list[str]) -> tuple[list[bool], int, int]:
    """
    Identify which lines are inside fenced code blocks.
    Returns (in_code_per_line, code_block_count, mermaid_count).
    """
    in_code: list[bool] = []
    fence_char = ""
    fence_len = 0
    code_blocks = 0
    mermaid_blocks = 0

    for line in lines:
        stripped = line.lstrip()
        if not fence_char:
            m = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
            if m:
                marker = m.group(1)
                info = m.group(2).strip()
                # Backtick info string cannot contain backticks
                if marker[0] == "`" and "`" in info:
                    in_code.append(False)
                    continue
                fence_char = marker[0]
                fence_len = len(marker)
                code_blocks += 1
                lang = info.split()[0].lower() if info else ""
                if lang == "mermaid":
                    mermaid_blocks += 1
                in_code.append(True)
            else:
                in_code.append(False)
        else:
            in_code.append(True)
            m_close = re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped)
            if m_close:
                fence_char = ""
                fence_len = 0

    return in_code, code_blocks, mermaid_blocks


def parse_ref_definitions(lines: list[str], in_code: list[bool]) -> dict[str, str]:
    """Collect markdown reference link definitions [label]: url."""
    refs: dict[str, str] = {}
    ref_re = re.compile(r"^\s*\[([^\]]+)\]:\s*<?([^\s>]+)>?")
    for line, inside in zip(lines, in_code):
        if inside:
            continue
        m = ref_re.match(line)
        if m:
            refs[m.group(1).strip().lower()] = m.group(2).strip()
    return refs


def is_badge_image(url: str, alt: str = "") -> bool:
    """Return True if an image URL/alt represents a status/shield/action badge."""
    if not url:
        return False
    if BADGE_RE.search(url):
        return True
    # Check common badge alt patterns when URL is short/external badge service
    lower_url = url.lower()
    if "badge" in lower_url and not any(k in lower_url for k in ("logo", "banner", "screenshot", "demo", "hero")):
        return True
    if alt and re.search(r"\b(?:build status|ci status|coverage|license|npm version|pypi version|crates\.io|downloads)\b", alt, re.IGNORECASE):
        if lower_url.endswith(".svg") or "badge" in lower_url or "status" in lower_url:
            return True
    return False


def clean_heading_text(raw: str) -> str:
    """Strip HTML tags, markdown image syntax, link targets, and edge formatting."""
    s = raw.strip()
    # Remove trailing ATX hashes
    s = re.sub(r"\s+#+\s*$", "", s)
    # Remove markdown images ![alt](url)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    # Unwrap markdown links [text](url) -> text
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    # Unwrap reference links [text][ref] -> text
    s = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", s)
    # Remove HTML tags
    s = re.sub(r"<[^>]+>", "", s)
    # Remove backticks / bold / italic markers
    s = s.replace("`", "").replace("**", "").replace("__", "")
    # Collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_spacer_image(url: str) -> bool:
    """Return True for transparent layout spacer pixels like spacer.gif."""
    return bool(re.search(r"(?:spacergif\.org|/spacer\.gif|/blank\.gif|/pixel\.gif)", url, re.IGNORECASE))


def extract_media_on_line(
    line: str,
    refs: dict[str, str],
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], bool]:
    """
    Extract (badges, non_badge_images, has_inline_svg) from a single non-code line.
    Each item is (url, alt).
    """
    badges: list[tuple[str, str]] = []
    images: list[tuple[str, str]] = []
    has_inline_svg = bool(re.search(r"<svg\b", line, re.IGNORECASE))

    # 1. Markdown inline images: ![alt](url "title")
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+[^)]*)?\)", line):
        alt, url = m.group(1), m.group(2).strip("<>")
        if is_spacer_image(url):
            continue
        if is_badge_image(url, alt):
            badges.append((url, alt))
        else:
            images.append((url, alt))

    # 2. Markdown reference images: ![alt][ref] or ![alt][]
    for m in re.finditer(r"!\[([^\]]*)\]\[([^\]]*)\]", line):
        alt = m.group(1)
        ref_key = (m.group(2) or alt).strip().lower()
        url = refs.get(ref_key, "")
        if url and not is_spacer_image(url):
            if is_badge_image(url, alt):
                badges.append((url, alt))
            else:
                images.append((url, alt))

    # 2b. Markdown shortcut reference images: ![ref] (not followed by ( or [)
    for m in re.finditer(r"!\[([^\]]+)\](?![(\[])", line):
        alt = m.group(1)
        url = refs.get(alt.strip().lower(), "")
        if url and not is_spacer_image(url):
            if is_badge_image(url, alt):
                badges.append((url, alt))
            else:
                images.append((url, alt))

    # 3. HTML <img ... src="...">
    for m in re.finditer(r"<img\b([^>]*)>", line, re.IGNORECASE):
        attrs = m.group(1)
        src_m = re.search(r'\bsrc\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|([^\s>]+))', attrs, re.IGNORECASE)
        if not src_m:
            continue
        url = src_m.group(1) or src_m.group(2) or src_m.group(3) or ""
        if is_spacer_image(url):
            continue
        alt_m = re.search(r'\balt\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.IGNORECASE)
        alt = (alt_m.group(1) or alt_m.group(2)) if alt_m else ""
        if is_badge_image(url, alt):
            badges.append((url, alt))
        else:
            images.append((url, alt))

    return badges, images, has_inline_svg


def analyze_readme(
    readme_text: str,
    repo_full_name: str,
    homepage: str,
) -> dict[str, Any]:
    """Compute structural, visual, and content metrics on a README."""
    raw_lines = readme_text.splitlines()
    readme_bytes = len(readme_text.encode("utf-8"))
    readme_lines = len(raw_lines)
    readme_words = len(readme_text.split())

    cleaned_text = strip_html_comments_preserve_lines(readme_text)
    lines = cleaned_text.splitlines()
    in_code, code_block_count, mermaid_count = split_code_mask(lines)
    refs = parse_ref_definitions(lines, in_code)

    # First 35 / 45 lines slices
    first35_lines = lines[:35]
    first35_text = "\n".join(first35_lines)
    hero_centered = bool(
        re.search(
            r'align\s*=\s*["\']?center["\']?|<center\b|text-align\s*:\s*center',
            first35_text,
            re.IGNORECASE,
        )
    )

    has_dark_light_picture = bool(re.search(r"prefers-color-scheme", cleaned_text, re.IGNORECASE))
    has_gh_theme_fragment = bool(
        re.search(r"#gh-(?:dark|light)-mode-only", cleaned_text, re.IGNORECASE)
    )

    # Scan full document line by line (outside code blocks)
    badge_count = 0
    image_count = 0
    gif_count = 0
    svg_count = 0
    video_count = 0
    has_logo_or_banner = False
    above_fold_has_visual = False
    above_fold_has_code = any(in_code[:45])

    details_count = 0
    gh_alert_count = 0
    md_table_count = 0
    html_table_count = 0

    h2_headings: list[str] = []
    all_headings: list[str] = []

    non_code_lines_for_prose: list[str] = []
    seen_video_urls: set[str] = set()

    # Handle multi-line HTML <img ...> tags by joining tags that span lines
    # First check multiline <img and <h2 in non-code text
    non_code_text_lines = [line if not inside else "" for line, inside in zip(lines, in_code)]
    non_code_text = "\n".join(non_code_text_lines)

    # Normalize multi-line HTML <img ...> tags onto their opening line for accurate line indexing
    # while keeping total line count identical
    def _collapse_multiline_tag(tag_name: str, text_in: str) -> str:
        pat = re.compile(rf"<{tag_name}\b[^>]*>", re.IGNORECASE | re.DOTALL)

        def _repl(m: re.Match[str]) -> str:
            seg = m.group(0)
            nl = seg.count("\n")
            if nl == 0:
                return seg
            collapsed = re.sub(r"\s*\n\s*", " ", seg)
            return collapsed + ("\n" * nl)

        return pat.sub(_repl, text_in)

    norm_non_code_text = _collapse_multiline_tag("img", non_code_text)
    norm_non_code_text = _collapse_multiline_tag("video", norm_non_code_text)
    norm_non_code_text = _collapse_multiline_tag("h2", norm_non_code_text)
    norm_lines = norm_non_code_text.splitlines()
    # Pad if trailing newline affected splitlines length
    while len(norm_lines) < len(lines):
        norm_lines.append("")

    # Table detection state
    in_md_table = False
    table_sep_re = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")

    # Anchor links in first 120 lines for TOC heuristic
    early_internal_anchors = 0
    has_toc = False

    for idx, line in enumerate(norm_lines):
        if in_code[idx]:
            in_md_table = False
            continue

        non_code_lines_for_prose.append(line)

        # Media extraction
        badges, images, has_inline_svg = extract_media_on_line(line, refs)
        badge_count += len(badges)
        image_count += len(images)

        line_has_video = False
        # Explicit <video> tags
        v_tags = re.findall(r"<video\b[^>]*>", line, re.IGNORECASE)
        if v_tags:
            video_count += len(v_tags)
            line_has_video = True
            for vm in re.finditer(r'\bsrc\s*=\s*["\']([^"\']+)["\']', line, re.IGNORECASE):
                seen_video_urls.add(vm.group(1))
        # Bare GitHub asset/video links
        if BARE_GH_VIDEO_RE.match(line):
            url_bare = line.strip()
            if url_bare not in seen_video_urls:
                seen_video_urls.add(url_bare)
                video_count += 1
                line_has_video = True
        else:
            # Explicit .mp4/.mov/.webm URLs in links or <source> not already counted in <video>
            if not v_tags and "<source" not in line.lower():
                for vm in re.finditer(r"https?://[^\s)\"'>]+\.(?:mp4|mov|webm)(?:\?[^\s)\"'>]*)?", line, re.IGNORECASE):
                    u = vm.group(0)
                    if u not in seen_video_urls:
                        seen_video_urls.add(u)
                        video_count += 1
                        line_has_video = True

        for img_url, _alt in images:
            if GIF_EXT_RE.search(img_url):
                gif_count += 1
            if SVG_EXT_RE.search(img_url):
                svg_count += 1
        if has_inline_svg:
            svg_count += 1

        if idx < 35 and (images or has_inline_svg):
            has_logo_or_banner = True
        if idx < 45 and (images or has_inline_svg or line_has_video):
            above_fold_has_visual = True

        # <details> & HTML tables & GH alerts
        details_count += len(re.findall(r"<details\b", line, re.IGNORECASE))
        html_table_count += len(re.findall(r"<table\b", line, re.IGNORECASE))
        if GH_ALERT_RE.match(line):
            gh_alert_count += 1

        # Markdown tables (header line followed by separator line)
        if idx > 0 and not in_code[idx - 1] and table_sep_re.match(line) and "|" in norm_lines[idx - 1]:
            if not in_md_table:
                md_table_count += 1
                in_md_table = True
        elif "|" not in line:
            in_md_table = False

        # Headings: ATX
        m_atx = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m_atx:
            level = len(m_atx.group(1))
            cleaned_h = clean_heading_text(m_atx.group(2))
            if cleaned_h:
                all_headings.append(cleaned_h)
                if level == 2:
                    h2_headings.append(cleaned_h)
        # Headings: Setext H2 (line of --- under non-empty text, not blank/list/quote/table)
        elif (
            idx > 0
            and not in_code[idx - 1]
            and re.match(r"^-{3,}\s*$", line)
            and norm_lines[idx - 1].strip()
            and not re.match(r"^\s*(?:[-*+>]|#|\||<)", norm_lines[idx - 1])
        ):
            cleaned_h = clean_heading_text(norm_lines[idx - 1])
            if cleaned_h and len(cleaned_h) <= 100:
                all_headings.append(cleaned_h)
                h2_headings.append(cleaned_h)

        # Headings: HTML <h2>...</h2>
        for m_h2 in re.finditer(r"<h2\b[^>]*>(.*?)</h2>", line, re.IGNORECASE):
            cleaned_h = clean_heading_text(m_h2.group(1))
            if cleaned_h:
                all_headings.append(cleaned_h)
                h2_headings.append(cleaned_h)
        for m_h3 in re.finditer(r"<h3\b[^>]*>(.*?)</h3>", line, re.IGNORECASE):
            cleaned_h = clean_heading_text(m_h3.group(1))
            if cleaned_h:
                all_headings.append(cleaned_h)

        # Early TOC checks
        if idx < 120:
            if re.search(r"\b(?:table\s+of\s+contents|contents)\b", line, re.IGNORECASE):
                if re.search(r"^(?:#{1,4}\s|<summary|<h[1-4]|\*\*)", line.strip(), re.IGNORECASE):
                    has_toc = True
            early_internal_anchors += len(re.findall(r"\]\(#[^)\s]+\)|href=[\"']#[^\"']+[\"']", line, re.IGNORECASE))

    if early_internal_anchors >= 4:
        has_toc = True

    # Above-fold tagline check (first 45 lines, matching above_fold_has_visual/code):
    # Look for meaningful descriptive text (not just logo/badges/title/nav links)
    above_fold_has_tagline = False
    for idx in range(min(45, len(norm_lines))):
        if in_code[idx]:
            continue
        raw_l = norm_lines[idx].strip()
        if not raw_l or raw_l.startswith("# ") or re.match(r"^\[[^\]]+\]:\s*", raw_l):
            continue
        # Skip pure HR or pure link nav bars like "[Docs](...) | [Discord](...)"
        # Remove images, badges, HTML tags, markdown link URLs
        s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", raw_l)
        s = re.sub(r"!\[[^\]]*\]\[[^\]]*\]", "", s)
        s = re.sub(r"<[^>]+>", " ", s)
        # Check if line is mostly separator-delimited nav links
        nav_links = re.findall(r"\[[^\]]+\]\([^)]*\)", s)
        s_no_links = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
        s_no_links = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", s_no_links)
        s_clean = re.sub(r"[*_`>|•·|\-/\\\[\]()]", " ", s_no_links)
        s_clean = re.sub(r"\s+", " ", s_clean).strip()
        words = [w for w in s_clean.split() if len(w) > 1]
        # Must look like a descriptive sentence/tagline (>= 4 real words, not pure nav menu of 3+ links)
        if len(words) >= 4 and len(s_clean) >= 20:
            if len(nav_links) >= 3 and sum(len(x) for x in nav_links) > 0.7 * len(s):
                continue
            above_fold_has_tagline = True
            break

    # Extract all links (markdown + HTML href) outside code blocks for bilingual & external docs checks
    all_links: list[tuple[str, str]] = []  # (text, url)
    for m in re.finditer(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+[^)]*)?\)", norm_non_code_text):
        all_links.append((m.group(1), m.group(2).strip("<>")))
    for m in re.finditer(r"(?<!!)\[([^\]]+)\]\[([^\]]*)\]", norm_non_code_text):
        ref_key = (m.group(2) or m.group(1)).strip().lower()
        if ref_key in refs:
            all_links.append((m.group(1), refs[ref_key]))
    for m in re.finditer(r'<a\b[^>]*href\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>', norm_non_code_text, re.IGNORECASE | re.DOTALL):
        text_inner = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        all_links.append((text_inner, m.group(1)))

    has_bilingual_links = False
    for text_l, url_l in all_links:
        if BILINGUAL_URL_RE.search(url_l) or BILINGUAL_TEXT_RE.search(text_l):
            has_bilingual_links = True
            break

    repo_lower = repo_full_name.lower()
    has_external_docs_link = False
    docs_url_re = re.compile(
        r"(?:docs\.|/docs(?:/|$|\?|#)|readthedocs\.|gitbook\.io|mintlify\.|github\.io|"
        r"book\.|manual\.|documentation|/guides?(?:/|$)|/quickstart(?:/|$)|/wiki(?:/|$)|deepwiki\.com)",
        re.IGNORECASE,
    )
    docs_text_re = re.compile(
        r"\b(?:docs|documentation|user\s+guide|handbook|manual|reference|wiki|book|website)\b",
        re.IGNORECASE,
    )
    for text_l, url_l in all_links:
        if not url_l.startswith(("http://", "https://")):
            continue
        url_lower = url_l.lower()
        is_same_repo_non_wiki = (
            f"github.com/{repo_lower}" in url_lower and "/wiki" not in url_lower
        )
        if is_same_repo_non_wiki:
            continue
        if docs_url_re.search(url_l) or (docs_text_re.search(text_l) and "github.com/" not in url_lower):
            has_external_docs_link = True
            break
    # Also detect bare external docs URLs (e.g., "Visit https://ui.shadcn.com/docs")
    if not has_external_docs_link:
        for bm in re.finditer(r"https?://[^\s)\"'<>]+", norm_non_code_text):
            u = bm.group(0).rstrip(".,;:")
            u_lower = u.lower()
            if f"github.com/{repo_lower}" in u_lower and "/wiki" not in u_lower:
                continue
            if docs_url_re.search(u):
                has_external_docs_link = True
                break
    # Also detect external links inside a dedicated Documentation heading section
    if not has_external_docs_link:
        doc_sec_m = re.search(
            r"(?:^|\n)#{2,3}\s+[^\n]*documentation[^\n]*\n(.*?)(?=\n#{1,3}\s|\Z)",
            norm_non_code_text,
            re.IGNORECASE | re.DOTALL,
        )
        if doc_sec_m:
            sec_body = doc_sec_m.group(1)
            for um in re.finditer(r"https?://[^\s)\"'<>]+", sec_body):
                u = um.group(0).lower()
                if f"github.com/{repo_lower}" not in u or "/wiki" in u:
                    has_external_docs_link = True
                    break
    if not has_external_docs_link and homepage:
        hp_lower = homepage.lower()
        if hp_lower.startswith(("http://", "https://")) and f"github.com/{repo_lower}" not in hp_lower:
            if docs_url_re.search(homepage):
                has_external_docs_link = True

    has_install_section = any(INSTALL_HEADING_RE.search(h) for h in all_headings)
    has_comparison_section = any(COMPARISON_HEADING_RE.search(h) for h in all_headings)
    has_nongoals_or_limitations = any(NONGOALS_RE.search(h) for h in all_headings) or bool(
        re.search(
            r"(?:^|\n)\s*(?:#{1,4}|\*\*|>)\s*(?:non[- ]?goals?|anti[- ]?goals?|limitations?|"
            r"caveats?|what\s+(?:it|this)\s+is\s+not|when\s+not\s+to\s+use)",
            norm_non_code_text,
            re.IGNORECASE,
        )
    )

    # AI slop check on prose outside code blocks and outside URLs
    prose_text = "\n".join(non_code_lines_for_prose)
    prose_no_urls = re.sub(r"https?://\S+", " ", prose_text)
    prose_no_html_attrs = re.sub(r"<[^>]+>", " ", prose_no_urls)
    ai_slop_hits = sorted(
        {phrase for phrase, pat in AI_SLOP_PATTERNS if pat.search(prose_no_html_attrs)}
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
        "table_count": md_table_count + html_table_count,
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


def fetch_single_repo(
    category: str,
    candidates: list[str],
    token: str,
    cache_dir: Path | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Fetch repo metadata and README, trying alias candidates on 404."""
    last_err = None
    for slug in candidates:
        repo_url = f"https://api.github.com/repos/{slug}"
        status, repo_data = api_get_json(repo_url, token)
        if status != 200 or not repo_data:
            last_err = f"{slug}: repo HTTP {status}"
            continue

        canonical = repo_data.get("full_name", slug)
        readme_url = f"https://api.github.com/repos/{canonical}/readme"
        r_status, readme_data = api_get_json(readme_url, token)
        if r_status != 200 or not readme_data:
            last_err = f"{canonical}: readme HTTP {r_status}"
            continue

        raw_b64 = readme_data.get("content", "")
        encoding = readme_data.get("encoding", "")
        if encoding == "base64":
            readme_text = base64.b64decode(raw_b64).decode("utf-8", errors="replace")
        else:
            readme_text = raw_b64

        if cache_dir is not None:
            safe_name = canonical.replace("/", "__") + ".md"
            (cache_dir / category).mkdir(parents=True, exist_ok=True)
            (cache_dir / category / safe_name).write_text(readme_text, encoding="utf-8")

        description = repo_data.get("description") or ""
        topics = repo_data.get("topics") or []
        homepage = repo_data.get("homepage") or ""
        lic = repo_data.get("license")
        license_id = None
        if isinstance(lic, dict):
            license_id = lic.get("spdx_id") or lic.get("name")
            if license_id == "NOASSERTION":
                license_id = lic.get("name") or "NOASSERTION"

        metrics = analyze_readme(readme_text, canonical, homepage)

        record: dict[str, Any] = {
            "repo": canonical,
            "category": category,
            "stars": int(repo_data.get("stargazers_count", 0)),
            "forks": int(repo_data.get("forks_count", 0)),
            "created_at": repo_data.get("created_at") or "",
            "pushed_at": repo_data.get("pushed_at") or "",
            "language": repo_data.get("language"),
            "description": description,
            "description_len": len(description),
            "topics": topics,
            "topics_count": len(topics),
            "homepage": homepage,
            "has_pages": bool(repo_data.get("has_pages", False)),
            "license": license_id,
            "readme_filename": readme_data.get("name") or "README.md",
            **metrics,
        }
        return record, None

    return None, last_err or f"{candidates}: unknown failure"


def main() -> int:
    parser = argparse.ArgumentParser(description="Mine group1 cli/library/ai-agent repos.")
    parser.add_argument(
        "--out",
        default=r"d:\Work_Project\ZCodeProject\repo-craft\research\data\group1_cli_lib_ai.json",
        help="Output JSON path",
    )
    parser.add_argument(
        "--cache-dir",
        default="",
        help="Optional directory to cache raw README markdown files for qualitative inspection",
    )
    parser.add_argument(
        "--reanalyze-cache",
        default="",
        help="Re-run README analysis offline using existing --out metadata and cached READMEs",
    )
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    t0 = time.time()
    out_path = Path(args.out)

    if args.reanalyze_cache:
        cache_root = Path(args.reanalyze_cache)
        existing = json.loads(out_path.read_text(encoding="utf-8"))
        updated: list[dict[str, Any]] = []
        for rec in existing:
            safe_name = rec["repo"].replace("/", "__") + ".md"
            md_path = cache_root / rec["category"] / safe_name
            readme_text = md_path.read_text(encoding="utf-8")
            metrics = analyze_readme(readme_text, rec["repo"], rec.get("homepage", ""))
            new_rec = {k: rec[k] for k in (
                "repo", "category", "stars", "forks", "created_at", "pushed_at",
                "language", "description", "description_len", "topics", "topics_count",
                "homepage", "has_pages", "license", "readme_filename",
            )}
            new_rec.update(metrics)
            updated.append(new_rec)
        out_path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Re-analyzed {len(updated)} repos from cache in {time.time() - t0:.2f}s.")
        return 0

    token = get_gh_token()
    cache_dir = Path(args.cache_dir) if args.cache_dir else None

    jobs: list[tuple[str, list[str]]] = []
    for cat, entries in TARGETS.items():
        for candidates in entries:
            jobs.append((cat, candidates))

    records: list[dict[str, Any]] = []
    failures: list[tuple[str, str]] = []
    seen_repos: set[str] = set()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {
            pool.submit(fetch_single_repo, cat, cands, token, cache_dir): (cat, cands)
            for cat, cands in jobs
        }
        for fut in as_completed(future_map):
            cat, cands = future_map[fut]
            rec, err = fut.result()
            if rec:
                key = rec["repo"].lower()
                if key not in seen_repos:
                    seen_repos.add(key)
                    records.append(rec)
            else:
                failures.append((cat, err or str(cands)))

    # If any category fell short of 25, try backups
    counts = {cat: sum(1 for r in records if r["category"] == cat) for cat in TARGETS}
    for cat, cnt in counts.items():
        if cnt < 25 and BACKUPS.get(cat):
            for b_slug in BACKUPS[cat]:
                if counts[cat] >= 25:
                    break
                if b_slug.lower() in seen_repos:
                    continue
                rec, err = fetch_single_repo(cat, [b_slug], token, cache_dir)
                if rec and rec["repo"].lower() not in seen_repos:
                    seen_repos.add(rec["repo"].lower())
                    records.append(rec)
                    counts[cat] += 1
                    print(f"[backup added] {cat}: {rec['repo']}")
                elif err:
                    print(f"[backup failed] {cat}: {err}")

    # Deterministic ordering: category order, then stars descending
    cat_order = {"cli": 0, "library": 1, "ai-agent": 2}
    records.sort(key=lambda r: (cat_order.get(r["category"], 9), -r["stars"], r["repo"].lower()))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    elapsed = time.time() - t0
    print(f"Done in {elapsed:.1f}s. Total repos: {len(records)}")
    for cat in ("cli", "library", "ai-agent"):
        n = sum(1 for r in records if r["category"] == cat)
        print(f"  {cat}: {n}")
    if failures:
        print(f"Initial failures ({len(failures)}):")
        for cat, msg in failures:
            print(f"  [{cat}] {msg}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
