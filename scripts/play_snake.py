#!/usr/bin/env python3
"""Playable 3D-styled Cyber-Snake engine for GitHub Profile README."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROWS = 8
COLS = 12
REPO_SLUG = "hariz723/hariz723"
DIRS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}
OPPOSITE = {
    "up": "down",
    "down": "up",
    "left": "right",
    "right": "left",
}


def fresh_state(best: int = 0) -> dict:
    return {
        "rows": ROWS,
        "cols": COLS,
        "snake": [[4, 4], [4, 3], [4, 2]],
        "direction": "right",
        "food": [4, 8],
        "score": 0,
        "best": best,
        "moves": 0,
        "status": "playing",
        "last_player": "Fresh snake arena ready!",
    }


def spawn_food(snake: list[list[int]], seed_str: str) -> list[int]:
    occupied = {tuple(p) for p in snake}
    free = [[r, c] for r in range(ROWS) for c in range(COLS) if (r, c) not in occupied]
    if not free:
        return [-1, -1]
    idx = int(hashlib.sha256(seed_str.encode()).hexdigest(), 16) % len(free)
    return free[idx]


def process_command(state: dict, command: str, actor: str) -> tuple[dict, str]:
    cmd = command.strip().lower()
    if cmd == "snake:reset":
        new_st = fresh_state(best=state.get("best", 0))
        new_st["last_player"] = f"Arena reset by @{actor}"
        return new_st, f"🔄 Fresh Snake arena started by @{actor}! Use Up/Down/Left/Right below the board."

    m = re.fullmatch(r"snake:(up|down|left|right)", cmd)
    if not m:
        return state, f"⚠️ Unrecognized command `{command}`. Use `snake:up|down|left|right` or `snake:reset`."

    if state["status"] != "playing":
        return state, "🏁 Game is already over! Click **New Game** in the Snake section to play again."

    req_dir = m.group(1)
    if len(state["snake"]) > 1 and OPPOSITE[state["direction"]] == req_dir:
        return state, f"⚠️ Cannot reverse straight into yourself (`{req_dir}` blocked while moving `{state['direction']}`). Try another direction!"

    dr, dc = DIRS[req_dir]
    head_r, head_c = state["snake"][0]
    nr, nc = head_r + dr, head_c + dc

    # Wall collision
    if not (0 <= nr < ROWS and 0 <= nc < COLS):
        state["status"] = "gameover"
        state["direction"] = req_dir
        state["moves"] += 1
        state["last_player"] = f"@{actor} hit wall ({req_dir})"
        return state, f"💥 @{actor} moved **{req_dir}** and hit the arena wall! Final score: **{state['score']}**. Click **New Game** to restart."

    ate_food = [nr, nc] == state["food"]
    body_to_check = state["snake"] if ate_food else state["snake"][:-1]
    if [nr, nc] in body_to_check:
        state["status"] = "gameover"
        state["direction"] = req_dir
        state["moves"] += 1
        state["last_player"] = f"@{actor} collided ({req_dir})"
        return state, f"💥 @{actor} moved **{req_dir}** into the snake's own body! Final score: **{state['score']}**. Click **New Game** to restart."

    state["snake"].insert(0, [nr, nc])
    state["direction"] = req_dir
    state["moves"] += 1

    if ate_food:
        state["score"] += 10
        state["best"] = max(state.get("best", 0), state["score"])
        next_food = spawn_food(state["snake"], f"{actor}:{state['moves']}:{nr}:{nc}")
        if next_food == [-1, -1]:
            state["food"] = [-1, -1]
            state["status"] = "won"
            state["last_player"] = f"@{actor} cleared the entire board!"
            return state, f"🏆 Incredible! @{actor} filled the entire arena! Score: **{state['score']}**!"
        state["food"] = next_food
        state["last_player"] = f"@{actor} moved {req_dir} & ate orb (+10)"
        return state, f"🍏 @{actor} moved **{req_dir}** and ate the energy orb! Score: **{state['score']}** (Length: {len(state['snake'])})."

    state["snake"].pop()
    state["last_player"] = f"@{actor} moved {req_dir}"
    return state, f"🐍 @{actor} slithered **{req_dir}** to `({nr + 1}, {nc + 1})`. Refresh the profile README to see the updated board!"


def render_snake_svg(state: dict) -> str:
    W, H = 640, 396
    status = state["status"]
    score = state["score"]
    best = state.get("best", 0)
    snake = state["snake"]
    food = state["food"]
    direction = state["direction"]
    last_player = html.escape(state.get("last_player", ""))

    if status == "won":
        banner, bcol = "ARENA CLEARED! Click 'New Game' to play again.", "#34D399"
    elif status == "gameover":
        banner, bcol = "GAME OVER! Click 'New Game' for a rematch.", "#F87171"
    else:
        banner, bcol = f"HEADING {direction.upper()} • Click a direction button below to steer!", "#34D399"

    pad_x, pad_y = 68, 78
    cell_w, cell_h = 42, 34

    parts = [f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="snkBg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <radialGradient id="foodOrb" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#FEF08A"/>
      <stop offset="45%" stop-color="#F472B6"/>
      <stop offset="100%" stop-color="#BE185D"/>
    </radialGradient>
    <linearGradient id="headGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#67E8F9"/>
      <stop offset="100%" stop-color="#0EA5E9"/>
    </linearGradient>
    <linearGradient id="bodyGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#34D399"/>
      <stop offset="100%" stop-color="#059669"/>
    </linearGradient>
  </defs>

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="16" fill="url(#snkBg)" stroke="#30363D" stroke-width="1.5"/>

  <!-- Top HUD -->
  <circle cx="24" cy="27" r="4" fill="{bcol}">
    <animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/>
  </circle>
  <text x="36" y="31" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="0.8">CYBER-SNAKE // INTERACTIVE_ARCADE</text>
  <rect x="424" y="14" width="196" height="24" rx="12" fill="#161B22" stroke="#30363D" stroke-width="1"/>
  <text x="522" y="30" text-anchor="middle" fill="#C9D1D9" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">SCORE {score} • BEST {best} • LEN {len(snake)}</text>

  <text x="320" y="56" text-anchor="middle" fill="{bcol}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="12" font-weight="700">{banner}</text>

  <!-- 3D Extruded Arena Frame -->
  <polygon points="{pad_x-4},{pad_y-4} {pad_x + COLS*cell_w + 4},{pad_y-4} {pad_x + COLS*cell_w + 14},{pad_y+6} {pad_x + COLS*cell_w + 14},{pad_y + ROWS*cell_h + 10} {pad_x + 6},{pad_y + ROWS*cell_h + 10} {pad_x-4},{pad_y + ROWS*cell_h + 4}" fill="#090D13" opacity="0.8"/>
  <rect x="{pad_x-4}" y="{pad_y-4}" width="{COLS*cell_w + 8}" height="{ROWS*cell_h + 8}" rx="12" fill="#11161E" stroke="#34D399" stroke-opacity="0.35" stroke-width="1.5"/>
''']

    # Grid tiles
    for r in range(ROWS):
        for c in range(COLS):
            x = pad_x + c * cell_w + 2
            y = pad_y + r * cell_h + 2
            fill = "#161B22" if (r + c) % 2 == 0 else "#131820"
            parts.append(f'  <rect x="{x}" y="{y}" width="{cell_w-4}" height="{cell_h-4}" rx="6" fill="{fill}" stroke="#1F2937" stroke-width="0.7"/>')

    # Food orb
    if food != [-1, -1]:
        fr, fc = food
        fx = pad_x + fc * cell_w + cell_w / 2
        fy = pad_y + fr * cell_h + cell_h / 2
        parts.append(f'''  <circle cx="{fx}" cy="{fy}" r="13" fill="#F472B6" opacity="0.22">
    <animate attributeName="r" values="11;15;11" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="{fx}" cy="{fy}" r="9.5" fill="url(#foodOrb)"/>
  <ellipse cx="{fx-3}" cy="{fy-3}" rx="3" ry="1.8" transform="rotate(-25 {fx-3} {fy-3})" fill="#FFFFFF" opacity="0.55"/>''')

    # Snake segments tail-to-head
    for idx in range(len(snake) - 1, -1, -1):
        sr, sc = snake[idx]
        x = pad_x + sc * cell_w + 4
        y = pad_y + sr * cell_h + 4
        w = cell_w - 8
        h = cell_h - 8
        if idx == 0:
            # 3D drop shadow + glowing cyan head
            parts.append(f'  <rect x="{x+2}" y="{y+3}" width="{w}" height="{h}" rx="8" fill="#0369A1" opacity="0.7"/>')
            parts.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="url(#headGrad)" stroke="#BAE6FD" stroke-width="1"/>')
            # Eyes based on direction
            cx, cy = x + w / 2, y + h / 2
            if direction == "right":
                e1, e2 = (cx + 6, cy - 5), (cx + 6, cy + 5)
            elif direction == "left":
                e1, e2 = (cx - 6, cy - 5), (cx - 6, cy + 5)
            elif direction == "up":
                e1, e2 = (cx - 6, cy - 4), (cx + 6, cy - 4)
            else:
                e1, e2 = (cx - 6, cy + 4), (cx + 6, cy + 4)
            parts.append(f'  <circle cx="{e1[0]}" cy="{e1[1]}" r="2.6" fill="#0D1117"/><circle cx="{e2[0]}" cy="{e2[1]}" r="2.6" fill="#0D1117"/>')
            parts.append(f'  <circle cx="{e1[0]+0.6}" cy="{e1[1]-0.6}" r="0.9" fill="#FFFFFF"/><circle cx="{e2[0]+0.6}" cy="{e2[1]-0.6}" r="0.9" fill="#FFFFFF"/>')
        else:
            op = round(max(0.5, 0.96 - idx * 0.03), 2)
            parts.append(f'  <rect x="{x+2}" y="{y+3}" width="{w}" height="{h}" rx="7" fill="#065F46" opacity="0.65"/>')
            parts.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="url(#bodyGrad)" opacity="{op}"/>')

    parts.append(f'  <text x="320" y="376" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">{last_player} • Moves: {state["moves"]}</text>')
    parts.append('</svg>')
    svg = "\n".join(parts)
    ET.fromstring(svg)
    return svg


def render_readme_block(state: dict) -> str:
    status = state["status"]
    cur_dir = state["direction"]
    can_play = status == "playing"
    blocked = OPPOSITE[cur_dir] if len(state["snake"]) > 1 else ""

    def dir_btn(d: str, label: str, accent: str) -> str:
        if not can_play or d == blocked:
            return f'<img src="https://img.shields.io/badge/{label}-0D1117?style=for-the-badge" alt="{label} Unavailable" />'
        url = (
            f"https://github.com/{REPO_SLUG}/issues/new"
            f"?title=snake%3A{d}"
            f"&body=Click%20**Submit%20new%20issue**%20to%20steer%20the%20Cyber-Snake%20{d.upper()}!"
        )
        return f'<a href="{url}"><img src="https://img.shields.io/badge/{label}-161B22?style=for-the-badge&logo=github&logoColor={accent}" alt="Move {d}" /></a>'

    reset_url = (
        f"https://github.com/{REPO_SLUG}/issues/new"
        "?title=snake%3Areset"
        "&body=Click%20**Submit%20new%20issue**%20to%20start%20a%20fresh%20Cyber-Snake%20match!"
    )
    reset_col = "10B981" if not can_play else "161B22"
    reset_btn = f'<a href="{reset_url}"><img src="https://img.shields.io/badge/New_Game-{reset_col}?style=for-the-badge&logo=github&logoColor=white" alt="New Snake Game" /></a>'

    controls = " ".join([
        dir_btn("left", "LEFT", "38BDF8"),
        dir_btn("up", "UP", "34D399"),
        dir_btn("down", "DOWN", "818CF8"),
        dir_btn("right", "RIGHT", "38BDF8"),
        reset_btn,
    ])

    return "\n".join([
        "<!-- SNAKE:START -->",
        '<p align="center">',
        '  <img src="./assets/snake-board.svg" alt="Interactive Cyber-Snake Arena" width="640" />',
        '  <br />',
        f'  {controls}',
        '</p>',
        '<p align="center">',
        '  <sub>🐍 <b>Play Snake:</b> Click <b>LEFT / UP / DOWN / RIGHT</b> &rarr; <b>Submit new issue</b> &rarr; GitHub Actions moves the snake &amp; updates the board!</sub>',
        '</p>',
        "<!-- SNAKE:END -->",
    ])


def update_readme(readme_path: Path, block: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- SNAKE:START -->.*?<!-- SNAKE:END -->", re.DOTALL)
    if not pattern.search(content):
        raise ValueError("SNAKE markers not found in README.md")
    readme_path.write_text(pattern.sub(block, content, count=1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--command", default="")
    parser.add_argument("--player", default="player")
    parser.add_argument("--reply-out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    state_path = root / "assets" / "snake-state.json"
    svg_path = root / "assets" / "snake-board.svg"
    readme_path = root / "README.md"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    reply = "Snake board initialized."
    if not args.init:
        state, reply = process_command(state, args.command, args.player)
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    svg_path.write_text(render_snake_svg(state), encoding="utf-8")
    if readme_path.exists() and "<!-- SNAKE:START -->" in readme_path.read_text(encoding="utf-8"):
        update_readme(readme_path, render_readme_block(state))

    if args.reply_out:
        Path(args.reply_out).write_text(reply, encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
