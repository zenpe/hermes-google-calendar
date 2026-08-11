#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${HERMES_HOME:-}" ]]; then
  HERMES_HOME="${REPO_DIR%%/.hermes/*}"
  if [[ "$HERMES_HOME" == "$REPO_DIR" ]]; then
    HERMES_HOME="$HOME/.hermes"
  else
    HERMES_HOME="$HERMES_HOME/.hermes"
  fi
  export HERMES_HOME
fi

mkdir -p "$HERMES_HOME/scripts" "$HERMES_HOME/skills/google-calendar" "$HERMES_HOME/state"
chmod 700 "$HERMES_HOME/state"
cp "$REPO_DIR/scripts/google_calendar.py" "$HERMES_HOME/scripts/google_calendar.py"
cp "$REPO_DIR/scripts/google_calendar_reminder.py" "$HERMES_HOME/scripts/google_calendar_reminder.py"
cp "$REPO_DIR/skill/SKILL.md" "$HERMES_HOME/skills/google-calendar/SKILL.md"
chmod 700 "$HERMES_HOME/scripts/google_calendar.py" "$HERMES_HOME/scripts/google_calendar_reminder.py"

if [[ -f "$HERMES_HOME/google_token.json" ]]; then chmod 600 "$HERMES_HOME/google_token.json"; fi
if [[ -f "$HERMES_HOME/google_client_secret.json" ]]; then chmod 600 "$HERMES_HOME/google_client_secret.json"; fi

printf 'Installed Hermes Google Calendar into %s\n' "$HERMES_HOME"
printf 'Next: ensure Google OAuth is authorized, then create/update the reminder Cron:\n'
printf '  hermes cron create "every 5m" --name "Google 日历提醒" --script google_calendar_reminder.py --no-agent --deliver all\n'
