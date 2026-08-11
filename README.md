# Hermes Google Calendar

A portable, repository-managed Google Calendar integration for Hermes Agent.

## What is included

- `scripts/google_calendar.py`: one stable, channel-independent CLI for listing and creating Calendar events.
- `scripts/google_calendar_reminder.py`: no-agent reminder worker; checks every five minutes and prints reminders only.
- `skill/SKILL.md`: shared instructions for QQ, Telegram, Weixin, CLI, and other Hermes channels.
- `install.sh`: installs the scripts and skill into the active Hermes profile.
- `tests/`: offline tests for time parsing, reminder windows, and de-duplication.

Credentials and runtime state are deliberately not stored in Git:

- `$HERMES_HOME/google_client_secret.json`
- `$HERMES_HOME/google_token.json`
- `$HERMES_HOME/state/google_calendar_reminders.json`

## Install or migrate

```bash
git clone <repository-url> hermes-google-calendar
cd hermes-google-calendar
./install.sh
```

After pulling updates:

```bash
git pull
./install.sh
```

`install.sh` uses the active `HERMES_HOME` (or the profile inferred from the
script location), installs the shared skill and scripts, and does not copy
OAuth credentials. On a new Hermes installation, authorize Google Calendar
once after installation.

## CLI examples

```bash
python3 "$HERMES_HOME/scripts/google_calendar.py" list today
python3 "$HERMES_HOME/scripts/google_calendar.py" list --start 2026-08-11T00:00:00+08:00 --end 2026-08-12T00:00:00+08:00
python3 "$HERMES_HOME/scripts/google_calendar.py" create --summary "项目评审" --start 2026-08-12T15:00:00+08:00 --end 2026-08-12T16:00:00+08:00
```

## Design

All conversational channels use the same CLI and the same profile-scoped
OAuth token. The reminder is a Hermes `no-agent` cron job (`every 5m`,
`deliver=all`) and never calls an LLM. The CLI re-executes itself in Hermes'
managed virtualenv when launched by a channel's system Python, so callers do
not need to know where Google dependencies are installed.

Creating, updating, or deleting events must be confirmed in conversation
before the CLI is invoked.

## Security

Never commit `google_token.json`, `google_client_secret.json`, or the state
directory. The installer enforces `600` on credential files when present and
`700` on the state directory.
