#!/usr/bin/env python3
"""Five-minute, no-agent Google Calendar reminder worker."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

REAL_DATETIME = datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")
WINDOW_MIN, WINDOW_MAX = 10, 20


def home() -> Path:
    value = os.environ.get("HERMES_HOME", "").strip()
    if value:
        return Path(value).expanduser()
    for parent in Path(__file__).resolve().parents:
        if parent.name == ".hermes":
            return parent
    return Path.home() / ".hermes"


def cli_path() -> Path:
    return Path(__file__).with_name("google_calendar.py")


HOME = home()
STATE = HOME / "state" / "google_calendar_reminders.json"
CLI = Path(__file__).with_name("google_calendar.py")


def load() -> dict[str, str]:
    try:
        value = json.loads(STATE.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def save(value: dict[str, str]) -> None:
    STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    cutoff = datetime.now(TZ) - timedelta(days=30)
    clean = {}
    for key, timestamp in value.items():
        try:
            if REAL_DATETIME.fromisoformat(timestamp).astimezone(TZ) >= cutoff:
                clean[key] = timestamp
        except (ValueError, TypeError):
            continue
    fd, path = tempfile.mkstemp(dir=str(STATE.parent), prefix=".calendar-reminders-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), 0o600)
            json.dump(clean, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(path, STATE)
        STATE.chmod(0o600)
    finally:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass


def main() -> int:
    current = datetime.now(TZ)
    command = [sys.executable, str(CLI), "list", "--start", current.isoformat(), "--end", (current + timedelta(days=1)).isoformat()]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        print("🌐 Google 日历暂时无法访问\n稍后会自动重试。")
        return 0
    if result.returncode:
        error = (result.stderr or "").casefold()
        if any(word in error for word in ("not authorized", "authorization", "authorized", "oauth", "token")):
            print("🔐 Google 日历授权已失效\n请重新授权当前 Hermes Profile。")
        else:
            print("🌐 Google 日历暂时无法访问\n稍后会自动重试。")
        return 0
    try:
        events = json.loads(result.stdout or "[]")
    except ValueError:
        print("🌐 Google 日历返回格式异常\n稍后会自动重试。")
        return 0
    state = load()
    found = []
    for event in events:
        if event.get("status") == "cancelled" or "T" not in event.get("start", ""):
            continue
        try:
            start = REAL_DATETIME.fromisoformat(event["start"].replace("Z", "+00:00")).astimezone(TZ)
        except (ValueError, TypeError):
            continue
        minutes = (start - current).total_seconds() / 60
        key = f"{event.get('id', '')}|{start.isoformat()}"
        if WINDOW_MIN <= minutes <= WINDOW_MAX and key not in state:
            found.append((start, round(minutes), event, key))
    if not found:
        save(state)
        return 0
    found.sort()
    lines = ["⏰ Google 日历提醒", ""]
    for index, (start, minutes, event, _) in enumerate(found, 1):
        prefix = f"{minutes} 分钟后开始" if len(found) == 1 else f"{index}. {minutes} 分钟后开始"
        lines.append(f"{prefix}：{event.get('summary') or '（未命名日程）'}")
        lines.append(f"时间：{start.strftime('%H:%M')}")
        if event.get("location"):
            lines.append(f"地点：{event['location']}")
        if event.get("hangoutLink"):
            lines.append(f"会议：{event['hangoutLink']}")
        if len(found) > 1:
            lines.append("")
    timestamp = current.isoformat()
    for _, _, _, key in found:
        state[key] = timestamp
    save(state)
    print("\n".join(lines), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
