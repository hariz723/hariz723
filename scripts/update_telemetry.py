#!/usr/bin/env python3
"""Generate a modern 3D isometric GitHub Telemetry SVG dashboard."""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER") or "hariz723"


def fetch_json(url: str, token: str | None = None) -> dict | list:
    headers = {"User-Agent": f"{USERNAME}-telemetry", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions(username: str) -> list[tuple[datetime.date, int]]:
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": f"{username}-telemetry"})
    raw = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
    cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', raw)
    if not cells:
        flipped = re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', raw)
        cells = [(d, l) for l, d in flipped]
    parsed = [(datetime.date.fromisoformat(d), int(lvl)) for d, lvl in cells]
    parsed.sort(key=lambda x: x[0])
    return parsed


def compute_streaks(cells: list[tuple[datetime.date, int]]) -> tuple[int, int]:
    longest = 0
    run = 0
    for _, lvl in cells:
        if lvl > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    current = 0
    # Allow today to be 0 if yesterday was active
    idx = len(cells) - 1
    if idx >= 0 and cells[idx][1] == 0:
        idx -= 1
    while idx >= 0 and cells[idx][1] > 0:
        current += 1
        idx -= 1
    return longest, current


def draw_iso_pillar(
    cx: float,
    base_y: float,
    half_w: float,
    depth_y: float,
    height: float,
    top_col: str,
    left_col: str,
    right_col: str,
    pulse_delay: float | None = None,
) -> str:
    """Return SVG markup for a 3D isometric prism pillar rising from (cx, base_y)."""
    h = max(6.0, height)
    # Bottom diamond points
    b_top = (cx, base_y - depth_y)
    b_right = (cx + half_w, base_y)
    b_bot = (cx, base_y + depth_y)
    b_left = (cx - half_w, base_y)

    # Top diamond points shifted up by h
    t_top = (cx, base_y - depth_y - h)
    t_right = (cx + half_w, base_y - h)
    t_bot = (cx, base_y + depth_y - h)
    t_left = (cx - half_w, base_y - h)

    def pts(ps: list[tuple[float, float]]) -> str:
        return " ".join(f"{round(x, 1)},{round(y, 1)}" for x, y in ps)

    left_face = pts([t_left, t_bot, b_bot, b_left])
    right_face = pts([t_bot, t_right, b_right, b_bot])
    top_face = pts([t_top, t_right, t_bot, t_left])

    top_tag = f'<polygon points="{top_face}" fill="{top_col}"/>'
    if pulse_delay is not None:
        top_tag = (
            f'<polygon points="{top_face}" fill="{top_col}">'
            f'<animate attributeName="opacity" values="1;0.65;1" dur="3.2s" begin="{pulse_delay}s" repeatCount="indefinite"/>'
            f"</polygon>"
        )

    return (
        f'  <g>\n'
        f'    <polygon points="{left_face}" fill="{left_col}"/>\n'
        f'    <polygon points="{right_face}" fill="{right_col}"/>\n'
        f'    {top_tag}\n'
        f'  </g>'
    )


def render_telemetry_svg(
    username: str,
    public_repos: int,
    followers: int,
    active_days: int,
    longest_streak: int,
    current_streak: int,
    lang_counts: list[tuple[str, int]],
    monthly_bars: list[tuple[str, int]],
    weekday_bars: list[tuple[str, int]],
) -> str:
    W, H = 900, 470
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d UTC")

    parts = [f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="telBg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="25%" cy="65%" r="45%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="75%" cy="65%" r="45%">
      <stop offset="0%" stop-color="#818CF8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="topAccent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#818CF8"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
  </defs>

  <!-- Main Obsidian Frame -->
  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="16" fill="url(#telBg)" stroke="#30363D" stroke-width="1.5"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#glowLeft)"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#glowRight)"/>

  <!-- Header -->
  <circle cx="28" cy="30" r="4.5" fill="#38BDF8">
    <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <text x="42" y="34" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1.1">{html.escape(username)} // 3D GITHUB TELEMETRY</text>
  <text x="{W-26}" y="34" text-anchor="end" fill="#7D8590" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">SYNCED {now_str}</text>
  <line x1="24" y1="50" x2="{W-24}" y2="50" stroke="#21262D" stroke-width="1"/>
''']

    # Top 4 3D KPI Cards
    kpis = [
        ("REPOSITORIES", str(public_repos), "Public Builds", "#38BDF8"),
        ("ACTIVE DAYS", f"{active_days}", "Last 366 Days", "#34D399"),
        ("BEST STREAK", f"{longest_streak}d", f"Current: {current_streak}d", "#818CF8"),
        ("FOLLOWERS", str(followers), "GitHub Network", "#F472B6"),
    ]
    card_w = 198
    gap = 18
    start_x = 27
    for idx, (label, val, sub, col) in enumerate(kpis):
        x = start_x + idx * (card_w + gap)
        y = 66
        # 3D extruded bevel shadow beneath & right
        parts.append(f'  <rect x="{x+5}" y="{y+6}" width="{card_w}" height="78" rx="12" fill="#070A0F" stroke="#1E293B" stroke-width="1"/>')
        parts.append(f'  <rect x="{x}" y="{y}" width="{card_w}" height="78" rx="12" fill="#161B22" stroke="#30363D" stroke-width="1.2"/>')
        parts.append(f'  <rect x="{x+1}" y="{y+1}" width="{card_w-2}" height="3" rx="1.5" fill="{col}" opacity="0.85"/>')
        parts.append(f'  <text x="{x+16}" y="{y+24}" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700" letter-spacing="0.8">{label}</text>')
        parts.append(f'  <text x="{x+16}" y="{y+53}" fill="#E6EDF3" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="24" font-weight="800">{val}</text>')
        parts.append(f'  <text x="{x+card_w-14}" y="{y+51}" text-anchor="end" fill="{col}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700">{sub}</text>')

    # Left 3D Panel: 3D Language Skyline
    lx, ly, lw, lh = 27, 166, 408, 276
    parts.append(f'  <rect x="{lx+6}" y="{ly+6}" width="{lw}" height="{lh}" rx="14" fill="#070A0F" stroke="#1E293B" stroke-width="1"/>')
    parts.append(f'  <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="14" fill="#11161E" stroke="#30363D" stroke-width="1.2"/>')
    parts.append(f'  <text x="{lx+20}" y="{ly+28}" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="0.8">3D LANGUAGE SKYLINE</text>')
    parts.append(f'  <text x="{lx+lw-20}" y="{ly+28}" text-anchor="end" fill="#7D8590" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">BY REPOS</text>')
    parts.append(f'  <line x1="{lx+18}" y1="{ly+40}" x2="{lx+lw-18}" y2="{ly+40}" stroke="#21262D" stroke-width="1"/>')

    # Floor isometric grid lines inside language skyline
    floor_y = ly + 216
    parts.append(f'  <line x1="{lx+24}" y1="{floor_y+12}" x2="{lx+lw-24}" y2="{floor_y+12}" stroke="#1F2937" stroke-width="1" stroke-dasharray="3 3"/>')

    lang_palettes = [
        ("#38BDF8", "#0EA5E9", "#0369A1"),  # Cyan (Python)
        ("#FBBF24", "#D97706", "#92400E"),  # Amber (JS)
        ("#34D399", "#10B981", "#047857"),  # Emerald
        ("#818CF8", "#6366F1", "#4338CA"),  # Indigo
        ("#F472B6", "#EC4899", "#9D174D"),  # Pink
    ]
    total_lang_repos = max(1, sum(c for _, c in lang_counts))
    max_lang = max(1, max((c for _, c in lang_counts), default=1))
    top_langs = lang_counts[:5]
    col_spacing = 72
    bar_start_x = lx + 60

    for i, (lang, cnt) in enumerate(top_langs):
        cx = bar_start_x + i * col_spacing
        # Scale height cleanly (use sqrt so smaller languages remain visibly 3D)
        norm = (cnt / max_lang) ** 0.58
        bh = 24 + norm * 116
        top_c, left_c, right_c = lang_palettes[i % len(lang_palettes)]
        parts.append(draw_iso_pillar(cx, floor_y, 20, 9, bh, top_c, left_c, right_c, pulse_delay=round(i * 0.4, 1)))
        pct = round(100 * cnt / total_lang_repos)
        short_name = "Jupyter" if lang.startswith("Jupyter") else ("TS" if lang == "TypeScript" else ("JS" if lang == "JavaScript" else lang[:8]))
        parts.append(f'  <text x="{cx}" y="{round(floor_y - bh - 16, 1)}" text-anchor="middle" fill="{top_c}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">{cnt} ({pct}%)</text>')
        parts.append(f'  <text x="{cx}" y="{floor_y + 28}" text-anchor="middle" fill="#C9D1D9" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" font-weight="700">{html.escape(short_name)}</text>')

    # Right 3D Panel: 3D Monthly Activity Terrain + Weekday Cadence
    rx, ry, rw, rh = 455, 166, 418, 276
    parts.append(f'  <rect x="{rx+6}" y="{ry+6}" width="{rw}" height="{rh}" rx="14" fill="#070A0F" stroke="#1E293B" stroke-width="1"/>')
    parts.append(f'  <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="14" fill="#11161E" stroke="#30363D" stroke-width="1.2"/>')
    parts.append(f'  <text x="{rx+20}" y="{ry+28}" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="0.8">3D ACTIVITY TERRAIN (12M)</text>')
    parts.append(f'  <text x="{rx+rw-20}" y="{ry+28}" text-anchor="end" fill="#7D8590" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">COMMIT INTENSITY</text>')
    parts.append(f'  <line x1="{rx+18}" y1="{ry+40}" x2="{rx+rw-18}" y2="{ry+40}" stroke="#21262D" stroke-width="1"/>')

    m_floor_y = ry + 188
    parts.append(f'  <line x1="{rx+22}" y1="{m_floor_y+8}" x2="{rx+rw-22}" y2="{m_floor_y+8}" stroke="#1F2937" stroke-width="1" stroke-dasharray="3 3"/>')
    max_m = max(1, max((v for _, v in monthly_bars), default=1))
    m_start_x = rx + 38
    m_step = 31
    for i, (m_label, val) in enumerate(monthly_bars):
        cx = m_start_x + i * m_step
        bh = 10 + (val / max_m) * 102 if val > 0 else 6
        if val >= max_m * 0.65 and val > 0:
            tc, lc, rc = "#34D399", "#10B981", "#047857"
            delay = round(i * 0.22, 2)
        elif val > 0:
            tc, lc, rc = "#38BDF8", "#0EA5E9", "#0369A1"
            delay = None
        else:
            tc, lc, rc = "#1E293B", "#161B22", "#0F172A"
            delay = None
        parts.append(draw_iso_pillar(cx, m_floor_y, 10, 4.5, bh, tc, lc, rc, pulse_delay=delay))
        parts.append(f'  <text x="{cx}" y="{m_floor_y + 20}" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.8">{m_label}</text>')

    # Bottom Weekday Cadence inside right panel
    wy = ry + 230
    parts.append(f'  <line x1="{rx+18}" y1="{wy-10}" x2="{rx+rw-18}" y2="{wy-10}" stroke="#21262D" stroke-width="1"/>')
    parts.append(f'  <text x="{rx+20}" y="{wy+12}" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" font-weight="700">CADENCE</text>')
    max_w = max(1, max((v for _, v in weekday_bars), default=1))
    for i, (w_lbl, w_val) in enumerate(weekday_bars):
        wx = rx + 96 + i * 44
        ratio = w_val / max_w if max_w > 0 else 0
        fill_c = "#34D399" if ratio > 0.65 else ("#38BDF8" if ratio > 0.25 else "#334155")
        parts.append(f'  <rect x="{wx}" y="{wy-1}" width="36" height="18" rx="5" fill="#161B22" stroke="#30363D" stroke-width="0.9"/>')
        parts.append(f'  <circle cx="{wx+9}" cy="{wy+8}" r="3" fill="{fill_c}"/>')
        parts.append(f'  <text x="{wx+23}" y="{wy+11.5}" text-anchor="middle" fill="#C9D1D9" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9">{w_lbl}</text>')

    # Bottom accent glow strip
    parts.append(f'  <rect x="27" y="{H-14}" width="{W-54}" height="3" rx="1.5" fill="url(#topAccent)" opacity="0.65"/>')
    parts.append('</svg>')
    svg = "\n".join(parts)
    ET.fromstring(svg)
    return svg


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or None
    user = fetch_json(f"https://api.github.com/users/{USERNAME}", token)
    repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100", token)
    cells = fetch_contributions(USERNAME)

    lang_counter = Counter(r["language"] for r in repos if r.get("language"))
    lang_counts = lang_counter.most_common()

    active_days = sum(1 for _, lvl in cells if lvl > 0)
    longest_streak, current_streak = compute_streaks(cells)

    # Monthly activity over last 12 months
    month_totals: dict[str, int] = defaultdict(int)
    for dt, lvl in cells:
        month_totals[dt.strftime("%Y-%m")] += lvl
    sorted_months = sorted(month_totals.keys())[-12:]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_bars = [(month_names[int(m.split("-")[1]) - 1], month_totals[m]) for m in sorted_months]

    # Weekday cadence Mon..Sun
    wd_names = ["M", "T", "W", "T", "F", "S", "S"]
    wd_totals = [0] * 7
    for dt, lvl in cells:
        wd_totals[dt.weekday()] += lvl
    weekday_bars = list(zip(wd_names, wd_totals))

    svg = render_telemetry_svg(
        username=USERNAME,
        public_repos=int(user["public_repos"]),
        followers=int(user["followers"]),
        active_days=active_days,
        longest_streak=longest_streak,
        current_streak=current_streak,
        lang_counts=lang_counts,
        monthly_bars=monthly_bars,
        weekday_bars=weekday_bars,
    )

    out_path = Path(args.root) / "assets" / "telemetry-3d.svg"
    out_path.write_text(svg, encoding="utf-8")
    print("Wrote:", out_path, "bytes:", len(svg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
