#!/usr/bin/env python3
"""GitHub Primer v8+ local README preview renderer & headless screenshot capturer.

Features:
  - Pure Python 3.10+ stdlib GFM-to-HTML renderer (headings + GitHub anchors, fenced code,
    tables, task lists, GitHub Alerts [!NOTE..CAUTION], <details>, <picture>, inline markup).
  - Strict GitHub sanitizer parity: strips <style>, <script>, <iframe>, <object>, <embed>,
    <form>, inline <svg>, style="...", class="...", target="_blank", and unsafe URLs BEFORE
    wrapping in the GitHub Primer v8+ standalone preview shell.
  - Exact Primer v8+ tokens (Light #ffffff, Dark Default #0d1117, Dark Dimmed #212830,
    and Desync stress-test theme) at 896px inner README content column width.
  - Deterministic <picture> media resolution per target theme + optional headless
    Edge/Chrome --screenshot mode generating preview-light.png, preview-dark.png, etc.
"""

from __future__ import annotations

import argparse
import html
import html.entities
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    from PIL import Image

    HAS_PIL = True
except ImportError:  # pragma: no cover - optional runtime enhancement
    HAS_PIL = False

# Authoritative GitHub Primer v8+ theme definitions (Section 2.3 & Section 6.1)
THEMES: dict[str, dict[str, str]] = {
    "light": {
        "label": "GitHub Primer v8+ · Light Default",
        "color_scheme": "light",
        "media_emulation": "light",
        "bg_default": "#ffffff",
        "bg_muted": "#f6f8fa",
        "bg_inset": "#f6f8fa",
        "border_default": "#d1d9e0",
        "border_muted": "#d1d9e0b3",
        "fg_default": "#1f2328",
        "fg_muted": "#59636e",
        "fg_accent": "#0969da",
        "fg_success": "#1a7f37",
        "fg_attention": "#9a6700",
        "fg_danger": "#d1242f",
        "fg_done": "#8250df",
        "code_inline_bg": "rgba(129, 139, 152, 0.12)",
        "kbd_bg": "#f6f8fa",
    },
    "dark": {
        "label": "GitHub Primer v8+ · Dark Default",
        "color_scheme": "dark",
        "media_emulation": "dark",
        "bg_default": "#0d1117",
        "bg_muted": "#151b23",
        "bg_inset": "#010409",
        "border_default": "#3d444d",
        "border_muted": "#3d444db3",
        "fg_default": "#f0f6fc",
        "fg_muted": "#9198a1",
        "fg_accent": "#4493f8",
        "fg_success": "#3fb950",
        "fg_attention": "#d29922",
        "fg_danger": "#f85149",
        "fg_done": "#ab7df8",
        "code_inline_bg": "rgba(101, 108, 118, 0.24)",
        "kbd_bg": "#151b23",
    },
    "dimmed": {
        "label": "GitHub Primer v8+ · Dark Dimmed",
        "color_scheme": "dark",
        "media_emulation": "dark",
        "bg_default": "#212830",
        "bg_muted": "#262c36",
        "bg_inset": "#151b23",
        "border_default": "#3d444d",
        "border_muted": "#3d444db3",
        "fg_default": "#d1d7e0",
        "fg_muted": "#9198a1",
        "fg_accent": "#478be6",
        "fg_success": "#57ab5a",
        "fg_attention": "#c69026",
        "fg_danger": "#e5534b",
        "fg_done": "#986ee2",
        "code_inline_bg": "rgba(101, 108, 118, 0.26)",
        "kbd_bg": "#262c36",
    },
    "desync": {
        "label": "Theme-Desync Stress Test · Light Canvas + Dark <picture>",
        "color_scheme": "light",
        "media_emulation": "dark",
        "bg_default": "#ffffff",
        "bg_muted": "#f6f8fa",
        "bg_inset": "#f6f8fa",
        "border_default": "#d1d9e0",
        "border_muted": "#d1d9e0b3",
        "fg_default": "#1f2328",
        "fg_muted": "#59636e",
        "fg_accent": "#0969da",
        "fg_success": "#1a7f37",
        "fg_attention": "#9a6700",
        "fg_danger": "#d1242f",
        "fg_done": "#8250df",
        "code_inline_bg": "rgba(129, 139, 152, 0.12)",
        "kbd_bg": "#f6f8fa",
    },
    "desync-dark": {
        "label": "Theme-Desync Stress Test · Dark Canvas + Light <picture>",
        "color_scheme": "dark",
        "media_emulation": "light",
        "bg_default": "#0d1117",
        "bg_muted": "#151b23",
        "bg_inset": "#010409",
        "border_default": "#3d444d",
        "border_muted": "#3d444db3",
        "fg_default": "#f0f6fc",
        "fg_muted": "#9198a1",
        "fg_accent": "#4493f8",
        "fg_success": "#3fb950",
        "fg_attention": "#d29922",
        "fg_danger": "#f85149",
        "fg_done": "#ab7df8",
        "code_inline_bg": "rgba(101, 108, 118, 0.24)",
        "kbd_bg": "#151b23",
    },
}

ALERT_META: dict[str, tuple[str, str]] = {
    "NOTE": ("Note", "note"),
    "TIP": ("Tip", "tip"),
    "IMPORTANT": ("Important", "important"),
    "WARNING": ("Warning", "warning"),
    "CAUTION": ("Caution", "caution"),
}

# Verified GitHub HTML Sanitizer Allowlist (Section 1.1 & 1.2)
VOID_TAGS = {"img", "br", "hr", "source", "input"}
STRIP_WITH_CONTENT_TAGS = {
    "style",
    "script",
    "iframe",
    "object",
    "embed",
    "form",
    "svg",
    "noscript",
    "template",
    "textarea",
    "button",
    "select",
    "link",
    "meta",
}

ALLOWED_ATTRS: dict[str, set[str]] = {
    "picture": set(),
    "source": {"media", "srcset", "type"},
    "img": {"src", "alt", "width", "height", "align", "loading", "title"},
    "div": {"align", "id"},
    "p": {"align", "id"},
    "span": {"id", "title"},
    "br": set(),
    "hr": set(),
    "details": {"open"},
    "summary": set(),
    "table": {"align", "width"},
    "thead": {"align", "valign"},
    "tbody": {"align", "valign"},
    "tfoot": {"align", "valign"},
    "tr": {"align", "valign"},
    "th": {"align", "valign", "colspan", "rowspan", "width"},
    "td": {"align", "valign", "colspan", "rowspan", "width"},
    "caption": {"align"},
    "a": {"href", "id", "name", "title"},
    "h1": {"align", "id"},
    "h2": {"align", "id"},
    "h3": {"align", "id"},
    "h4": {"align", "id"},
    "h5": {"align", "id"},
    "h6": {"align", "id"},
    "ul": {"id"},
    "ol": {"start", "type", "id"},
    "li": {"id"},
    "dl": set(),
    "dt": set(),
    "dd": set(),
    "blockquote": set(),
    "pre": set(),
    "code": set(),
    "kbd": set(),
    "sub": set(),
    "sup": set(),
    "strong": set(),
    "em": set(),
    "del": set(),
    "ins": set(),
    "mark": set(),
    "abbr": {"title"},
    "samp": set(),
    "b": set(),
    "i": set(),
    "small": set(),
    "q": set(),
    "video": {"src", "width", "height", "controls", "muted", "autoplay", "loop"},
}


