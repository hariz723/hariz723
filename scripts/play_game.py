#!/usr/bin/env python3
"""Playable 3D-styled Connect-4 vs Minimax AI engine for GitHub Profile README."""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROWS = 6
COLS = 7
EMPTY = 0
PLAYER = 1
AI = 2
REPO_SLUG = "hariz723/hariz723"
COL_ORDER = [3, 2, 4, 1, 5, 0, 6]


def empty_board() -> list[list[int]]:
    return [[EMPTY] * COLS for _ in range(ROWS)]


def valid_cols(board: list[list[int]]) -> list[int]:
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop_row(board: list[list[int]], col: int) -> int | None:
    if not (0 <= col < COLS) or board[0][col] != EMPTY:
        return None
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            return r
    return None


def find_win(board: list[list[int]], piece: int) -> list[list[int]]:
    directions = [(0, 1), (1, 0), (1, 1), (-1, 1)]
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in directions:
                end_r, end_c = r + 3 * dr, c + 3 * dc
                if 0 <= end_r < ROWS and 0 <= end_c < COLS:
                    cells = [[r + i * dr, c + i * dc] for i in range(4)]
                    if all(board[cr][cc] == piece for cr, cc in cells):
                        return cells
    return []


def score_window(window: list[int], piece: int) -> int:
    opp = PLAYER if piece == AI else AI
    cnt_p = window.count(piece)
    cnt_e = window.count(EMPTY)
    cnt_o = window.count(opp)
    if cnt_p == 4:
        return 10000
    if cnt_o == 4:
        return -10000
    score = 0
    if cnt_p == 3 and cnt_e == 1:
        score += 12
    elif cnt_p == 2 and cnt_e == 2:
        score += 3
    if cnt_o == 3 and cnt_e == 1:
        score -= 15
    elif cnt_o == 2 and cnt_e == 2:
        score -= 2
    return score


def evaluate_board(board: list[list[int]]) -> int:
    score = 0
    center_col = [board[r][COLS // 2] for r in range(ROWS)]
    score += center_col.count(AI) * 4
    score -= center_col.count(PLAYER) * 3

    for r in range(ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r][c + i] for i in range(4)], AI)
    for c in range(COLS):
        for r in range(ROWS - 3):
            score += score_window([board[r + i][c] for i in range(4)], AI)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += score_window([board[r + i][c + i] for i in range(4)], AI)
            score += score_window([board[r + 3 - i][c + i] for i in range(4)], AI)
    return score


def minimax(
    board: list[list[int]], depth: int, alpha: float, beta: float, maximizing: bool
) -> tuple[int | None, float]:
    open_cols = [c for c in COL_ORDER if board[0][c] == EMPTY]
    if find_win(board, AI):
        return None, 1_000_000 + depth
    if find_win(board, PLAYER):
        return None, -1_000_000 - depth
    if not open_cols:
        return None, 0
    if depth == 0:
        return None, evaluate_board(board)

    best_col = open_cols[0]
    if maximizing:
        value = -math.inf
        for col in open_cols:
            row = drop_row(board, col)
            assert row is not None
            board[row][col] = AI
            _, new_score = minimax(board, depth - 1, alpha, beta, False)
            board[row][col] = EMPTY
            if new_score > value:
                value = new_score
                best_col = col
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return best_col, value

    value = math.inf
    for col in open_cols:
        row = drop_row(board, col)
        assert row is not None
        board[row][col] = PLAYER
        _, new_score = minimax(board, depth - 1, alpha, beta, True)
        board[row][col] = EMPTY
        if new_score < value:
            value = new_score
            best_col = col
        beta = min(beta, value)
        if alpha >= beta:
            break
    return best_col, value


