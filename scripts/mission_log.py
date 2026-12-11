#!/usr/bin/env python3
"""Refresh the live "mission log" block in README.md.

Pulls the next rocket launches and who is in orbit right now from
Launch Library 2 (https://thespacedevs.com), no API key needed.
Standard library only, so the GitHub Action needs no installs.
"""

import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://ll.thespacedevs.com/2.2.0"
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- MISSION-LOG:START -->", "<!-- MISSION-LOG:END -->"


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "readme-mission-log"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def countdown(net, now):
    secs = int((net - now).total_seconds())
    if secs < 3600:
        return f"T-{max(secs, 0) // 60}m"
    days, rem = divmod(secs, 86400)
    return f"T-{days}d {rem // 3600}h" if days else f"T-{rem // 3600}h"


def build():
    now = datetime.now(timezone.utc)
    launches = get("/launch/upcoming/?limit=15&mode=list")["results"]
    crew = get("/astronaut/?in_space=true&limit=50&mode=list")

    upcoming = []
    for l in launches:
        net = datetime.fromisoformat(l["net"].replace("Z", "+00:00"))
        if net > now:
            upcoming.append((net, l))
    upcoming = upcoming[:5]

    lines = [
        "```text",
        f"$ ground-control --status          # last sync {now:%Y-%m-%d %H:%M} UTC",
        "",
        f"  humans in orbit right now ....... {crew['count']}",
        "",
        "  NEXT LAUNCHES",
    ]
    for net, l in upcoming:
        name = l["name"].replace(" | ", " · ")
        site = (l.get("location") or "").split(",")[0]
        status = (l.get("status") or {}).get("abbrev", "?")
        lines.append(f"  {countdown(net, now):>9}  {name[:44]:<44}  [{status}]")
        lines.append(f"  {'':>9}  └─ {site}")
    lines.append("```")
    return "\n".join(lines)


def main():
    text = README.read_text()
    if START not in text or END not in text:
        sys.exit("mission-log markers not found in README.md")
    block = f"{START}\n{build()}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    README.write_text(new)
    print(block)


if __name__ == "__main__":
    main()
