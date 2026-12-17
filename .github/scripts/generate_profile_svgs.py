#!/usr/bin/env python3
"""Generate reliable repository-hosted SVG cards for VattemSrishanth's GitHub profile."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime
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


def _fetch_text(url: str, accept: str = "*/*") -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (profile-stats-generator)",
        "Accept": accept,
    }
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    last_err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            last_err = exc
    raise last_err


def api_get(url: str) -> object:
    return json.loads(_fetch_text(url, accept="application/vnd.github+json"))


HEATMAP_COLORS = {
    0: "#18181B",
    1: "#431407",
    2: "#9A3412",
    3: "#EA580C",
    4: "#FB923C",
}


def _fmt_short_date(iso_date: str) -> str:
    try:
        return datetime.strptime(iso_date, "%Y-%m-%d").strftime("%b %d").replace(" 0", " ")
    except Exception:
        return iso_date


def fetch_calendar_metrics() -> dict:
    """Parse real daily contribution calendar data directly from GitHub."""
    html = _fetch_text(f"https://github.com/users/{USERNAME}/contributions")

    raw_days = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
    # Deduplicate by date keeping latest parsed level, then sort chronologically
    day_map: dict[str, int] = {}
    for d, lvl in raw_days:
        day_map[d] = int(lvl)
    sorted_days = sorted(day_map.items(), key=lambda x: x[0])

    h2_match = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", html)
    yearly_total = h2_match.group(1) if h2_match else str(sum(1 for _, l in sorted_days if l > 0))

    active_days = sum(1 for _, lvl in sorted_days if lvl > 0)
    best, cur, bstart, bend, cstart = 0, 0, "", "", ""
    for d, lvl in sorted_days:
        if lvl > 0:
            if cur == 0:
                cstart = d
            cur += 1
            if cur > best:
                best, bstart, bend = cur, cstart, d
        else:
            cur = 0

    longest_range = f"{_fmt_short_date(bstart)} - {_fmt_short_date(bend)}" if bstart and bend else "Rolling 12m"
    return {
        "calendar_days": sorted_days,
        "yearly_total": yearly_total,
        "active_days": active_days,
        "longest_streak": str(best),
        "longest_range": longest_range,
    }


def fetch_contribution_summary() -> dict:
    """Combine live GitHub calendar metrics with all-time streak-stats summary."""
    cal = {
        "calendar_days": [],
        "yearly_total": "760+",
        "active_days": 0,
        "longest_streak": "65",
        "longest_range": "Oct 10 - Dec 13",
    }
    try:
        cal = fetch_calendar_metrics()
    except Exception:
        pass

    total_val = cal["yearly_total"]
    total_range = "Past 12 months"
    longest_val = cal["longest_streak"]
    longest_range = cal["longest_range"]

    try:
        req = urllib.request.Request(
            f"https://streak-stats.demolab.com?user={USERNAME}",
            headers={"User-Agent": "profile-stats-generator"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            svg = resp.read().decode("utf-8", errors="ignore")
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", svg))
        total_match = re.search(
            r"([\d,]+)\s+Total Contributions\s+([A-Za-z]+\s+\d{1,2}(?:,\s*\d{4})?\s*-\s*(?:Present|[A-Za-z]+\s+\d{1,2}(?:,\s*\d{4})?))",
            plain,
        )
        if total_match:
            total_val = total_match.group(1)
            total_range = total_match.group(2)
        longest_match = re.search(
            r"(\d+)\s+Longest Streak\s+([A-Za-z]+\s+\d{1,2}(?:,\s*\d{4})?\s*-\s*[A-Za-z]+\s+\d{1,2}(?:,\s*\d{4})?)",
            plain,
        )
        if longest_match:
            longest_val = longest_match.group(1)
            longest_range = longest_match.group(2)
    except Exception:
        pass

    return {
        "total_contributions": total_val,
        "total_range": total_range,
        "longest_streak": longest_val,
        "longest_range": longest_range,
        "active_days": cal["active_days"],
        "calendar_days": cal["calendar_days"],
    }


def _load_existing_repo_fallback() -> dict:
    """Reuse existing SVG repository/language figures when unauthenticated API rate limits apply locally."""
    fallback = {
        "name": USERNAME,
        "public_repos": 7,
        "own_repos": 6,
        "followers": 3,
        "total_stars": 0,
        "total_forks": 0,
        "languages": [
            ("JavaScript", 1, 54.4),
            ("Java", 1, 31.9),
            ("TypeScript", 1, 5.8),
            ("Python", 1, 5.3),
            ("CSS", 1, 1.7),
            ("Jupyter Notebook", 1, 0.5),
        ],
    }
    stats_path = ASSETS_DIR / "github-stats.svg"
    if stats_path.exists():
        text = stats_path.read_text(encoding="utf-8", errors="ignore")
        repo_m = re.search(r">(\d+)\s+\((\d+)\s+original\)</text>", text)
        if repo_m:
            fallback["public_repos"] = int(repo_m.group(1))
            fallback["own_repos"] = int(repo_m.group(2))
        sf_m = re.search(r">(\d+)\s+stars\s+·\s+(\d+)\s+followers</text>", text)
        if sf_m:
            fallback["total_stars"] = int(sf_m.group(1))
            fallback["followers"] = int(sf_m.group(2))
    langs_path = ASSETS_DIR / "top-langs.svg"
    if langs_path.exists():
        text = langs_path.read_text(encoding="utf-8", errors="ignore")
        pairs = re.findall(r'font-size="12">([^<]+)</text><text[^>]+>([\d.]+)%</text>', text)
        if pairs:
            fallback["languages"] = [(name, 1, float(pct)) for name, pct in pairs[:6]]
    return fallback


def collect_profile_data() -> dict:
    contribs = fetch_contribution_summary()

    try:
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

        sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
        total_bytes = sum(v for _, v in sorted_langs) or 1
        repo_meta = {
            "name": user.get("name") or USERNAME,
            "public_repos": int(user.get("public_repos", len(repos))),
            "own_repos": own_repos,
            "followers": int(user.get("followers", 0)),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "languages": [(k, v, round((v / total_bytes) * 100, 1)) for k, v in sorted_langs[:6]],
        }
    except Exception:
        repo_meta = _load_existing_repo_fallback()

    return {
        **repo_meta,
        "total_contributions": contribs["total_contributions"],
        "total_range": contribs["total_range"],
        "longest_streak": contribs["longest_streak"],
        "longest_range": contribs["longest_range"],
        "active_days": contribs["active_days"],
        "calendar_days": contribs["calendar_days"],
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
    <text x="155" y="12" fill="#FF5C00" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["total_contributions"]}</text>

    <text x="0" y="38" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Public Repositories</text>
    <text x="155" y="38" fill="#FAFAFA" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["public_repos"]} ({data["own_repos"]} original)</text>

    <text x="0" y="64" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Primary Language</text>
    <text x="155" y="64" fill="#10B981" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{top_lang}</text>

    <text x="0" y="90" fill="#A1A1AA" font-family="Segoe UI, Inter, sans-serif" font-size="12">Stars · Followers</text>
    <text x="155" y="90" fill="#FAFAFA" font-family="ui-monospace, Consolas, monospace" font-size="13" font-weight="700">{data["total_stars"]} stars · {data["followers"]} followers</text>
  </g>

  <g transform="translate(362, 86)">
    <rect x="0" y="0" width="108" height="88" rx="10" fill="#121215" stroke="#27272A"/>
    <text x="54" y="28" text-anchor="middle" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10">BEST STREAK</text>
    <text x="54" y="54" text-anchor="middle" fill="#FB923C" font-family="Segoe UI, Inter, sans-serif" font-size="20" font-weight="800">{data["longest_streak"]}</text>
    <text x="54" y="72" text-anchor="middle" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="11">days longest</text>
  </g>
</svg>
"""