# ---------------------------------------------------------------------------
# GITHUB ANCHOR SLUGGER & URL HELPERS
# ---------------------------------------------------------------------------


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


def _unique_heading_slug(text: str, seen: dict[str, int]) -> str:
    """Compute a deduplicated GitHub heading anchor slug for rendered HTML."""
    slug = github_slug(text) or "section"
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count}"


def _is_safe_url(url: str, *, allow_mailto: bool = True) -> bool:
    u = url.strip()
    if not u:
        return True
    parsed = urlparse(u)
    if not parsed.scheme:
        return True
    scheme = parsed.scheme.lower()
    if scheme in ("http", "https"):
        return True
    if allow_mailto and scheme == "mailto":
        return True
    return False


def _resolve_asset_url(url: str, readme_dir: Path | None, out_dir: Path | None) -> str:
    """Rebase relative local asset paths from readme_dir so out_dir HTML loads them cleanly."""
    raw = url.strip()
    if not raw or raw.startswith("#") or readme_dir is None or out_dir is None:
        return raw
    parsed = urlparse(raw)
    if parsed.scheme in ("http", "https", "mailto", "data", "file"):
        return raw
    # Split off query/fragment if any
    base_part = parsed.path
    suffix = ""
    if parsed.query:
        suffix += "?" + parsed.query
    if parsed.fragment:
        suffix += "#" + parsed.fragment
    if not base_part:
        return raw

    target = (readme_dir / base_part).resolve()
    try:
        rel = os.path.relpath(target, out_dir.resolve())
        return Path(rel).as_posix() + suffix
    except ValueError:
        return target.as_uri() + suffix


def _first_srcset_url(srcset: str) -> str:
    first = srcset.split(",")[0].strip()
    if not first:
        return ""
    return first.split()[0].strip()


# ---------------------------------------------------------------------------
# GITHUB SANITIZER PARITY + DETERMINISTIC <PICTURE> RESOLVER
# ---------------------------------------------------------------------------


