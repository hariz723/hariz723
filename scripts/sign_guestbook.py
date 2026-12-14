#!/usr/bin/env python3
"""Sanitized Interactive Visitor Guestbook updater for GitHub Profile README."""

from __future__ import annotations

import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

REPO_SLUG = "hariz723/hariz723"
MAX_ENTRIES = 6
MAX_LEN = 90


def sanitize_message(raw: str) -> str:
    # Take first non-empty line, strip markdown links/images/html/table pipes
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    msg = lines[0] if lines else ""
    # Remove markdown comment/instruction boilerplate if user didn't edit
    if msg.lower().startswith("write your message"):
        msg = lines[1] if len(lines) > 1 else ""
    msg = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", msg)
    msg = re.sub(r"https?://\S+", "", msg)
    msg = re.sub(r"[<>|`*_\r\n\t]", " ", msg)
    msg = re.sub(r"\s+", " ", msg).strip()
    if len(msg) > MAX_LEN:
        msg = msg[: MAX_LEN - 1].rstrip() + "…"
    return html.escape(msg, quote=False)


def process_sign(state: dict, body: str, actor: str) -> tuple[dict, str]:
    safe_user = re.sub(r"[^A-Za-z0-9-]", "", actor)[:39] or "visitor"
    msg = sanitize_message(body)
    if not msg:
        return state, "⚠️ Your guestbook message was empty! Open a new issue with a short message in the body to sign the wall."

    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    entries: list[dict] = state.setdefault("entries", [])
    # Update existing entry for same user or prepend new one
    entries = [e for e in entries if e.get("user") != safe_user]
    entries.insert(0, {"user": safe_user, "message": msg, "date": today})
    state["entries"] = entries[:MAX_ENTRIES]
    return state, f"✍️ Signed! Thanks @{safe_user} — your message is now live on the profile Guestbook!"


def render_readme_block(state: dict) -> str:
    sign_url = (
        f"https://github.com/{REPO_SLUG}/issues/new"
        "?title=guestbook%3Asign"
        "&body=Write%20your%20message%20below%20and%20click%20Submit%20new%20issue%21%0A%0A"
    )
    rows = [
        "<!-- GUESTBOOK:START -->",
        '<p align="center">',
        f'  <a href="{sign_url}"><img src="https://img.shields.io/badge/Sign_Guestbook-161B22?style=for-the-badge&logo=github&logoColor=38BDF8" alt="Sign Guestbook" /></a>',
        "</p>",
        "",
        "| Visitor | Message | Date |",
        "| :--- | :--- | :---: |",
    ]
    for entry in state.get("entries", [])[:MAX_ENTRIES]:
        u = entry["user"]
        m = entry["message"]
        d = entry["date"]
        rows.append(f"| [**@{u}**](https://github.com/{u}) | {m} | `{d}` |")
    rows.append("<!-- GUESTBOOK:END -->")
    return "\n".join(rows)


def update_readme(readme_path: Path, block: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- GUESTBOOK:START -->.*?<!-- GUESTBOOK:END -->", re.DOTALL)
    if not pattern.search(content):
        raise ValueError("GUESTBOOK markers not found in README.md")
    readme_path.write_text(pattern.sub(block, content, count=1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--body", default="")
    parser.add_argument("--player", default="visitor")
    parser.add_argument("--reply-out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    state_path = root / "assets" / "guestbook.json"
    readme_path = root / "README.md"

    state = json.loads(state_path.read_text(encoding="utf-8"))
    reply = "Guestbook initialized."
    if not args.init:
        state, reply = process_sign(state, args.body, args.player)
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    if readme_path.exists() and "<!-- GUESTBOOK:START -->" in readme_path.read_text(encoding="utf-8"):
        update_readme(readme_path, render_readme_block(state))

    if args.reply_out:
        Path(args.reply_out).write_text(reply, encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
