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
  <clipPath id="statsClip">
    <rect x="0.5" y="0.5" width="494" height="194" rx="12"/>
  </clipPath>
  <rect x="0.5" y="0.5" width="494" height="194" rx="12" fill="#09090B" stroke="#27272A"/>
  <rect x="0.5" y="0.5" width="494" height="3" fill="#FF5C00" clip-path="url(#statsClip)"/>
  <text x="24" y="34" fill="#FAFAFA" font-family="Segoe UI, Inter, sans-serif" font-size="16" font-weight="700">{USERNAME} · GitHub Statistics</text>
  <text x="24" y="54" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11">LIVE REPOSITORY &amp; CONTRIBUTION SNAPSHOT</text>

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
  <clipPath id="langsCardClip">
    <rect x="0.5" y="0.5" width="494" height="194" rx="12"/>
  </clipPath>
  <rect x="0.5" y="0.5" width="494" height="194" rx="12" fill="#09090B" stroke="#27272A"/>
  <rect x="0.5" y="0.5" width="494" height="3" fill="#FF5C00" clip-path="url(#langsCardClip)"/>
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


def render_header_banner_svg() -> str:
    return f"""<svg width="900" height="200" viewBox="0 0 900 200" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Vattem Srishanth — Full-Stack Developer and AI ML Enthusiast">
  <defs>
    <clipPath id="hdrClip">
      <rect x="0.5" y="0.5" width="899" height="199" rx="14"/>
    </clipPath>
    <linearGradient id="hdrGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#09090B"/>
      <stop offset="55%" stop-color="#141418"/>
      <stop offset="100%" stop-color="#271408"/>
    </linearGradient>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF5C00"/>
      <stop offset="50%" stop-color="#FB923C"/>
      <stop offset="100%" stop-color="#FF5C00" stop-opacity="0.25"/>
    </linearGradient>
    <radialGradient id="glowOrange" cx="85%" cy="20%" r="55%">
      <stop offset="0%" stop-color="#FF5C00" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#09090B" stop-opacity="0"/>
    </radialGradient>
    <pattern id="gridPattern" width="28" height="28" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="#27272A" opacity="0.65"/>
    </pattern>
  </defs>

  <g clip-path="url(#hdrClip)">
    <rect x="0" y="0" width="900" height="200" fill="url(#hdrGrad)"/>
    <rect x="0" y="0" width="900" height="200" fill="url(#gridPattern)"/>
    <rect x="0" y="0" width="900" height="200" fill="url(#glowOrange)"/>
    <rect x="0" y="0" width="900" height="3.5" fill="url(#accentBar)"/>
  </g>
  <rect x="0.5" y="0.5" width="899" height="199" rx="14" stroke="#27272A"/>

  <g transform="translate(450, 74)">
    <text x="0" y="0" text-anchor="middle" fill="#FAFAFA" font-family="Segoe UI, Inter, -apple-system, sans-serif" font-size="40" font-weight="800" letter-spacing="-0.8">Vattem Srishanth</text>
    <text x="0" y="34" text-anchor="middle" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="14" font-weight="600" letter-spacing="0.5">FULL-STACK DEVELOPER  ·  AI/ML ENTHUSIAST</text>
  </g>

  <g transform="translate(262, 134)">
    <rect x="0" y="0" width="112" height="26" rx="13" fill="#18181B" stroke="#27272A"/>
    <circle cx="15" cy="13" r="3.5" fill="#FF5C00"/>
    <text x="64" y="17" text-anchor="middle" fill="#E4E4E7" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="600">Web Apps</text>

    <rect x="124" y="0" width="126" height="26" rx="13" fill="#18181B" stroke="#27272A"/>
    <circle cx="139" cy="13" r="3.5" fill="#38BDF8"/>
    <text x="195" y="17" text-anchor="middle" fill="#E4E4E7" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="600">AI &amp; ML Models</text>

    <rect x="262" y="0" width="114" height="26" rx="13" fill="#18181B" stroke="#27272A"/>
    <circle cx="277" cy="13" r="3.5" fill="#10B981"/>
    <text x="326" y="17" text-anchor="middle" fill="#E4E4E7" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="600">Problem Solver</text>
  </g>
</svg>
"""


def render_footer_banner_svg() -> str:
    return """<svg width="900" height="56" viewBox="0 0 900 56" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Footer divider">
  <defs>
    <clipPath id="ftrClip">
      <rect x="0.5" y="0.5" width="899" height="55" rx="12"/>
    </clipPath>
    <linearGradient id="ftrGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#09090B"/>
      <stop offset="50%" stop-color="#18181B"/>
      <stop offset="100%" stop-color="#271408"/>
    </linearGradient>
    <linearGradient id="ftrLine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#27272A"/>
      <stop offset="50%" stop-color="#FF5C00"/>
      <stop offset="100%" stop-color="#27272A"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#ftrClip)">
    <rect x="0" y="0" width="900" height="56" fill="url(#ftrGrad)"/>
    <rect x="0" y="0" width="900" height="2" fill="url(#ftrLine)"/>
  </g>
  <rect x="0.5" y="0.5" width="899" height="55" rx="12" stroke="#27272A"/>
  <text x="450" y="33" text-anchor="middle" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="0.6">KEEP LEARNING  ·  KEEP BUILDING  ·  KEEP IMPROVING</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = collect_profile_data()
    (ASSETS_DIR / "header-banner.svg").write_text(render_header_banner_svg(), encoding="utf-8")
    (ASSETS_DIR / "footer-banner.svg").write_text(render_footer_banner_svg(), encoding="utf-8")
    (ASSETS_DIR / "github-stats.svg").write_text(render_stats_svg(data), encoding="utf-8")
    (ASSETS_DIR / "top-langs.svg").write_text(render_langs_svg(data), encoding="utf-8")
    print(f"Generated profile SVGs for {USERNAME}: {len(data['languages'])} languages")


if __name__ == "__main__":
    main()