class GitHubSanitizer(HTMLParser):
    """Strip disallowed tags/attributes with exact GitHub html-pipeline parity."""

    def __init__(
        self,
        *,
        readme_dir: Path | None = None,
        out_dir: Path | None = None,
        emulate_media: str | None = None,
    ) -> None:
        super().__init__(convert_charrefs=False)
        self.readme_dir = readme_dir
        self.out_dir = out_dir
        self.emulate_media = emulate_media
        self._out: list[str] = []
        self._skip_stack: list[str] = []
        self._in_picture = False
        self._pic_sources: list[tuple[str, str]] = []
        self._pic_img_attrs: list[tuple[str, str | None]] | None = None
        self._pic_raw_chunks: list[str] = []

    def _emit(self, chunk: str) -> None:
        if self._in_picture:
            self._pic_raw_chunks.append(chunk)
        else:
            self._out.append(chunk)

    def _filter_attrs(self, tag: str, attrs: list[tuple[str, str | None]]) -> list[tuple[str, str | None]]:
        allowed = ALLOWED_ATTRS.get(tag, set())
        cleaned: list[tuple[str, str | None]] = []
        for k, v in attrs:
            key = k.lower()
            if key not in allowed:
                continue
            if key.startswith("on"):
                continue
            val = v if v is not None else ""
            if key == "href":
                if not _is_safe_url(val, allow_mailto=True):
                    continue
            elif key == "src":
                if tag == "video":
                    if not val.strip().startswith("https://github.com/user-attachments/assets/"):
                        continue
                else:
                    if not _is_safe_url(val, allow_mailto=False):
                        continue
                    val = _resolve_asset_url(val, self.readme_dir, self.out_dir)
            elif key == "srcset":
                first_url = _first_srcset_url(val)
                if not _is_safe_url(first_url, allow_mailto=False):
                    continue
                val = _resolve_asset_url(first_url, self.readme_dir, self.out_dir)
            cleaned.append((key, val if v is not None else None))
        return cleaned

    @staticmethod
    def _format_tag(tag: str, attrs: list[tuple[str, str | None]], self_close: bool = False) -> str:
        parts = [f"<{tag}"]
        for k, v in attrs:
            if v is None:
                parts.append(f" {k}")
            else:
                parts.append(f' {k}="{html.escape(v, quote=True)}"')
        parts.append(" />" if self_close else ">")
        return "".join(parts)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self._skip_stack:
            if t in STRIP_WITH_CONTENT_TAGS:
                self._skip_stack.append(t)
            return
        if t in STRIP_WITH_CONTENT_TAGS:
            self._skip_stack.append(t)
            return
        if t not in ALLOWED_ATTRS:
            # Unknown tag: strip the tag wrapper, keep inner text (like GitHub)
            return

        filtered = self._filter_attrs(t, attrs)

        if t == "picture" and self.emulate_media in ("light", "dark"):
            self._in_picture = True
            self._pic_sources = []
            self._pic_img_attrs = None
            self._pic_raw_chunks = []
            return

        if self._in_picture:
            if t == "source":
                attr_map = {k: (v or "") for k, v in filtered}
                media = attr_map.get("media", "")
                srcset = attr_map.get("srcset", "")
                if srcset:
                    self._pic_sources.append((media, srcset))
                return
            if t == "img":
                self._pic_img_attrs = filtered
                return

        self._emit(self._format_tag(t, filtered, self_close=False))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self._skip_stack or t in STRIP_WITH_CONTENT_TAGS:
            return
        if t not in ALLOWED_ATTRS:
            return
        filtered = self._filter_attrs(t, attrs)
        if self._in_picture:
            if t == "source":
                attr_map = {k: (v or "") for k, v in filtered}
                media = attr_map.get("media", "")
                srcset = attr_map.get("srcset", "")
                if srcset:
                    self._pic_sources.append((media, srcset))
                return
            if t == "img":
                self._pic_img_attrs = filtered
                return
        self._emit(self._format_tag(t, filtered, self_close=True))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._skip_stack:
            if t == self._skip_stack[-1]:
                self._skip_stack.pop()
            elif t in self._skip_stack:
                while self._skip_stack and self._skip_stack[-1] != t:
                    self._skip_stack.pop()
                if self._skip_stack:
                    self._skip_stack.pop()
            return

        if t == "picture" and self._in_picture:
            self._flush_picture()
            return

        if t not in ALLOWED_ATTRS or t in VOID_TAGS:
            return
        self._emit(f"</{t}>")

    def _flush_picture(self) -> None:
        target = self.emulate_media or "light"
        matched_src: str | None = None
        pat = re.compile(rf"prefers-color-scheme\s*:\s*{re.escape(target)}\b", re.IGNORECASE)
        for media, srcset in self._pic_sources:
            if pat.search(media):
                matched_src = srcset
                break

        img_attrs = list(self._pic_img_attrs or [])
        if matched_src:
            replaced = False
            new_attrs: list[tuple[str, str | None]] = []
            for k, v in img_attrs:
                if k == "src":
                    new_attrs.append(("src", matched_src))
                    replaced = True
                else:
                    new_attrs.append((k, v))
            if not replaced:
                new_attrs.insert(0, ("src", matched_src))
            img_attrs = new_attrs

        self._in_picture = False
        if img_attrs:
            self._out.append(f'<picture data-rc-media="{target}">')
            self._out.append(self._format_tag("img", img_attrs, self_close=False))
            self._out.append("</picture>")
        self._pic_sources = []
        self._pic_img_attrs = None
        self._pic_raw_chunks = []

    def handle_data(self, data: str) -> None:
        if self._skip_stack:
            return
        self._emit(data)

    def handle_entityref(self, name: str) -> None:
        if self._skip_stack:
            return
        self._emit(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if self._skip_stack:
            return
        self._emit(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        # Preserve internal renderer tokens ONLY; strip user HTML comments just like GitHub
        if data.startswith("RC-SYS:"):
            self._emit(f"<!--{data}-->")

    def get_html(self) -> str:
        if self._in_picture:
            self._flush_picture()
        return "".join(self._out)


_DANGEROUS_TAG_SCAN_RE = re.compile(
    r"""<!--.*?-->|<(/?)(script|style|iframe|svg|object|embed|form|noscript|template|textarea|button|select)\b(?:[^<>"']+|"[^"]*"|'[^']*')*(/?)>""",
    re.IGNORECASE | re.DOTALL,
)


def _strip_unclosed_dangerous_tags(raw_html: str) -> str:
    """Strip unclosed dangerous opening tags (e.g. unclosed <script>/<style>) so parser won't eat to EOF."""
    drop_spans: list[tuple[int, int]] = []
    stacks: dict[str, list[tuple[int, int]]] = {}
    pos = 0
    n = len(raw_html)
    while pos < n:
        m = _DANGEROUS_TAG_SCAN_RE.search(raw_html, pos)
        if not m:
            break
        tag = m.group(2)
        if tag is None:
            pos = m.end()
            continue
        tag_l = tag.lower()
        is_close = bool(m.group(1))
        is_self_close = bool(m.group(3))
        if not is_close and not is_self_close:
            if tag_l in ("script", "style"):
                close_m = re.search(rf"</{tag_l}\s*>", raw_html[m.end() :], re.IGNORECASE)
                if close_m:
                    pos = m.end() + close_m.end()
                else:
                    drop_spans.append((m.start(), m.end()))
                    pos = m.end()
                continue
            stacks.setdefault(tag_l, []).append((m.start(), m.end()))
        elif is_close:
            stk = stacks.get(tag_l)
            if stk:
                stk.pop()
        pos = m.end()

    for rem_list in stacks.values():
        drop_spans.extend(rem_list)

    if not drop_spans:
        return raw_html
    drop_spans.sort()
    out: list[str] = []
    cursor = 0
    for s, e in drop_spans:
        if s >= cursor:
            out.append(raw_html[cursor:s])
            cursor = e
    out.append(raw_html[cursor:])
    return "".join(out)


def sanitize_github_html(
    raw_html: str,
    *,
    readme_dir: Path | None = None,
    out_dir: Path | None = None,
    emulate_media: str | None = None,
) -> str:
    safe_raw = _strip_unclosed_dangerous_tags(raw_html)
    parser = GitHubSanitizer(
        readme_dir=readme_dir,
        out_dir=out_dir,
        emulate_media=emulate_media,
    )
    parser.feed(safe_raw)
    parser.close()
    return parser.get_html()


# ---------------------------------------------------------------------------
# PURE-STDLIB GFM-TO-HTML RENDERER
# ---------------------------------------------------------------------------

FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ATX_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$")
HR_RE = re.compile(r"^ {0,3}(?:(\*[ \t]*){3,}|(-[ \t]*){3,}|(_[ \t]*){3,})$")
ALERT_HEADER_RE = re.compile(r"^>[ \t]*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*$")
UL_ITEM_RE = re.compile(r"^([ \t]*)[-*+][ \t]+(.*)$")
OL_ITEM_RE = re.compile(r"^([ \t]*)(\d+)[.)][ \t]+(.*)$")
TASK_ITEM_RE = re.compile(r"^\[([ xX])\][ \t]+(.*)$")
TABLE_SEP_RE = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$")
RAW_BLOCK_START_RE = re.compile(
    r"^ {0,3}<(/?(?:picture|source|div|p|details|summary|table|thead|tbody|tfoot|tr|th|td|caption|"
    r"h[1-6]|ul|ol|li|dl|dt|dd|hr|br|blockquote|pre|video|style|script|iframe|svg|object|embed|form)\b|!--)",
    re.IGNORECASE,
)


def _split_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells: list[str] = []
    buf: list[str] = []
    escaped = False
    in_code = False
    for ch in s:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\" and not in_code:
            escaped = True
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    cells.append("".join(buf).strip())
    return cells


def _parse_table_alignments(sep_line: str) -> list[str]:
    aligns: list[str] = []
    for cell in _split_table_row(sep_line):
        c = cell.strip()
        left = c.startswith(":")
        right = c.endswith(":")
        if left and right:
            aligns.append("center")
        elif right:
            aligns.append("right")
        elif left:
            aligns.append("left")
        else:
            aligns.append("")
    return aligns


_ENTITY_REF_RE = re.compile(
    r"&([A-Za-z][A-Za-z0-9]{1,31}|#[0-9]{1,7}|#[xX][0-9A-Fa-f]{1,6});"
)
_INLINE_HTML_TAG_RE = re.compile(
    r"""(<!--.*?-->|</?[A-Za-z][A-Za-z0-9-]*(?:\s+(?:[^<>"']+|"[^"]*"|'[^']*')*)?/?>)""",
    re.DOTALL,
)


def _is_valid_html_entity(token: str) -> bool:
    inner = token[1:-1]
    if inner.startswith("#"):
        return True
    return f"{inner};" in html.entities.html5


def _escape_preserving_entities(text: str, *, quote: bool = False) -> str:
    """Escape HTML metacharacters while preserving valid HTML entities without double-escaping."""
    parts: list[str] = []
    last = 0
    for m in _ENTITY_REF_RE.finditer(text):
        if m.start() > last:
            parts.append(html.escape(text[last : m.start()], quote=quote))
        tok = m.group(0)
        parts.append(tok if _is_valid_html_entity(tok) else html.escape(tok, quote=quote))
        last = m.end()
    if last < len(text):
        parts.append(html.escape(text[last:], quote=quote))
    return "".join(parts)


def _parse_md_dest(raw_dest: str) -> tuple[str, str | None]:
    dest = raw_dest.strip()
    m_angle = re.match(r'^<([^>]*)>(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?$', dest)
    if m_angle:
        return m_angle.group(1), m_angle.group(2) or m_angle.group(3)
    m_plain = re.match(r'^(\S+)(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?$', dest)
    if m_plain:
        return m_plain.group(1), m_plain.group(2) or m_plain.group(3)
    return dest, None


def _scan_bracket_links(s: str, *, is_image: bool, repl_fn: Any) -> str:
    """Scan ![alt](dest) or [label](dest) with balanced-parenthesis destination parsing."""
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        if is_image:
            if not s.startswith("![", i):
                out.append(s[i])
                i += 1
                continue
            label_start = i + 2
        else:
            if s[i] != "[" or (i > 0 and s[i - 1] == "!"):
                out.append(s[i])
                i += 1
                continue
            label_start = i + 1

        b_depth = 1
        j = label_start
        while j < n and b_depth > 0:
            if s[j] == "[":
                b_depth += 1
            elif s[j] == "]":
                b_depth -= 1
                if b_depth == 0:
                    break
            j += 1

        if b_depth != 0 or j + 1 >= n or s[j + 1] != "(":
            out.append(s[i])
            i += 1
            continue

        label = s[label_start:j]
        if not is_image and not label:
            out.append(s[i])
            i += 1
            continue

        pos = j + 1
        p = pos
        p_depth = 0
        in_quote: str | None = None
        while p < n:
            ch = s[p]
            if in_quote:
                if ch == "\\" and p + 1 < n:
                    p += 2
                    continue
                if ch == in_quote:
                    in_quote = None
                p += 1
                continue
            if ch in ('"', "'") and p > pos + 1 and s[p - 1].isspace():
                in_quote = ch
            elif ch == "(":
                p_depth += 1
            elif ch == ")":
                p_depth -= 1
                if p_depth == 0:
                    break
            p += 1

        if p_depth != 0:
            out.append(s[i])
            i += 1
            continue

        raw_dest = s[pos + 1 : p]
        out.append(repl_fn(label, raw_dest))
        i = p + 1
    return "".join(out)


def _format_inline_prose(text: str) -> str:
    """Escape prose preserving valid HTML entities, then apply GFM emphasis/strikethrough."""
    s = _escape_preserving_entities(text, quote=False)
    s = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", s)
    s = re.sub(r"\*\*\*(?=\S)(.+?)(?<=\S)\*\*\*", r"<strong><em>\1</em></strong>", s)
    s = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(?=\S)(.+?)(?<=\S)\*", r"<em>\1</em>", s)
    s = re.sub(r"(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)", r"<em>\1</em>", s)
    return s


def render_inline_gfm(text: str) -> str:
    """Render GFM inline syntax while preserving raw HTML tags for the sanitizer pass."""
    tokens: list[str] = []
    s = text.replace("\x00", "")

    def stash(html_piece: str) -> str:
        idx = len(tokens)
        tokens.append(html_piece)
        return f"\x00T{idx}\x00"

    def unstash(val: str) -> str:
        for _ in range(8):
            if "\x00T" not in val:
                break
            val = re.sub(r"\x00T(\d+)\x00", lambda m: tokens[int(m.group(1))], val)
        return val

    # 1. Inline code spans (handles single or multi-backtick spans)
    def repl_code(m: re.Match[str]) -> str:
        code_inner = m.group(2)
        if len(code_inner) >= 2 and code_inner.startswith(" ") and code_inner.endswith(" ") and code_inner.strip():
            code_inner = code_inner[1:-1]
        return stash(f"<code>{html.escape(code_inner)}</code>")

    s = re.sub(r"(`+)(?!`)(.+?)\1(?!`)", repl_code, s)

    # 2. Autolinks <https://...> then raw inline HTML tags/comments (respecting quoted '>' attributes)
    def repl_autolink(m: re.Match[str]) -> str:
        esc = _escape_preserving_entities(m.group(1), quote=True)
        return stash(f'<a href="{esc}">{esc}</a>')

    s = re.sub(r"<(https?://[^\s<>]+)>", repl_autolink, s)
    s = _INLINE_HTML_TAG_RE.sub(lambda m: stash(m.group(1)), s)

    # 3. Backslash escapes for Markdown punctuation (including \$)
    s = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|$~<>])", lambda m: stash(html.escape(m.group(1))), s)

    # 4. Images: ![alt](url "title") with balanced-paren URLs
    def repl_img(alt: str, raw_dest: str) -> str:
        src, title_txt = _parse_md_dest(raw_dest)
        src_clean = _escape_preserving_entities(unstash(src), quote=True)
        alt_clean = _escape_preserving_entities(unstash(alt), quote=True)
        title_attr = f' title="{_escape_preserving_entities(unstash(title_txt), quote=True)}"' if title_txt else ""
        return stash(f'<img src="{src_clean}" alt="{alt_clean}"{title_attr}>')

    s = _scan_bracket_links(s, is_image=True, repl_fn=repl_img)

    # 5. Links: [label](url "title") with balanced-paren URLs & recursive inline label formatting
    def repl_link(label: str, raw_dest: str) -> str:
        href, title_txt = _parse_md_dest(raw_dest)
        href_clean = _escape_preserving_entities(unstash(href), quote=True)
        title_attr = f' title="{_escape_preserving_entities(unstash(title_txt), quote=True)}"' if title_txt else ""
        rendered_label = _format_inline_prose(label)
        return stash(f'<a href="{href_clean}"{title_attr}>{rendered_label}</a>')

    s = _scan_bracket_links(s, is_image=False, repl_fn=repl_link)

    # 6. Bare URLs outside stashed tokens (trim trailing punctuation & unmatched closing parens)
    def repl_bare_url(m: re.Match[str]) -> str:
        raw_url = m.group(1)
        trailing = ""
        while raw_url:
            if raw_url[-1] in ".,;:!?":
                trailing = raw_url[-1] + trailing
                raw_url = raw_url[:-1]
            elif raw_url[-1] == ")" and raw_url.count(")") > raw_url.count("("):
                trailing = ")" + trailing
                raw_url = raw_url[:-1]
            else:
                break
        if not raw_url:
            return m.group(0)
        esc = _escape_preserving_entities(raw_url, quote=True)
        return stash(f'<a href="{esc}">{esc}</a>') + trailing

    s = re.sub(r"(?<!['\"=])(https?://[^\s<>]+)", repl_bare_url, s)

    # 7. Remaining outer prose (entities preserved + emphasis/strikethrough)
    s = _format_inline_prose(s)

    # 8. Restore stashed tokens (handles nested code/img inside link labels)
    return unstash(s)