def render_contributions_bento_svg(data: dict) -> str:
    days = data.get("calendar_days", [])
    # Align the trailing 36 week-columns (Sun..Sat) cleanly from the real GitHub calendar
    cols = []
    if days:
        parsed = []
        for iso_str, lvl in days:
            try:
                parsed.append((datetime.strptime(iso_str, "%Y-%m-%d"), lvl))
            except Exception:
                continue
        if parsed:
            last_dt = parsed[-1][0]
            last_sun_offset = (last_dt.weekday() + 1) % 7  # Sun=0..Sat=6
            total_slots = 36 * 7
            visible = parsed[-(35 * 7 + last_sun_offset + 1):]
            day_lookup = {dt.strftime("%Y-%m-%d"): lvl for dt, lvl in visible}
            first_dt = visible[0][0]
            start_pad = (first_dt.weekday() + 1) % 7
            grid_cells = []
            for idx in range(total_slots):
                col = idx // 7
                row = idx % 7
                # Compute date relative to first_dt minus start_pad
                from datetime import timedelta
                cell_dt = first_dt + timedelta(days=idx - start_pad)
                cell_iso = cell_dt.strftime("%Y-%m-%d")
                if cell_dt <= last_dt and cell_iso in day_lookup:
                    lvl = day_lookup[cell_iso]
                    color = HEATMAP_COLORS.get(lvl, "#18181B")
                    cx = 24 + col * 10
                    cy = 30 + row * 10
                    grid_cells.append(f'<rect x="{cx}" y="{cy}" width="7" height="7" rx="1.5" fill="{color}"/>')
            cols = grid_cells

    heatmap_rects = "".join(cols)
    active_days_val = data.get("active_days") or 0

    return f"""<svg width="990" height="204" viewBox="0 0 990 204" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Contribution Highlights for {USERNAME}">
  <defs>
    <clipPath id="bentoClip">
      <rect x="0.5" y="0.5" width="989" height="203" rx="12"/>
    </clipPath>
    <linearGradient id="bentoAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF5C00"/>
      <stop offset="55%" stop-color="#FB923C"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
  </defs>

  <rect x="0.5" y="0.5" width="989" height="203" rx="12" fill="#09090B" stroke="#27272A"/>
  <rect x="0.5" y="0.5" width="989" height="3" fill="url(#bentoAccent)" clip-path="url(#bentoClip)"/>

  <text x="24" y="34" fill="#FAFAFA" font-family="Segoe UI, Inter, sans-serif" font-size="16" font-weight="700">Contribution Activity &amp; Milestones</text>
  <text x="24" y="53" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="11">GITHUB OUTPUT SNAPSHOT  ·  ALL-TIME VOLUME &amp; ROLLING HEATMAP</text>

  <g transform="translate(804, 21)">
    <rect x="0" y="0" width="162" height="26" rx="13" fill="#18181B" stroke="#27272A"/>
    <circle cx="15" cy="13" r="3.5" fill="#10B981"/>
    <text x="90" y="17" text-anchor="middle" fill="#E4E4E7" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="600">VERIFIED TELEMETRY</text>
  </g>

  <line x1="24" y1="67" x2="966" y2="67" stroke="#27272A"/>

  <!-- Tile 1: Total Contributions -->
  <g transform="translate(24, 82)">
    <rect x="0" y="0" width="164" height="102" rx="10" fill="#121215" stroke="#27272A"/>
    <rect x="16" y="14" width="32" height="3" rx="1.5" fill="#FF5C00"/>
    <text x="16" y="34" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="600">CONTRIBUTIONS</text>
    <text x="16" y="66" fill="#FAFAFA" font-family="Segoe UI, Inter, sans-serif" font-size="26" font-weight="800">{data["total_contributions"]}</text>
    <text x="16" y="86" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="11">{data["total_range"]}</text>
  </g>

  <!-- Tile 2: Active Coding Days -->
  <g transform="translate(202, 82)">
    <rect x="0" y="0" width="164" height="102" rx="10" fill="#121215" stroke="#27272A"/>
    <rect x="16" y="14" width="32" height="3" rx="1.5" fill="#10B981"/>
    <text x="16" y="34" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="600">ACTIVE DAYS (1Y)</text>
    <text x="16" y="66" fill="#10B981" font-family="Segoe UI, Inter, sans-serif" font-size="26" font-weight="800">{active_days_val}</text>
    <text x="16" y="86" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="11">days with commits</text>
  </g>

  <!-- Tile 3: Longest Streak -->
  <g transform="translate(380, 82)">
    <rect x="0" y="0" width="164" height="102" rx="10" fill="#121215" stroke="#27272A"/>
    <rect x="16" y="14" width="32" height="3" rx="1.5" fill="#FB923C"/>
    <text x="16" y="34" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="600">LONGEST STREAK</text>
    <text x="16" y="66" fill="#FB923C" font-family="Segoe UI, Inter, sans-serif" font-size="26" font-weight="800">{data["longest_streak"]}d</text>
    <text x="16" y="86" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="11">{data["longest_range"]}</text>
  </g>

  <!-- Right Panel: 36-Week Live Activity Matrix -->
  <g transform="translate(560, 82)">
    <rect x="0" y="0" width="406" height="102" rx="10" fill="#121215" stroke="#27272A"/>
    <text x="24" y="20" fill="#A1A1AA" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="600">RECENT 36-WEEK CADENCE</text>
    <g transform="translate(278, 12)">
      <text x="0" y="7" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="9.5">Less</text>
      <rect x="26" y="0" width="7" height="7" rx="1.5" fill="#18181B"/>
      <rect x="36" y="0" width="7" height="7" rx="1.5" fill="#431407"/>
      <rect x="46" y="0" width="7" height="7" rx="1.5" fill="#9A3412"/>
      <rect x="56" y="0" width="7" height="7" rx="1.5" fill="#EA580C"/>
      <rect x="66" y="0" width="7" height="7" rx="1.5" fill="#FB923C"/>
      <text x="79" y="7" fill="#71717A" font-family="Segoe UI, Inter, sans-serif" font-size="9.5">More</text>
    </g>
    {heatmap_rects}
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
    (ASSETS_DIR / "contribution-highlights.svg").write_text(render_contributions_bento_svg(data), encoding="utf-8")
    print(f"Generated profile SVGs for {USERNAME}: {len(data['languages'])} languages, {data['total_contributions']} contributions")


if __name__ == "__main__":
    main()
