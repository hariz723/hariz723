#!/usr/bin/env python3
"""Interactive 3D Community Poll engine & SVG renderer for GitHub Profile README."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_SLUG = "hariz723/hariz723"


def process_vote(state: dict, command: str, voter: str) -> tuple[dict, str]:
    m = re.fullmatch(r"poll:vote:([1-4])", command.strip().lower())
    if not m:
        return state, f"⚠️ Unrecognized poll command `{command}`. Expected `poll:vote:1`..`poll:vote:4`."

    choice = m.group(1)
    voters: dict[str, str] = state.setdefault("voters", {})
    prev = voters.get(voter)

    if prev == choice:
        chosen_lbl = next(o["label"] for o in state["options"] if o["id"] == choice)
        return state, f"🗳️ @{voter}, your vote for **{chosen_lbl}** is already counted! Thanks for voting!"

    if prev is not None:
        for opt in state["options"]:
            if opt["id"] == prev and opt["votes"] > 0:
                opt["votes"] -= 1

    for opt in state["options"]:
        if opt["id"] == choice:
            opt["votes"] += 1
            chosen_lbl = opt["label"]
            break

    voters[voter] = choice
    total = sum(o["votes"] for o in state["options"])
    return state, f"🎉 Thanks @{voter}! Recorded your vote for **{chosen_lbl}** (Total votes: **{total}**). Refresh the profile README to see the 3D poll update!"


def render_poll_svg(state: dict) -> str:
    W, H = 760, 304
    options = state["options"]
    total = sum(o["votes"] for o in options)
    question = html.escape(state.get("question", "What should I build next?"))

    parts = [f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="pollBg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
  </defs>

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="16" fill="url(#pollBg)" stroke="#30363D" stroke-width="1.5"/>

  <circle cx="24" cy="28" r="4.5" fill="#38BDF8">
    <animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/>
  </circle>
  <text x="38" y="32" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="0.8">COMMUNITY POLL // 3D ROADMAP VOTE</text>
  <rect x="614" y="15" width="122" height="24" rx="12" fill="#161B22" stroke="#30363D" stroke-width="1"/>
  <text x="675" y="31" text-anchor="middle" fill="#C9D1D9" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">{total} TOTAL VOTES</text>

  <text x="26" y="64" fill="#E6EDF3" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="15" font-weight="700">{question}</text>
  <line x1="24" y1="78" x2="{W-24}" y2="78" stroke="#21262D" stroke-width="1"/>
''']

    bar_x = 26
    bar_max_w = 570
    for idx, opt in enumerate(options):
        y = 98 + idx * 48
        votes = opt["votes"]
        pct = round((100 * votes / total)) if total > 0 else 0
        fill_w = max(14, round(bar_max_w * (votes / total))) if (total > 0 and votes > 0) else 10
        col = opt["color"]
        shd = opt["shadow"]
        lbl = html.escape(opt["label"])

        # Track (3D recessed slot)
        parts.append(f'  <text x="{bar_x}" y="{y+12}" fill="#C9D1D9" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" font-size="12" font-weight="600">[{opt["id"]}] {lbl}</text>')
        parts.append(f'  <text x="{W-26}" y="{y+12}" text-anchor="end" fill="{col}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" font-weight="700">{pct}% ({votes})</text>')

        track_y = y + 20
        parts.append(f'  <rect x="{bar_x}" y="{track_y}" width="{bar_max_w}" height="16" rx="5" fill="#161B22" stroke="#21262D" stroke-width="1"/>')
        # 3D extruded progress bar
        if votes > 0:
            parts.append(f'  <polygon points="{bar_x+3},{track_y+16} {bar_x+fill_w+3},{track_y+16} {bar_x+fill_w},{track_y+19} {bar_x},{track_y+19}" fill="{shd}" opacity="0.85"/>')
            parts.append(f'  <rect x="{bar_x}" y="{track_y}" width="{fill_w}" height="16" rx="5" fill="{col}"/>')
            parts.append(f'  <rect x="{bar_x+2}" y="{track_y+2}" width="{max(4, fill_w-4)}" height="4" rx="2" fill="#FFFFFF" opacity="0.28"/>')
        else:
            parts.append(f'  <rect x="{bar_x}" y="{track_y}" width="8" height="16" rx="4" fill="{col}" opacity="0.45"/>')

    parts.append(f'  <text x="380" y="{H-14}" text-anchor="middle" fill="#7D8590" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">Click an option button below to cast or change your vote in ~15s!</text>')
    parts.append('</svg>')
    svg = "\n".join(parts)
    ET.fromstring(svg)
    return svg


def render_readme_block(state: dict) -> str:
    btns = []
    for opt in state["options"]:
        oid = opt["id"]
        short_lbl = f"Vote_{oid}"
        col = opt["color"].lstrip("#")
        url = (
            f"https://github.com/{REPO_SLUG}/issues/new"
            f"?title=poll%3Avote%3A{oid}"
            f"&body=Click%20**Submit%20new%20issue**%20to%20vote%20for%20Option%20{oid}!"
        )
        btns.append(
            f'<a href="{url}"><img src="https://img.shields.io/badge/{short_lbl}-161B22?style=for-the-badge&logo=github&logoColor={col}" alt="Vote Option {oid}" /></a>'
        )
    return "\n".join([
        "<!-- POLL:START -->",
        '<p align="center">',
        '  <img src="./assets/poll-3d.svg" alt="Interactive 3D Community Poll" width="760" />',
        '  <br />',
        f'  {" ".join(btns)}',
        '</p>',
        "<!-- POLL:END -->",
    ])


def update_readme(readme_path: Path, block: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- POLL:START -->.*?<!-- POLL:END -->", re.DOTALL)
    if not pattern.search(content):
        raise ValueError("POLL markers not found in README.md")
    readme_path.write_text(pattern.sub(block, content, count=1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--command", default="")
    parser.add_argument("--player", default="voter")
    parser.add_argument("--reply-out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    state_path = root / "assets" / "poll-state.json"
    svg_path = root / "assets" / "poll-3d.svg"
    readme_path = root / "README.md"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    reply = "Poll initialized."
    if not args.init:
        state, reply = process_vote(state, args.command, args.player)
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    svg_path.write_text(render_poll_svg(state), encoding="utf-8")
    if readme_path.exists() and "<!-- POLL:START -->" in readme_path.read_text(encoding="utf-8"):
        update_readme(readme_path, render_readme_block(state))

    if args.reply_out:
        Path(args.reply_out).write_text(reply, encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