def _match_list_item(line: str) -> tuple[int, bool, int | None, str] | None:
    ulm = UL_ITEM_RE.match(line)
    if ulm:
        return (len(ulm.group(1).expandtabs(4)), False, None, ulm.group(2))
    olm = OL_ITEM_RE.match(line)
    if olm:
        return (len(olm.group(1).expandtabs(4)), True, int(olm.group(2)), olm.group(3))
    return None


def _render_list_tree(
    lines: list[str],
    start_idx: int,
    base_indent: int,
    is_ordered: bool,
    first_num: int | None,
    sys_blocks: list[str],
    stash_sys: Any,
) -> tuple[str, int]:
    """Parse nested multi-level unordered/ordered/task lists by leading indentation."""
    n = len(lines)
    i = start_idx
    list_tag = "ol" if is_ordered else "ul"
    start_attr = f' start="{first_num}"' if (is_ordered and first_num is not None and first_num != 1) else ""
    items_html: list[str] = []

    while i < n:
        matched = _match_list_item(lines[i])
        if matched is None:
            break
        indent, item_ordered, _, text_part = matched
        if indent < base_indent:
            break
        if indent == base_indent and item_ordered != is_ordered:
            break
        if indent > base_indent:
            # Deeper orphan item without new parent: treat as child or stop safely
            break

        i += 1
        cont = [text_part]
        while i < n and lines[i].strip():
            if _match_list_item(lines[i]) is not None:
                break
            if FENCE_OPEN_RE.match(lines[i]) or ATX_HEADING_RE.match(lines[i]) or HR_RE.match(lines[i]):
                break
            lead_len = len(lines[i]) - len(lines[i].lstrip(" \t"))
            lead_cols = len(lines[i][:lead_len].expandtabs(4))
            if lead_cols < max(2, base_indent + 1):
                break
            cont.append(lines[i].strip())
            i += 1

        joined = " ".join(cont)
        child_parts: list[str] = []
        while i < n:
            peek = i
            while peek < n and not lines[peek].strip():
                peek += 1
            if peek >= n:
                break
            next_item = _match_list_item(lines[peek])
            if next_item is not None and next_item[0] > base_indent:
                child_indent, child_ordered, child_num, _ = next_item
                child_html, i = _render_list_tree(
                    lines, peek, child_indent, child_ordered, child_num, sys_blocks, stash_sys
                )
                child_parts.append(child_html)
                continue
            break

        tm = TASK_ITEM_RE.match(joined)
        if tm and not is_ordered:
            checked = tm.group(1).lower() == "x"
            chk_attr = " checked" if checked else ""
            task_body = render_inline_gfm(tm.group(2))
            if child_parts:
                task_body += "\n" + "\n".join(child_parts)
            items_html.append(
                stash_sys(
                    '<li class="task-list-item">'
                    f'<input type="checkbox" class="task-list-item-checkbox" disabled{chk_attr}> '
                    f"{task_body}</li>"
                )
            )
        else:
            li_body = render_inline_gfm(joined)
            if child_parts:
                li_body += "\n" + "\n".join(child_parts)
            items_html.append(f"<li>{li_body}</li>")

    return f"<{list_tag}{start_attr}>\n" + "\n".join(items_html) + f"\n</{list_tag}>", i


