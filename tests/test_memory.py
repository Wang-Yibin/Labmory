"""Exercise public entry points against disposable projects."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "new project"
        self.mem = self.project / "Labmory"

    def cli(self, command, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "scripts" / f"{command}_memory.py", *args],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        return result.stdout

    def test_clean_start(self):
        self.cli("check", ROOT / "template")
        self.cli("init", self.project, "--dry-run")
        self.assertFalse(self.project.exists())
        for name in ("数学理论", "社会调查", "计算机视觉"):
            path = self.project / name
            self.cli("init", path, "--date", "2026-01-01")
            self.assertIn(name, (path / "AGENTS.md").read_text())
            self.assertIn("2026-01-01", (path / "Labmory/01_project/goals.md").read_text())
            self.assertNotIn("[WARN]", self.cli("check", path))

    def test_preference_limits_warn_without_changing_user_content(self):
        self.cli("init", self.project)
        prefs = self.mem / "06_collaboration/preferences.md"
        for body, warn in [("短行\n" * 20, False), ("短行\n" * 21, True),
                           ("字" * 600, False), ("字" * 601, True)]:
            prefs.write_text(body)
            report = self.cli("check", self.project)
            self.assertEqual("preferences.md exceeds" in report, warn)
            self.assertEqual(prefs.read_text(), body)

    def test_gitignore(self):
        self.project.mkdir()
        ignore = self.project / ".gitignore"
        original = b"*.tmp\r\n# user rules"
        ignore.write_bytes(original)
        self.assertIn(".gitignore", self.cli("init", self.project, "--dry-run"))
        self.assertEqual(ignore.read_bytes(), original)
        self.cli("init", self.project)
        expected = original + b"\r\n/Labmory/\r\n/.labmory-backup-*/\r\n"
        self.assertEqual(ignore.read_bytes(), expected)
        self.cli("init", self.project, "--force")
        self.assertEqual(ignore.read_bytes(), expected)

    def test_preserve_instructions_and_backup(self):
        self.project.mkdir()
        agents = self.project / "AGENTS.md"
        merge = self.project / "AGENTS.labmory.md"
        agents.write_text("personal")
        merge.write_text("draft")
        self.cli("init", self.project, code=1)
        self.assertFalse(self.mem.exists())
        self.assertEqual(merge.read_text(), "draft")
        merge.unlink()
        self.cli("init", self.project)
        self.assertIn("manual merge", self.cli("check", self.project))
        notes = self.mem / "03_insights/ideas.md"
        notes.write_text("valuable idea")
        self.cli("init", self.project, code=1)
        self.cli("init", self.project, "--force", "--dry-run")
        self.assertEqual(notes.read_text(), "valuable idea")
        self.cli("init", self.project, "--force")
        backup, = self.project.glob(".labmory-backup-*")
        self.assertEqual((backup / notes.relative_to(self.project)).read_text(), "valuable idea")
        self.assertEqual(agents.read_text(), "personal")

    def test_unsafe_paths(self):
        self.cli("init", ROOT / "template", "--dry-run", "--force", code=1)
        self.mem.mkdir(parents=True)
        (self.mem / "09_paper").symlink_to(self.project.parent, target_is_directory=True)
        self.cli("init", self.project, "--force", code=1)
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_structure_errors_and_warnings(self):
        self.cli("init", self.project)
        (self.project / "INDEX.md").write_text("other index")
        extra = self.mem / "other.md"
        extra.write_text("[lost](missing.md) {{INIT_DATE}}")
        report = self.cli("check", self.project, code=1)
        for label in ("Orphan", "Broken link", "Unresolved"):
            self.assertIn(label, report)
        extra.unlink()
        (self.mem / "07_progress/current_state.md").write_text("字" * 2001)
        self.assertIn("[WARN]", self.cli("check", self.mem))

    def test_claim_to_archived_counterexample(self):
        self.cli("init", self.project)
        index = (self.mem / "INDEX.md").read_bytes()
        topic = self.mem / "04_experiments"
        archive = topic / "archive_first.md"
        raw = self.project / "result.txt"
        raw.write_text("negative")
        original = "2026-01-02 EXP-003 否定 HYP-001 [原始数据](../../result.txt)"
        archive.write_text(original)
        (topic / "experiments.md").write_text("[EXP-003](archive_first.md)")
        (topic / "evidence.md").write_text("CL-001 撤回 [EXP-003](archive_first.md)")
        self.cli("check", self.mem)
        self.assertEqual(index, (self.mem / "INDEX.md").read_bytes())
        self.assertEqual(archive.read_text(), original)
        raw.unlink()
        self.assertIn("result.txt", self.cli("check", self.mem, code=1))
