#!/usr/bin/env python3
"""Portable, channel-independent Google Calendar CLI for Hermes."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")


def hermes_home() -> Path:
    value = os.environ.get("HERMES_HOME", "").strip()
    if value:
        return Path(value).expanduser()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if parent.name == ".hermes":
            return parent
    return Path.home() / ".hermes"


HOME = hermes_home()
TOKEN = HOME / "google_token.json"


def ensure_runtime() -> None:
    try:
        import google.auth  # noqa: F401
        import googleapiclient  # noqa: F401
        return
    except ModuleNotFoundError:
        pass
    candidates = [
        HOME / "hermes-agent" / "venv" / "bin" / "python",
        HOME.parent / "hermes-agent" / "venv" / "bin" / "python",
        Path("/srv/hermes/system/.hermes/hermes-agent/venv/bin/python"),
    ]
    for candidate in candidates:
        if candidate.is_file() and str(candidate) != sys.executable:
            os.execv(str(candidate), [str(candidate), *sys.argv])
    raise RuntimeError("Google API dependencies are unavailable in the Hermes runtime")


def credentials():
    ensure_runtime()
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not TOKEN.exists():
        raise RuntimeError("Google Calendar is not authorized; authorize this Hermes profile first")
    creds = Credentials.from_authorized_user_file(str(TOKEN))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
        TOKEN.chmod(0o600)
    if not creds.valid:
        raise RuntimeError("Google Calendar authorization is invalid or expired")
    return creds


def service():
    ensure_runtime()
    from googleapiclient.discovery import build
    return build("calendar", "v3", credentials=credentials(), cache_discovery=False)


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=TZ)
    return parsed.astimezone(TZ)


def iso(value: datetime) -> str:
    return value.astimezone(TZ).isoformat()


def normalize(event: dict) -> dict:
    start = event.get("start", {})
    end = event.get("end", {})
    return {
        "id": event.get("id", ""),
        "summary": event.get("summary", "（未命名日程）"),
        "start": start.get("dateTime", start.get("date", "")),
        "end": end.get("dateTime", end.get("date", "")),
        "location": event.get("location", ""),
        "description": event.get("description", ""),
        "status": event.get("status", ""),
        "htmlLink": event.get("htmlLink", ""),
        "hangoutLink": event.get("hangoutLink", ""),
    }


def list_events(args: argparse.Namespace) -> None:
    current = datetime.now(TZ)
    start = parse_time(args.start) if args.start else current
    end = parse_time(args.end) if args.end else start + timedelta(days=7)
    result = service().events().list(
        calendarId=args.calendar, timeMin=start.astimezone(ZoneInfo("UTC")).isoformat(),
        timeMax=end.astimezone(ZoneInfo("UTC")).isoformat(), maxResults=args.max,
        singleEvents=True, orderBy="startTime", showDeleted=False,
    ).execute()
    print(json.dumps([normalize(event) for event in result.get("items", [])], ensure_ascii=False, indent=2))


def create_event(args: argparse.Namespace) -> None:
    body = {"summary": args.summary, "start": {"dateTime": iso(parse_time(args.start)), "timeZone": "Asia/Shanghai"},
            "end": {"dateTime": iso(parse_time(args.end)), "timeZone": "Asia/Shanghai"}}
    if args.location:
        body["location"] = args.location
    if args.description:
        body["description"] = args.description
    result = service().events().insert(calendarId=args.calendar, body=body).execute()
    print(json.dumps({"status": "created", **normalize(result)}, ensure_ascii=False, indent=2))


def delete_event(args: argparse.Namespace) -> None:
    service().events().delete(
        calendarId=args.calendar,
        eventId=args.event_id,
    ).execute()
    print(json.dumps({
        "status": "deleted",
        "event_id": args.event_id,
        "calendar": args.calendar,
    }, ensure_ascii=False, indent=2))


def update_event(args: argparse.Namespace) -> None:
    changes = {}
    if args.summary is not None:
        changes["summary"] = args.summary
    if args.start is not None:
        changes["start"] = {"dateTime": iso(parse_time(args.start)), "timeZone": "Asia/Shanghai"}
    if args.end is not None:
        changes["end"] = {"dateTime": iso(parse_time(args.end)), "timeZone": "Asia/Shanghai"}
    if args.location is not None:
        changes["location"] = args.location
    if args.description is not None:
        changes["description"] = args.description
    if not changes:
        raise ValueError("至少提供一个要修改的字段")
    result = service().events().patch(
        calendarId=args.calendar,
        eventId=args.event_id,
        body=changes,
    ).execute()
    print(json.dumps({"status": "updated", **normalize(result)}, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list")
    listing.add_argument("range", nargs="?", choices=["today"])
    listing.add_argument("--start")
    listing.add_argument("--end")
    listing.add_argument("--calendar", default="primary")
    listing.add_argument("--max", type=int, default=100)
    listing.set_defaults(func=list_events)
    creating = sub.add_parser("create")
    creating.add_argument("--summary", required=True)
    creating.add_argument("--start", required=True)
    creating.add_argument("--end", required=True)
    creating.add_argument("--location", default="")
    creating.add_argument("--description", default="")
    creating.add_argument("--calendar", default="primary")
    creating.set_defaults(func=create_event)
    deleting = sub.add_parser("delete")
    deleting.add_argument("event_id")
    deleting.add_argument("--calendar", default="primary")
    deleting.set_defaults(func=delete_event)
    updating = sub.add_parser("update")
    updating.add_argument("event_id")
    updating.add_argument("--summary")
    updating.add_argument("--start")
    updating.add_argument("--end")
    updating.add_argument("--location")
    updating.add_argument("--description")
    updating.add_argument("--calendar", default="primary")
    updating.set_defaults(func=update_event)
    args = parser.parse_args()
    if args.command == "list" and args.range == "today":
        today = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
        args.start, args.end = iso(today), iso(today + timedelta(days=1))
    try:
        args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