def _render_blocks(
    lines: list[str],
    seen_slugs: dict[str, int],
    sys_blocks: list[str],
) -> str:
    """Block-level GFM parser supporting alerts, tables, fenced code, lists, and HTML blocks."""
    out: list[str] = []
    n = len(lines)
    i = 0

    def stash_sys(trusted_html: str) -> str:
        idx = len(sys_blocks)
        sys_blocks.append(trusted_html)
        return f"<!--RC-SYS:{idx}-->"

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Blank line
        if not stripped:
            i += 1
            continue

        # 1. Fenced code block
        fm = FENCE_OPEN_RE.match(line)
        if fm:
            fence = fm.group(1)
            info = fm.group(2).strip()
            lang = info.split()[0].lower() if info else ""
            code_lines: list[str] = []
            i += 1
            close_pat = re.compile(rf"^ {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$")
            while i < n and not close_pat.match(lines[i]):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            code_text = html.escape("\n".join(code_lines))
            if lang == "mermaid":
                out.append(
                    stash_sys(
                        '<div class="rc-mermaid-box">'
                        '<div class="rc-mermaid-label">Mermaid Diagram (rendered natively on github.com)</div>'
                        f"<pre><code>{code_text}</code></pre>"
                        "</div>"
                    )
                )
            else:
                lang_attr = f' data-lang="{html.escape(lang, quote=True)}"' if lang else ""
                out.append(stash_sys(f"<pre{lang_attr}><code>{code_text}</code></pre>"))
            continue

        # 2. ATX Heading
        hm = ATX_HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            content = (hm.group(2) or "").strip()
            slug = _unique_heading_slug(content, seen_slugs)
            out.append(f'<h{level} id="{html.escape(slug, quote=True)}">{render_inline_gfm(content)}</h{level}>')
            i += 1
            continue

        # 3. Horizontal Rule
        if HR_RE.match(line):
            out.append("<hr>")
            i += 1
            continue

        # 4. Setext Heading (only if next line is === or ---)
        if i + 1 < n and re.match(r"^ {0,3}(=+|-+)[ \t]*$", lines[i + 1]) and not line.lstrip().startswith((">", "-", "*", "+")):
            level = 1 if lines[i + 1].lstrip().startswith("=") else 2
            content = stripped
            slug = _unique_heading_slug(content, seen_slugs)
            out.append(f'<h{level} id="{html.escape(slug, quote=True)}">{render_inline_gfm(content)}</h{level}>')
            i += 2
            continue

        # 5. GitHub Alert (> [!NOTE..CAUTION], top-level zero leading indentation)
        am = ALERT_HEADER_RE.match(line)
        if am:
            alert_type = am.group(1)
            label, css_key = ALERT_META[alert_type]
            body_lines: list[str] = []
            i += 1
            while i < n and lines[i].startswith(">"):
                sub = lines[i][1:]
                if sub.startswith(" "):
                    sub = sub[1:]
                body_lines.append(sub)
                i += 1
            inner_html = _render_blocks(body_lines, seen_slugs, sys_blocks)
            # Sanitize alert body BEFORE injecting trusted GitHub Primer alert container
            out.append(
                stash_sys(
                    f'<div class="markdown-alert markdown-alert-{css_key}" data-alert="{css_key}">'
                    f'<p class="markdown-alert-title">{label}</p>'
                    f"{inner_html}"
                    "</div>"
                )
            )
            continue

        # 6. Regular Blockquote
        if re.match(r"^ {0,3}>", line):
            bq_lines: list[str] = []
            while i < n and re.match(r"^ {0,3}>", lines[i]):
                sub = re.sub(r"^ {0,3}> ?", "", lines[i], count=1)
                bq_lines.append(sub)
                i += 1
            inner = _render_blocks(bq_lines, seen_slugs, sys_blocks)
            out.append(f"<blockquote>\n{inner}\n</blockquote>")
            continue

        # 7. GFM Table
        if i + 1 < n and "|" in line and TABLE_SEP_RE.match(lines[i + 1]):
            headers = _split_table_row(line)
            aligns = _parse_table_alignments(lines[i + 1])
            i += 2
            rows_data: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows_data.append(_split_table_row(lines[i]))
                i += 1
            thead_cells = []
            for idx, hcell in enumerate(headers):
                al = aligns[idx] if idx < len(aligns) else ""
                al_attr = f' align="{al}"' if al else ""
                thead_cells.append(f"<th{al_attr}>{render_inline_gfm(hcell)}</th>")
            tbody_rows = []
            for r in rows_data:
                tds = []
                for idx in range(len(headers)):
                    val = r[idx] if idx < len(r) else ""
                    al = aligns[idx] if idx < len(aligns) else ""
                    al_attr = f' align="{al}"' if al else ""
                    tds.append(f"<td{al_attr}>{render_inline_gfm(val)}</td>")
                tbody_rows.append("<tr>" + "".join(tds) + "</tr>")
            out.append(
                "<table>\n<thead><tr>"
                + "".join(thead_cells)
                + "</tr></thead>\n<tbody>\n"
                + "\n".join(tbody_rows)
                + "\n</tbody>\n</table>"
            )
            continue

        # 8. Unordered / Task List or Ordered List (multi-level nested tree)
        first_item = _match_list_item(line)
        if first_item is not None:
            base_indent, is_ordered, first_num, _ = first_item
            list_html, i = _render_list_tree(lines, i, base_indent, is_ordered, first_num, sys_blocks, stash_sys)
            out.append(list_html)
            continue

        # 9. Raw HTML blocks (respecting blank-line separation like CommonMark Type 6)
        if RAW_BLOCK_START_RE.match(line):
            # Special case: multiline <style> / <script> / <svg> / <iframe> must only consume to a real closing tag
            m_raw = re.match(r"^ {0,3}<(style|script|svg|iframe)\b", line, re.IGNORECASE)
            if m_raw:
                raw_tag = m_raw.group(1).lower()
                close_re = re.compile(rf"</{raw_tag}\s*>", re.IGNORECASE)
                if close_re.search(line) or re.search(r"/>\s*$", line):
                    out.append(line)
                    i += 1
                    continue
                # Look ahead (skipping fenced code blocks) to verify a closing tag exists before EOF
                found_close = -1
                j = i + 1
                in_fence_pat: re.Pattern[str] | None = None
                while j < n:
                    if in_fence_pat is not None:
                        if in_fence_pat.match(lines[j]):
                            in_fence_pat = None
                        j += 1
                        continue
                    f_open = FENCE_OPEN_RE.match(lines[j])
                    if f_open:
                        fence_s = f_open.group(1)
                        in_fence_pat = re.compile(rf"^ {{0,3}}{re.escape(fence_s[0])}{{{len(fence_s)},}}[ \t]*$")
                        j += 1
                        continue
                    if close_re.search(lines[j]):
                        found_close = j
                        break
                    j += 1
                if found_close != -1:
                    out.append("\n".join(lines[i : found_close + 1]))
                    i = found_close + 1
                else:
                    # Unclosed <script>/<style>/<svg>/<iframe>: strip ONLY this unclosed tag/line
                    i += 1
                continue

            html_lines = [line]
            i += 1
            while i < n and lines[i].strip():
                html_lines.append(lines[i])
                i += 1
            out.append("\n".join(html_lines))
            continue

        # 10. Paragraph
        para_lines = [line]
        i += 1
        while i < n and lines[i].strip():
            nxt = lines[i]
            if (
                FENCE_OPEN_RE.match(nxt)
                or ATX_HEADING_RE.match(nxt)
                or HR_RE.match(nxt)
                or re.match(r"^ {0,3}>", nxt)
                or UL_ITEM_RE.match(nxt)
                or OL_ITEM_RE.match(nxt)
                or RAW_BLOCK_START_RE.match(nxt)
                or (i + 1 < n and "|" in nxt and TABLE_SEP_RE.match(lines[i + 1]))
            ):
                break
            para_lines.append(nxt)
            i += 1
        out.append(f"<p>{render_inline_gfm(' '.join(p.strip() for p in para_lines))}</p>")

    return "\n".join(out)


