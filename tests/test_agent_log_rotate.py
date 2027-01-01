# -*- coding: utf-8 -*-
"""Regression tests for scripts/agent_log_rotate.py (issue #2)."""
import datetime
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "agent_log_rotate.py"
SKILL_SCRIPT = REPO_ROOT / "skill" / "shisan-xinuo-workflow" / "scripts" / "agent_log_rotate.py"


class TestAgentLogRotate(unittest.TestCase):
    def _run_rotate(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=str(REPO_ROOT),
        )

    def test_default_archive_uses_entry_months_not_hardcoded_2026_09(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "agent-log.md"
            log.write_text(
                "# agent-log\n\n## 教训区\n- ok\n\n## 流水区\n"
                "- [2026-10-05] oct entry 1\n"
                "- [2026-10-20] oct entry 2\n"
                "- [2026-11-01] nov entry 1\n"
                "- [2026-11-02] nov entry 2\n"
                "- [2026-11-03] nov entry 3\n",
                encoding="utf-8",
            )
            res = self._run_rotate("--log", str(log), "--flow-max", "2", "--apply")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((Path(td) / "agent-log-archive-2026-09.md").exists())
            oct_arch = Path(td) / "agent-log-archive-2026-10.md"
            nov_arch = Path(td) / "agent-log-archive-2026-11.md"
            self.assertTrue(oct_arch.exists(), f"missing {oct_arch}: {res.stdout}")
            self.assertTrue(nov_arch.exists(), f"missing {nov_arch}: {res.stdout}")
            self.assertIn("oct entry 1", oct_arch.read_text(encoding="utf-8"))
            self.assertIn("oct entry 2", oct_arch.read_text(encoding="utf-8"))
            self.assertIn("nov entry 1", nov_arch.read_text(encoding="utf-8"))
            self.assertNotIn("nov entry 1", oct_arch.read_text(encoding="utf-8"))

    def test_default_archive_falls_back_to_current_month_for_undated_entries(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "agent-log.md"
            log.write_text(
                "# agent-log\n\n## 流水区\n"
                "- undated entry 1\n"
                "- undated entry 2\n"
                "- undated entry 3\n",
                encoding="utf-8",
            )
            res = self._run_rotate("--log", str(log), "--flow-max", "1", "--apply")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            cur_month = datetime.datetime.now().strftime("%Y-%m")
            expected = Path(td) / f"agent-log-archive-{cur_month}.md"
            self.assertTrue(expected.exists(), f"missing {expected}: {res.stdout}")
            self.assertIn("undated entry 1", expected.read_text(encoding="utf-8"))
            if cur_month != "2026-09":
                self.assertFalse((Path(td) / "agent-log-archive-2026-09.md").exists())

    def test_explicit_archive_overrides_monthly_default(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "agent-log.md"
            custom = Path(td) / "custom-archive.md"
            log.write_text(
                "# agent-log\n\n## 流水区\n"
                "- [2026-10-05] oct entry\n"
                "- [2026-11-01] nov entry\n"
                "- [2026-11-02] keep entry\n",
                encoding="utf-8",
            )
            res = self._run_rotate("--log", str(log), "--archive", str(custom), "--flow-max", "1", "--apply")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue(custom.exists())
            content = custom.read_text(encoding="utf-8")
            self.assertIn("oct entry", content)
            self.assertIn("nov entry", content)
            self.assertFalse((Path(td) / "agent-log-archive-2026-10.md").exists())
            self.assertFalse((Path(td) / "agent-log-archive-2026-11.md").exists())

    def test_skill_copy_matches_root_script(self):
        root_text = SCRIPT.read_text(encoding="utf-8")
        skill_lines = SKILL_SCRIPT.read_text(encoding="utf-8").splitlines(keepends=True)
        self.assertTrue(skill_lines[0].startswith("# 分发副本："))
        self.assertEqual("".join(skill_lines[1:]), root_text)


if __name__ == "__main__":
    unittest.main()
