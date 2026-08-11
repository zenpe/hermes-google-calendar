---
name: google-calendar
description: Use when the user asks to view, create, update, or delete Google Calendar events.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [google, calendar, scheduling, reminders]
    related_skills: [google-workspace]
---

# Google Calendar

Use the repository-installed, channel-independent CLI. Do not invent a new
Python path or ask the user to install pip in a messaging session.

## Runtime

The shared profile CLI is:

```text
$HERMES_HOME/scripts/google_calendar.py
```

It selects the Hermes-managed Python runtime and the profile-scoped OAuth
Token automatically. Timezone is `Asia/Shanghai`; calendar is `primary`.

## Operations

- Query today: `python3 $HERMES_HOME/scripts/google_calendar.py list today`
- Query a range: `python3 $HERMES_HOME/scripts/google_calendar.py list --start ISO --end ISO`
- Create: only after showing a complete preview and receiving explicit confirmation.
- Delete: `python3 $HERMES_HOME/scripts/google_calendar.py delete EVENT_ID`; identify the exact event first and require explicit confirmation.
- Update: identify the exact event first and require explicit confirmation. An update subcommand is not yet exposed by the shared CLI; do not fall back to heredoc scripts.

For a create preview, show summary, Beijing start/end, calendar, location, and
attendees if applicable. Never expose OAuth tokens or client secrets.

## Errors

- Authorization errors: tell the user Google Calendar authorization for this Hermes profile must be renewed.
- Network/API errors: report temporary unavailability; do not claim authorization expired.
- Do not suggest `pip`, `hermes setup`, or channel-specific fixes when the shared CLI fails.

## Reminder

`google_calendar_reminder.py` is a separate no-agent Cron worker. It runs every
five minutes, checks the primary calendar, alerts once in the 10–20 minute
window, and sends stdout through Hermes `all` delivery. Empty stdout is silent.