def render_markdown_to_sanitized_html(
    markdown_text: str,
    *,
    readme_dir: Path | None = None,
    out_dir: Path | None = None,
    emulate_media: str | None = None,
) -> str:
    """Convert GFM Markdown to GitHub-sanitized HTML with trusted Primer UI structures."""
    lines = markdown_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    seen_slugs: dict[str, int] = {}
    sys_blocks: list[str] = []
    raw_html = _render_blocks(lines, seen_slugs, sys_blocks)

    # Pass 1: sanitize user-generated HTML & resolve <picture> media
    sanitized = sanitize_github_html(
        raw_html,
        readme_dir=readme_dir,
        out_dir=out_dir,
        emulate_media=emulate_media,
    )

    # Also sanitize inner prose of alert/task blocks before substituting trusted wrappers
    def restore_sys(match: re.Match[str]) -> str:
        block = sys_blocks[int(match.group(1))]
        if block.startswith('<div class="markdown-alert '):
            # Sanitize everything after the trusted title paragraph
            split_marker = "</p>"
            pos = block.find(split_marker)
            if pos != -1:
                head = block[: pos + len(split_marker)]
                tail = block[pos + len(split_marker) : -len("</div>")]
                clean_tail = sanitize_github_html(
                    tail,
                    readme_dir=readme_dir,
                    out_dir=out_dir,
                    emulate_media=emulate_media,
                )
                return head + clean_tail + "</div>"
        elif block.startswith('<li class="task-list-item">'):
            marker = "> "
            pos = block.find(marker, block.find("<input"))
            if pos != -1:
                head = block[: pos + len(marker)]
                tail = block[pos + len(marker) : -len("</li>")]
                clean_tail = sanitize_github_html(
                    tail,
                    readme_dir=readme_dir,
                    out_dir=out_dir,
                    emulate_media=emulate_media,
                )
                return head + clean_tail + "</li>"
        return block

    # Restore nested placeholders (e.g., code blocks inside alerts or nested task lists)
    for _ in range(32):
        if "<!--RC-SYS:" not in sanitized:
            break
        sanitized = re.sub(r"<!--RC-SYS:(\d+)-->", restore_sys, sanitized)

    return sanitized


# ---------------------------------------------------------------------------
# STANDALONE GITHUB PRIMER v8+ HTML SHELL
# ---------------------------------------------------------------------------