def render_board_svg(state: dict) -> str:
    W, H = 640, 446
    board = state["board"]
    win_set = {tuple(cell) for cell in state.get("winning_cells", [])}
    last_move = tuple(state["last_move"]) if state.get("last_move") else None
    scores = state["scores"]
    status = state["status"]
    last_player = html.escape(state.get("last_player", ""))

    if status == "won" and state["winner"] == PLAYER:
        banner_text = "YOU WIN! Click 'New Game' below to play again."
        banner_color = "#34D399"
    elif status == "won" and state["winner"] == AI:
        banner_text = "AI WINS! Click 'New Game' below for a rematch."
        banner_color = "#C084FC"
    elif status == "draw":
        banner_text = "DRAW! Board is full — click 'New Game' to reset."
        banner_color = "#FBBF24"
    else:
        banner_text = "YOUR TURN (Cyan) • Click a column button below to drop!"
        banner_color = "#38BDF8"

    parts = [f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="arenaBg" x1="0" y1="0" x2="{W}" y2="{H}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="boardBody" x1="110" y1="78" x2="530" y2="394" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1E293B"/>
      <stop offset="50%" stop-color="#161B22"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <linearGradient id="boardSide" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#334155"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <radialGradient id="slotEmpty" cx="50%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#070A0F"/>
      <stop offset="75%" stop-color="#0B0F17"/>
      <stop offset="100%" stop-color="#1F2937"/>
    </radialGradient>
    <radialGradient id="discCyan" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#BAE6FD"/>
      <stop offset="38%" stop-color="#38BDF8"/>
      <stop offset="85%" stop-color="#0284C7"/>
      <stop offset="100%" stop-color="#075985"/>
    </radialGradient>
    <radialGradient id="discViolet" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#F3E8FF"/>
      <stop offset="38%" stop-color="#A855F7"/>
      <stop offset="85%" stop-color="#7E22CE"/>
      <stop offset="100%" stop-color="#581C87"/>
    </radialGradient>
  </defs>

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="16" fill="url(#arenaBg)" stroke="#30363D" stroke-width="1.5"/>

  <!-- Top HUD -->
  <circle cx="24" cy="27" r="4" fill="{banner_color}">
    <animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/>
  </circle>
  <text x="36" y="31" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="0.8">INTERACTIVE 3D CONNECT-4 // VS MINIMAX AI</text>
  <rect x="444" y="14" width="176" height="24" rx="12" fill="#161B22" stroke="#30363D" stroke-width="1"/>
  <text x="532" y="30" text-anchor="middle" fill="#C9D1D9" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">YOU {scores['player']} • AI {scores['ai']} • TIE {scores['draws']}</text>

  <text x="320" y="56" text-anchor="middle" fill="{banner_color}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="12.5" font-weight="700">{banner_text}</text>

  <!-- 3D Extruded Board Frame -->
  <polygon points="104,76 536,76 548,88 548,396 536,404 104,404 94,394 94,86" fill="#090D13" opacity="0.75"/>
  <polygon points="530,78 542,88 542,394 530,384" fill="url(#boardSide)"/>
  <polygon points="106,384 530,384 542,394 118,394" fill="#0F172A"/>
  <rect x="106" y="72" width="424" height="312" rx="14" fill="url(#boardBody)" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1.5"/>
''']

    # Column labels 1..7 above the board
    start_x = 144
    start_y = 104
    step_x = 58
    step_y = 49

    for c in range(COLS):
        cx = start_x + c * step_x
        parts.append(
            f'  <text x="{cx}" y="68" text-anchor="middle" fill="#7D8590" '
            f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700">{c+1}</text>'
        )

    for r in range(ROWS):
        for c in range(COLS):
            cx = start_x + c * step_x
            cy = start_y + r * step_y
            val = board[r][c]
            parts.append(f'  <circle cx="{cx}" cy="{cy}" r="19.5" fill="url(#slotEmpty)" stroke="#334155" stroke-width="1"/>')
            if val in (PLAYER, AI):
                grad = "url(#discCyan)" if val == PLAYER else "url(#discViolet)"
                parts.append(f'  <circle cx="{cx}" cy="{cy}" r="18" fill="{grad}"/>')
                # Gloss highlight for 3D spherical look
                parts.append(f'  <ellipse cx="{cx-5}" cy="{cy-6}" rx="6" ry="3.5" transform="rotate(-25 {cx-5} {cy-6})" fill="#FFFFFF" opacity="0.32"/>')
                if (r, c) in win_set:
                    parts.append(f'''  <circle cx="{cx}" cy="{cy}" r="20.5" stroke="#34D399" stroke-width="2.5">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.2s" repeatCount="indefinite"/>
  </circle>''')
                elif last_move == (r, c):
                    parts.append(f'  <circle cx="{cx}" cy="{cy}" r="3.5" fill="#FFFFFF" opacity="0.85"/>')

    parts.append(f'''
  <!-- Footer Status -->
  <text x="320" y="424" text-anchor="middle" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">{last_player} • Moves: {state['moves']}</text>
</svg>''')
    svg = "\n".join(parts)
    ET.fromstring(svg)
    return svg


def render_readme_block(state: dict) -> str:
    status = state["status"]
    board = state["board"]
    open_cols = set(valid_cols(board)) if status == "playing" else set()

    buttons = []
    for c in range(COLS):
        col_num = c + 1
        if c in open_cols:
            url = (
                f"https://github.com/{REPO_SLUG}/issues/new"
                f"?title=game%3Amove%3A{col_num}"
                f"&body=Click%20**Submit%20new%20issue**%20to%20drop%20your%20Cyan%20disc%20into%20Column%20{col_num}!"
            )
            buttons.append(
                f'<a href="{url}"><img src="https://img.shields.io/badge/Col_{col_num}-161B22?style=for-the-badge&logo=modelcontextprotocol&logoColor=38BDF8" alt="Drop Column {col_num}" /></a>'
            )
        else:
            buttons.append(
                f'<img src="https://img.shields.io/badge/Col_{col_num}-0D1117?style=for-the-badge" alt="Column {col_num} Unavailable" />'
            )

    reset_url = (
        f"https://github.com/{REPO_SLUG}/issues/new"
        "?title=game%3Areset"
        "&body=Click%20**Submit%20new%20issue**%20to%20start%20a%20fresh%20Connect-4%20match!"
    )
    reset_color = "10B981" if status != "playing" else "161B22"
    reset_btn = (
        f'<a href="{reset_url}"><img src="https://img.shields.io/badge/New_Game-{reset_color}?style=for-the-badge&logo=github&logoColor=white" alt="New Game" /></a>'
    )

    return "\n".join([
        "<!-- GAME:START -->",
        '  <p>',
        '    <img src="./assets/game-board.svg" alt="Interactive 3D Connect-4 vs AI" width="640" />',
        '  </p>',
        '  <p>',
        f'    {" ".join(buttons)}',
        '    <br />',
        f'    {reset_btn}',
        '  </p>',
        '  <p><sub>🎮 <b>How to play:</b> Click any column button above &rarr; click <b>Submit new issue</b> &rarr; GitHub Actions processes your move &amp; Hari\'s Minimax AI replies in ~15s!</sub></p>',
        "<!-- GAME:END -->",
    ])


def process_command(state: dict, command: str, actor: str) -> tuple[dict, str]:
    cmd = command.strip().lower()
    if cmd == "game:reset":
        state["board"] = empty_board()
        state["status"] = "playing"
        state["winner"] = 0
        state["winning_cells"] = []
        state["last_move"] = None
        state["last_player"] = f"Board reset by @{actor}"
        state["moves"] = 0
        return state, f"🔄 Fresh Connect-4 board initialized by @{actor}! Drop a Cyan disc in Columns 1–7 from the profile README."

    m = re.fullmatch(r"game:move:([1-7])", cmd)
    if not m:
        return state, f"⚠️ Unrecognized command `{command}`. Use `game:move:1`..`game:move:7` or `game:reset`."

    if state["status"] != "playing":
        return state, "🏁 This match is already finished! Click **New Game** on the profile README to start a fresh match."

    col = int(m.group(1)) - 1
    board = state["board"]
    row = drop_row(board, col)
    if row is None:
        return state, f"⚠️ Column {col + 1} is already full! Please pick another column on the profile README."

    board[row][col] = PLAYER
    state["moves"] += 1
    state["last_move"] = [row, col]
    state["last_player"] = f"@{actor} dropped Col {col + 1}"

    win_cells = find_win(board, PLAYER)
    if win_cells:
        state["status"] = "won"
        state["winner"] = PLAYER
        state["winning_cells"] = win_cells
        state["scores"]["player"] += 1
        return state, f"🎉 @{actor} dropped into Column {col + 1} and **won the match**! Click **New Game** to play again."

    if not valid_cols(board):
        state["status"] = "draw"
        state["scores"]["draws"] += 1
        return state, f"🤝 @{actor} filled Column {col + 1} — the match ended in a **draw**!"

    ai_col, _ = minimax(board, 4, -math.inf, math.inf, True)
    assert ai_col is not None
    ai_row = drop_row(board, ai_col)
    assert ai_row is not None
    board[ai_row][ai_col] = AI
    state["moves"] += 1
    state["last_move"] = [ai_row, ai_col]
    state["last_player"] = f"@{actor} Col {col + 1} → AI Col {ai_col + 1}"

    ai_win = find_win(board, AI)
    if ai_win:
        state["status"] = "won"
        state["winner"] = AI
        state["winning_cells"] = ai_win
        state["scores"]["ai"] += 1
        return state, f"🤖 @{actor} played Column {col + 1}, and **Minimax AI countered in Column {ai_col + 1} to win**! Click **New Game** for a rematch."

    if not valid_cols(board):
        state["status"] = "draw"
        state["scores"]["draws"] += 1
        return state, f"🤝 @{actor} played Column {col + 1}, AI countered in Column {ai_col + 1} — **draw**!"

    return state, f"✅ @{actor} dropped into **Column {col + 1}**, and Minimax AI countered in **Column {ai_col + 1}**. Refresh the profile README to see the updated 3D board!"


def update_readme(readme_path: Path, block: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- GAME:START -->.*?<!-- GAME:END -->", re.DOTALL)
    if not pattern.search(content):
        raise ValueError("GAME markers not found in README.md")
    updated = pattern.sub(block, content, count=1)
    readme_path.write_text(updated, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--command", default="")
    parser.add_argument("--player", default="player")
    parser.add_argument("--reply-out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    state_path = root / "assets" / "game-state.json"
    svg_path = root / "assets" / "game-board.svg"
    readme_path = root / "README.md"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    reply = "Board initialized."
    if not args.init:
        state, reply = process_command(state, args.command, args.player)
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    svg_path.write_text(render_board_svg(state), encoding="utf-8")
    if readme_path.exists() and "<!-- GAME:START -->" in readme_path.read_text(encoding="utf-8"):
        update_readme(readme_path, render_readme_block(state))

    if args.reply_out:
        Path(args.reply_out).write_text(reply, encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
