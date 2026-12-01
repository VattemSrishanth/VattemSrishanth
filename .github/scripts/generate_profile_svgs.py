#!/usr/bin/env python3
"""Generate reliable repository-hosted SVG cards for VattemSrishanth's GitHub profile."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "VattemSrishanth")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"

LANG_COLORS = {
    "JavaScript": "#f7df1e",
    "Java": "#ff5c00",
    "TypeScript": "#38bdf8",
    "Python": "#10b981",
    "CSS": "#a78bfa",
    "Jupyter Notebook": "#fb923c",
    "HTML": "#f97316",
    "Dockerfile": "#06b6d4",
    "Shell": "#94a3b8",
}


def api_get(url: str) -> object:
    headers = {
        "User-Agent": "profile-stats-generator",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_streak_contributions() -> tuple[str, str]:
    """Fetch total contributions & current streak from streak-stats SVG text if reachable."""
    try:
        req = urllib.request.Request(
            f"https://streak-stats.demolab.com?user={USERNAME}",
            headers={"User-Agent": "profile-stats-generator"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            svg = resp.read().decode("utf-8", errors="ignore")
        plain = re.sub(r"<[^>]+>", " ", svg)
        plain = re.sub(r"\s+", " ", plain)
        total_match = re.search(r"([\d,]+)\s+Total Contributions", plain)
        streak_match = re.search(
            r"Current Streak\s+.*?-\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d+(?:,\s*\d+)?\s+(\d+)",
            plain,
        )
        if not streak_match:
            streak_match = re.search(r"(\d+)\s+\d+\s+Longest Streak", plain)
        streak_val = streak_match.group(1) if streak_match else "Active"
        total_val = total_match.group(1) if total_match else "550+"
        return total_val, f"{streak_val} days"
    except Exception:
        return "550+", "Active"


def collect_profile_data() -> dict:
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")

    total_stars = 0
    total_forks = 0
    own_repos = 0
    lang_bytes: dict[str, int] = {}

    for repo in repos:
        total_stars += int(repo.get("stargazers_count", 0))
        total_forks += int(repo.get("forks_count", 0))
        if not repo.get("fork"):
            own_repos += 1
            langs = api_get(repo["languages_url"])
            for lang, size in langs.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(size)

    total_contribs, streak = fetch_streak_contributions()

    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    total_bytes = sum(v for _, v in sorted_langs) or 1

    return {
        "name": user.get("name") or USERNAME,
        "public_repos": int(user.get("public_repos", len(repos))),
        "own_repos": own_repos,
        "followers": int(user.get("followers", 0)),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "total_contributions": total_contribs,
        "streak": streak,
        "languages": [(k, v, round((v / total_bytes) * 100, 1)) for k, v in sorted_langs[:6]],
    }


def render_stats_svg(data: dict) -> str:
    top_lang = data["languages"][0][0] if data["languages"] else "JavaScript"
    return f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Overview Stats for {USERNAME}">
  <rect x="0.5" y="0.5" width="494" height="194" rx="12" fill="#09090B" stroke="#27272A"/>
  <rect x="0.5" y="0.5" width="494" height="3" rx="1.5" fill="#FF5C00"/>
  <text x="24" y="34" fill="#FAFAFA" font-family="Segoe UI, Inter, sans-serif" font-size="16" font-weight="700">{USERNAME} · Engineering Telemetry</text>
  <text x="24" y="54" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11">LIVE PUBLIC REPOSITORY &amp; CONTRIBUTION SNAPSHOT</text>

  <line x1="24" y1="68" x2="471" y2="68" stroke="#27272A"/>

  <g transform="translate(24, 86)">
    <text x="0" y="12" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Total Contributions</text>
    <text x="195" y="12" fill="#FF5C00" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["total_contributions"]}</text>

    <text x="0" y="38" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Public Repositories</text>
    <text x="195" y="38" fill="#FAFAFA" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["public_repos"]} ({data["own_repos"]} original)</text>

    <text x="0" y="64" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Primary Language</text>
    <text x="195" y="64" fill="#10B981" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{top_lang}</text>

    <text x="0" y="90" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Stars · Followers</text>
    <text x="195" y="90" fill="#FAFAFA" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["total_stars"]} stars · {data["followers"]} followers</text>
  </g>

  <g transform="translate(362, 86)">
    <rect x="0" y="0" width="108" height="88" rx="10" fill="#121215" stroke="#27272A"/>
    <text x="54" y="28" text-anchor="middle" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10">STREAK</text>
    <text x="54" y="54" text-anchor="middle" fill="#FB923C" font-family="Segoe UI, Inter, sans-serif" font-size="20" font-weight="800">{data["streak"].split()[0]}</text>
    <text x="54" y="72" text-anchor="middle" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="11">days active</text>
  </g>
</svg>
"""


def render_langs_svg(data: dict) -> str:
    langs = data["languages"]
    bar_width = 447
    offset = 0.0
    bar_segments = []
    legend_items = []

    for idx, (lang, _, pct) in enumerate(langs):
        color = LANG_COLORS.get(lang, "#fb923c")
        seg_w = max(4.0, (pct / 100.0) * bar_width)
        if idx == len(langs) - 1:
            seg_w = max(2.0, bar_width - offset)
        bar_segments.append(
            f'<rect x="{24 + offset:.1f}" y="78" width="{seg_w:.1f}" height="10" fill="{color}"/>'
        )
        offset += seg_w

        col = idx % 2
        row = idx // 2
        lx = 24 + col * 230
        ly = 114 + row * 26
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#E4E4E7" font-family="Segoe UI, Inter, sans-serif" font-size="12">{lang}</text>'
            f'<text x="{lx + 168}" y="{ly}" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11">{pct:.1f}%</text>'
        )

    return f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Top Languages for {USERNAME}">
  <rect x="0.5" y="0.5" width="494" height="194" rx="12" fill="#09090B" stroke="#27272A"/>
  <rect x="0.5" y="0.5" width="494" height="3" rx="1.5" fill="#FF5C00"/>
  <text x="24" y="34" fill="#FAFAFA" font-family="Segoe UI, Inter, sans-serif" font-size="16" font-weight="700">Most Used Languages</text>
  <text x="24" y="54" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11">COMPUTED ACROSS ORIGINAL PUBLIC REPOSITORIES</text>

  <clipPath id="langBarClip">
    <rect x="24" y="78" width="{bar_width}" height="10" rx="5"/>
  </clipPath>
  <g clip-path="url(#langBarClip)">
    {"".join(bar_segments)}
  </g>

  {"".join(legend_items)}
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = collect_profile_data()
    (ASSETS_DIR / "github-stats.svg").write_text(render_stats_svg(data), encoding="utf-8")
    (ASSETS_DIR / "top-langs.svg").write_text(render_langs_svg(data), encoding="utf-8")
    print(f"Generated profile SVGs for {USERNAME}: {len(data['languages'])} languages")


if __name__ == "__main__":
    main()
