#!/usr/bin/env python3
"""Merge Group 1 (n=75) and Group 2 (n=73) empirical GitHub datasets into
combined_148_repos.json and print exact cross-category benchmark statistics."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G1_PATH = ROOT / "data" / "group1_cli_lib_ai.json"
G2_PATH = ROOT / "data" / "group2_app_plugin_hw.json"
OUT_PATH = ROOT / "data" / "combined_148_repos.json"

CAT_ORDER = ["cli", "library", "ai-agent", "app", "plugin", "hardware", "contrast-low"]


def pct(num: int, den: int) -> float:
    return round(100.0 * num / den, 1) if den else 0.0


def med(vals: list[int | float]) -> float:
    return round(float(statistics.median(vals)), 1) if vals else 0.0


def summarize(rows: list[dict], label: str) -> dict:
    n = len(rows)
    return {
        "group": label,
        "n": n,
        "median_stars": int(statistics.median([r["stars"] for r in rows])),
        "median_lines": med([r["readme_lines"] for r in rows]),
        "median_words": med([r["readme_words"] for r in rows]),
        "median_desc_chars": med([r["description_len"] for r in rows]),
        "median_topics": med([r["topics_count"] for r in rows]),
        "topics_ge1_pct": pct(sum(1 for r in rows if r["topics_count"] >= 1), n),
        "homepage_pct": pct(sum(1 for r in rows if bool(r.get("homepage"))), n),
        "license_pct": pct(sum(1 for r in rows if bool(r.get("license"))), n),
        "hero_centered_pct": pct(sum(1 for r in rows if r["hero_centered"]), n),
        "logo_banner_pct": pct(sum(1 for r in rows if r["has_logo_or_banner"]), n),
        "picture_theme_pct": pct(sum(1 for r in rows if r["has_dark_light_picture"]), n),
        "gh_fragment_pct": pct(sum(1 for r in rows if r["has_gh_theme_fragment"]), n),
        "any_theme_pct": pct(
            sum(1 for r in rows if r["has_dark_light_picture"] or r["has_gh_theme_fragment"]), n
        ),
        "median_badges": med([r["badge_count"] for r in rows]),
        "zero_badge_pct": pct(sum(1 for r in rows if r["badge_count"] == 0), n),
        "above_fold_visual_pct": pct(sum(1 for r in rows if r["above_fold_has_visual"]), n),
        "above_fold_code_pct": pct(sum(1 for r in rows if r["above_fold_has_code"]), n),
        "gif_or_video_pct": pct(
            sum(1 for r in rows if (r["gif_count"] > 0 or r["video_count"] > 0)), n
        ),
        "svg_pct": pct(sum(1 for r in rows if r["svg_count"] > 0), n),
        "mermaid_count": sum(1 for r in rows if r["mermaid_count"] > 0),
        "mermaid_pct": pct(sum(1 for r in rows if r["mermaid_count"] > 0), n),
        "details_pct": pct(sum(1 for r in rows if r["details_count"] > 0), n),
        "gh_alert_pct": pct(sum(1 for r in rows if r["gh_alert_count"] > 0), n),
        "table_pct": pct(sum(1 for r in rows if r["table_count"] > 0), n),
        "median_tables": med([r["table_count"] for r in rows]),
        "median_code_blocks": med([r["code_block_count"] for r in rows]),
        "toc_pct": pct(sum(1 for r in rows if r["has_toc"]), n),
        "bilingual_pct": pct(sum(1 for r in rows if r["has_bilingual_links"]), n),
        "external_docs_pct": pct(sum(1 for r in rows if r["has_external_docs_link"]), n),
        "install_section_pct": pct(sum(1 for r in rows if r["has_install_section"]), n),
        "comparison_pct": pct(sum(1 for r in rows if r["has_comparison_section"]), n),
        "nongoals_pct": pct(sum(1 for r in rows if r["has_nongoals_or_limitations"]), n),
        "slop_raw_pct": pct(sum(1 for r in rows if len(r["ai_slop_hits"]) > 0), n),
        "slop_2plus_pct": pct(sum(1 for r in rows if len(r["ai_slop_hits"]) >= 2), n),
    }


def main() -> None:
    g1 = json.loads(G1_PATH.read_text(encoding="utf-8"))
    g2 = json.loads(G2_PATH.read_text(encoding="utf-8"))
    assert list(g1[0].keys()) == list(g2[0].keys()), "Schema key mismatch between Group 1 and Group 2!"
    combined = g1 + g2
    OUT_PATH.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    by_cat: dict[str, list[dict]] = {c: [] for c in CAT_ORDER}
    for row in combined:
        by_cat[row["category"]].append(row)

    breakouts = [r for r in combined if r["category"] != "contrast-low"]
    low = by_cat["contrast-low"]

    summaries = [summarize(by_cat[c], c) for c in CAT_ORDER]
    summaries.append(summarize(breakouts, "ALL-BREAKOUT (n=132)"))
    print(json.dumps(summaries, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
