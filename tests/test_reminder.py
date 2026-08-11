import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "scripts"))
import google_calendar_reminder as reminder


class ReminderTests(unittest.TestCase):
    def test_window_and_deduplication(self):
        now = datetime(2026, 8, 11, 14, 45, tzinfo=reminder.TZ)
        event = {
            "id": "e1",
            "summary": "测试",
            "start": "2026-08-11T15:00:00+08:00",
            "end": "2026-08-11T15:30:00+08:00",
            "status": "",
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(reminder, "HOME", root), \
                 patch.object(reminder, "STATE", root / "state.json"), \
                 patch.object(reminder, "datetime", type("Clock", (), {"now": staticmethod(lambda tz: now)})), \
                 patch.object(reminder.subprocess, "run", return_value=type("Result", (), {
                     "returncode": 0, "stdout": json.dumps([event]), "stderr": ""
                 })()):
                with patch("builtins.print") as output:
                    self.assertEqual(reminder.main(), 0)
                    self.assertIn("测试", output.call_args.args[0])
                with patch("builtins.print") as output:
                    self.assertEqual(reminder.main(), 0)
                    output.assert_not_called()


if __name__ == "__main__":
    unittest.main()