def build_primer_html(
    body_html: str,
    theme_name: str,
    readme_name: str = "README.md",
) -> str:
    """Wrap sanitized README body in an exact GitHub Primer v8+ standalone page."""
    t = THEMES[theme_name]
    title_text = f"{readme_name} — {t['label']}"
    return f"""<!DOCTYPE html>
<html lang="en" data-color-mode="{t['color_scheme']}" data-rc-theme="{theme_name}" data-rc-media="{t['media_emulation']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title_text)}</title>
<style id="rc-primer-v8">
:root {{
  color-scheme: {t['color_scheme']};
  --bgColor-default: {t['bg_default']};
  --bgColor-muted: {t['bg_muted']};
  --bgColor-inset: {t['bg_inset']};
  --borderColor-default: {t['border_default']};
  --borderColor-muted: {t['border_muted']};
  --fgColor-default: {t['fg_default']};
  --fgColor-muted: {t['fg_muted']};
  --fgColor-accent: {t['fg_accent']};
  --fgColor-success: {t['fg_success']};
  --fgColor-attention: {t['fg_attention']};
  --fgColor-danger: {t['fg_danger']};
  --fgColor-done: {t['fg_done']};
  --code-inline-bg: {t['code_inline_bg']};
  --kbd-bg: {t['kbd_bg']};
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0;
  padding: 0;
  background-color: var(--bgColor-default);
  color: var(--fgColor-default);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
  font-size: 16px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}}
.rc-page {{
  max-width: 962px;
  margin: 24px auto 48px;
  padding: 0 16px;
}}
.rc-box {{
  border: 1px solid var(--borderColor-default);
  border-radius: 6px;
  background-color: var(--bgColor-default);
  overflow: hidden;
}}
.rc-box-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background-color: var(--bgColor-muted);
  border-bottom: 1px solid var(--borderColor-default);
  font-size: 13px;
  font-weight: 600;
  color: var(--fgColor-default);
}}
.rc-box-meta {{
  font-weight: 500;
  color: var(--fgColor-muted);
  font-size: 12px;
}}
/* Exact GitHub Primer v8+ 896px inner content column */
.markdown-body {{
  box-sizing: content-box;
  max-width: 896px;
  margin: 0 auto;
  padding: 32px;
  font-size: 16px;
  line-height: 1.5;
  word-wrap: break-word;
}}
.markdown-body > *:first-child {{ margin-top: 0 !important; }}
.markdown-body > *:last-child {{ margin-bottom: 0 !important; }}
.markdown-body h1, .markdown-body h2, .markdown-body h3,
.markdown-body h4, .markdown-body h5, .markdown-body h6 {{
  margin-top: 24px;
  margin-bottom: 16px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--fgColor-default);
}}
.markdown-body h1 {{
  font-size: 2em;
  padding-bottom: 0.3em;
  border-bottom: 1px solid var(--borderColor-muted);
}}
.markdown-body h2 {{
  font-size: 1.5em;
  padding-bottom: 0.3em;
  border-bottom: 1px solid var(--borderColor-muted);
}}
.markdown-body h3 {{ font-size: 1.25em; }}
.markdown-body h4 {{ font-size: 1em; }}
.markdown-body h5 {{ font-size: 0.875em; }}
.markdown-body h6 {{ font-size: 0.85em; color: var(--fgColor-muted); }}
.markdown-body p, .markdown-body blockquote, .markdown-body ul,
.markdown-body ol, .markdown-body dl, .markdown-body table,
.markdown-body pre, .markdown-body details {{
  margin-top: 0;
  margin-bottom: 16px;
}}
.markdown-body a {{
  color: var(--fgColor-accent);
  text-decoration: none;
}}
.markdown-body a:hover {{ text-decoration: underline; }}
.markdown-body hr {{
  height: 0.25em;
  padding: 0;
  margin: 24px 0;
  background-color: var(--borderColor-default);
  border: 0;
}}
.markdown-body img {{
  max-width: 100%;
  height: auto;
  box-sizing: content-box;
  background-color: transparent;
}}
.markdown-body picture {{ display: inline-block; max-width: 100%; }}
.markdown-body code, .markdown-body kbd, .markdown-body pre, .markdown-body samp {{
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
}}
.markdown-body code {{
  padding: 0.2em 0.4em;
  margin: 0;
  font-size: 85%;
  background-color: var(--code-inline-bg);
  border-radius: 6px;
}}
.markdown-body pre {{
  padding: 16px;
  overflow: auto;
  font-size: 85%;
  line-height: 1.45;
  background-color: var(--bgColor-muted);
  border-radius: 6px;
  border: 1px solid var(--borderColor-muted);
}}
.markdown-body pre code {{
  display: inline;
  padding: 0;
  margin: 0;
  font-size: 100%;
  background-color: transparent;
  border: 0;
}}
.markdown-body kbd {{
  display: inline-block;
  padding: 3px 5px;
  font-size: 11px;
  line-height: 10px;
  color: var(--fgColor-default);
  vertical-align: middle;
  background-color: var(--kbd-bg);
  border: 1px solid var(--borderColor-default);
  border-radius: 6px;
  box-shadow: inset 0 -1px 0 var(--borderColor-default);
}}
.markdown-body blockquote {{
  padding: 0 1em;
  color: var(--fgColor-muted);
  border-left: 0.25em solid var(--borderColor-default);
  margin-left: 0;
  margin-right: 0;
}}
.markdown-body ul, .markdown-body ol {{
  padding-left: 2em;
}}
.markdown-body li + li {{ margin-top: 0.25em; }}
.markdown-body li.task-list-item {{
  list-style-type: none;
  margin-left: -1.4em;
}}
.markdown-body table {{
  display: block;
  width: max-content;
  max-width: 100%;
  overflow: auto;
  border-spacing: 0;
  border-collapse: collapse;
}}
.markdown-body table th {{ font-weight: 600; }}
.markdown-body table th, .markdown-body table td {{
  padding: 6px 13px;
  border: 1px solid var(--borderColor-default);
}}
.markdown-body table tr {{
  background-color: var(--bgColor-default);
  border-top: 1px solid var(--borderColor-muted);
}}
.markdown-body table tr:nth-child(2n) {{
  background-color: var(--bgColor-muted);
}}
.markdown-body details {{
  padding: 8px 12px;
  border: 1px solid var(--borderColor-muted);
  border-radius: 6px;
  background-color: var(--bgColor-default);
}}
.markdown-body details > summary {{
  cursor: pointer;
  font-weight: 600;
}}
.markdown-body details[open] > summary {{
  margin-bottom: 10px;
}}
/* GitHub Alerts (Section 1.4) */
.markdown-body .markdown-alert {{
  padding: 8px 16px;
  margin-bottom: 16px;
  color: inherit;
  border-left: 0.25em solid var(--borderColor-default);
}}
.markdown-body .markdown-alert > :last-child {{ margin-bottom: 0; }}
.markdown-body .markdown-alert-title {{
  display: flex;
  align-items: center;
  font-weight: 600;
  margin-bottom: 6px;
}}
.markdown-body .markdown-alert-note {{ border-left-color: var(--fgColor-accent); }}
.markdown-body .markdown-alert-note .markdown-alert-title {{ color: var(--fgColor-accent); }}
.markdown-body .markdown-alert-note .markdown-alert-title::before {{ content: "ⓘ"; margin-right: 8px; }}
.markdown-body .markdown-alert-tip {{ border-left-color: var(--fgColor-success); }}
.markdown-body .markdown-alert-tip .markdown-alert-title {{ color: var(--fgColor-success); }}
.markdown-body .markdown-alert-tip .markdown-alert-title::before {{ content: "✦"; margin-right: 8px; }}
.markdown-body .markdown-alert-important {{ border-left-color: var(--fgColor-done); }}
.markdown-body .markdown-alert-important .markdown-alert-title {{ color: var(--fgColor-done); }}
.markdown-body .markdown-alert-important .markdown-alert-title::before {{ content: "◈"; margin-right: 8px; }}
.markdown-body .markdown-alert-warning {{ border-left-color: var(--fgColor-attention); }}
.markdown-body .markdown-alert-warning .markdown-alert-title {{ color: var(--fgColor-attention); }}
.markdown-body .markdown-alert-warning .markdown-alert-title::before {{ content: "▲"; margin-right: 8px; }}
.markdown-body .markdown-alert-caution {{ border-left-color: var(--fgColor-danger); }}
.markdown-body .markdown-alert-caution .markdown-alert-title {{ color: var(--fgColor-danger); }}
.markdown-body .markdown-alert-caution .markdown-alert-title::before {{ content: "⊘"; margin-right: 8px; }}
.markdown-body .rc-mermaid-box {{
  border: 1px dashed var(--borderColor-default);
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 16px;
  background-color: var(--bgColor-muted);
}}
.markdown-body .rc-mermaid-label {{
  font-size: 12px;
  font-weight: 600;
  color: var(--fgColor-muted);
  margin-bottom: 8px;
}}
</style>
</head>
<body>
<div class="rc-page">
  <div class="rc-box">
    <div class="rc-box-header">
      <span>{html.escape(readme_name)}</span>
      <span class="rc-box-meta">{html.escape(t['label'])} · 896px</span>
    </div>
    <article class="markdown-body">
<!-- BEGIN README CONTENT -->
{body_html}
<!-- END README CONTENT -->
    </article>
  </div>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# HEADLESS BROWSER AUTO-DETECTION & SCREENSHOT CAPTURE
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


def capture_html_screenshot(
    browser: str,
    html_path: Path,
    png_path: Path,
    viewport_width: int = 1280,
    viewport_height: int = 1600,
    timeout_sec: int = 30,
) -> bool:
    """Capture a headless browser screenshot with an auto-cleaned temporary profile dir."""
    file_url = html_path.resolve().as_uri()
    png_abs = png_path.resolve()
    png_abs.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rc-preview-") as profile_dir:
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
                f"--window-size={viewport_width},{viewport_height}",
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


# ---------------------------------------------------------------------------
# ORCHESTRATION & CLI
# ---------------------------------------------------------------------------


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


def _read_markdown_text(path: Path) -> str:
    """Read Markdown safely across UTF-8, UTF-8-BOM, and UTF-16 LE/BE BOM while rejecting binary files."""
    raw = path.read_bytes()
    if not raw:
        return ""

    if raw.startswith(b"\xef\xbb\xbf"):
        if b"\x00" in raw:
            raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.")
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.") from exc

    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.")

    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.") from exc
        if (
            _has_control_garbage(text)
            or (len(text) < 2 and not text.isascii())
            or any(unicodedata.category(ch) in ("Cn", "Cs") for ch in text)
        ):
            raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.")
        return text

    if b"\x00" in raw:
        raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.")

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name} appears to be a binary or non-UTF-8 file.") from exc


def render_preview(
    readme_path: Path,
    out_dir: Path,
    themes: list[str],
    *,
    screenshot: bool = False,
    viewport_height: int = 1600,
    expand_details: bool = False,
    full_page: bool = False,
) -> dict[str, dict[str, Any]]:
    """Render standalone HTML (and optional PNG screenshots) for each requested theme."""
    themes = list(dict.fromkeys(t.strip().lower() for t in themes if t and t.strip()))
    if not themes:
        raise ValueError("--themes must specify at least one theme.")
    for theme in themes:
        if theme not in THEMES:
            raise ValueError(f"Unknown theme: {theme!r}. Valid themes: {', '.join(THEMES)}")
    if not readme_path.is_file():
        raise FileNotFoundError(f"README file not found: {readme_path}")

    markdown_text = _read_markdown_text(readme_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_vh = int(viewport_height)
    max_vh = 6000 if full_page else 3200
    vh = max(600, min(max_vh, raw_vh))
    if vh != raw_vh:
        print(
            f"Warning: clamping --viewport-height {raw_vh} to {vh} (valid range: 600..{max_vh}).",
            file=sys.stderr,
        )

    browser = find_browser() if screenshot else None
    if screenshot and not browser:
        raise RuntimeError(
            "Headless screenshot requested (--screenshot), but no Chrome/Edge/Chromium binary was found."
        )

    results: dict[str, dict[str, Any]] = {}
    for theme in themes:
        t_cfg = THEMES[theme]
        body_html = render_markdown_to_sanitized_html(
            markdown_text,
            readme_dir=readme_path.parent,
            out_dir=out_dir,
            emulate_media=t_cfg["media_emulation"],
        )
        if expand_details:
            body_html = re.sub(r"<details(?:\s+(?!open\b)[^>]*)?>", "<details open>", body_html, flags=re.IGNORECASE)
        full_html = build_primer_html(body_html, theme, readme_name=readme_path.name)
        html_out = out_dir / f"preview-{theme}.html"
        html_out.write_text(full_html, encoding="utf-8", newline="\n")

        entry: dict[str, Any] = {"html": html_out, "png": None}
        if screenshot and browser:
            png_out = out_dir / f"preview-{theme}.png"
            capture_vh = vh
            if full_page:
                est_h = 600 + len(markdown_text.splitlines()) * 24 + body_html.count("<img ") * 220
                capture_vh = max(vh, min(6000, est_h))
            ok = capture_html_screenshot(
                browser=browser,
                html_path=html_out,
                png_path=png_out,
                viewport_width=1280,
                viewport_height=capture_vh,
            )
            if not ok:
                raise RuntimeError(f"Headless browser failed to capture screenshot: {png_out}")
            entry["png"] = png_out
        results[theme] = entry

    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="preview_render.py",
        description="Render a README.md into GitHub Primer v8+ standalone HTML and optional headless screenshots.",
    )
    parser.add_argument("readme_path", help="Path to the README.md file to preview.")
    parser.add_argument(
        "--out-dir",
        default=".repo-craft-preview",
        help="Output directory for preview HTML/PNG files (default: .repo-craft-preview).",
    )
    parser.add_argument(
        "--themes",
        default="light,dark",
        help=f"Comma-separated themes to render (choices: {', '.join(THEMES)}; default: light,dark).",
    )
    parser.add_argument(
        "--screenshot",
        action="store_true",
        help="Capture PNG screenshots via auto-detected headless Edge/Chrome.",
    )
    parser.add_argument(
        "--viewport-height",
        type=int,
        default=1600,
        help="Screenshot viewport height in px, up to 3200 (default: 1600; up to 6000 with --full-page).",
    )
    parser.add_argument(
        "--expand-details",
        action="store_true",
        help="Force all <details> blocks open in the rendered preview so collapsed galleries are visible.",
    )
    parser.add_argument(
        "--full-page",
        action="store_true",
        help="Auto-expand capture viewport height (up to 6000px) to capture below-the-fold sections.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    themes = list(dict.fromkeys(t.strip().lower() for t in args.themes.split(",") if t.strip()))
    if not themes:
        print("Error: --themes must specify at least one theme.", file=sys.stderr)
        return 2

    try:
        results = render_preview(
            readme_path=Path(args.readme_path),
            out_dir=Path(args.out_dir),
            themes=themes,
            screenshot=args.screenshot,
            viewport_height=args.viewport_height,
            expand_details=args.expand_details,
            full_page=args.full_page,
        )
    except (ValueError, FileNotFoundError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    for theme, info in results.items():
        html_p: Path = info["html"]
        line = f"[{theme}] HTML: {html_p}"
        if info["png"] is not None:
            png_p: Path = info["png"]
            extra = f" ({png_p.stat().st_size / 1024:.1f} KB"
            if HAS_PIL:
                with Image.open(png_p) as im:
                    extra += f", {im.width}x{im.height}"
            extra += ")"
            line += f" | PNG: {png_p}{extra}"
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
