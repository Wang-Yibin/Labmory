"""Exercise public entry points against disposable projects."""
import os
from pathlib import Path
import re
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

    def cli(self, command, *args, code=0, env=None):
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "scripts" / f"{command}_memory.py", *args],
            env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        return result.stdout

    def test_upgrade_and_privacy_warnings(self):
        self.assertIn("reconstruction.md", self.cli("init", self.project))
        self.assertIn("merge changes manually", self.cli("init", self.project, code=1))
        (self.mem / "query_memory.py").unlink()
        ignore = self.project / ".gitignore"
        ignore.write_text("/Labmory/\n!/Labmory/\n")
        report = self.cli("check", self.project)
        for key in ("query_memory.py", "/Labmory/", "/.labmory-backup-*/"):
            self.assertIn(key, report)
        self.assertEqual(ignore.read_text(), "/Labmory/\n!/Labmory/\n")

    def test_nested_experiments_and_archive(self):
        for lang in ("zh", "en"):
            project = self.project / lang
            self.cli("init", project, "--lang", lang)
            d = project / "Labmory/04_experiments"
            root = d / "experiments.md"
            with root.open("a") as stream:
                stream.write("\n[G01](G01.md) [G02](G02.md)\n")
            (d / "G01.md").write_text("A / trial EXP-001 [See G02](G02.md)")
            (d / "G02.md").write_text("[G07](G07.md) [EXP-001](G01.md)")
            (d / "G07.md").write_text("[Parent](G02.md) [G08](G08.md)")
            leaf = d / "G08.md"
            leaf.write_text("B / trial EXP-002 [EXP-003](archive_B.md)\n" + "row\n" * 299)
            (d / "archive_B.md").write_text("EXP-003 B / trial [Back](G08.md)")
            self.assertNotIn("[WARN]", self.cli("check", project))
            with leaf.open("a") as stream:
                stream.write("[Other](other.md)\n")
            (d / "other.md").write_text("Unrelated note")
            report = self.cli("check", project, code=1)
            self.assertIn("G08.md exceeds 300", report)
            self.assertIn("Orphan", report)
            self.assertIn("other.md", report)

    def test_group_link_failures(self):
        self.cli("init", self.project, "--lang", "zh")
        d = self.mem / "04_experiments"
        for root, first, second, error in [
            ("[G01](G01.md) [G02](G02.md)", "[G02](G02.md)", "", "Multiple parents"),
            ("[See G01](G01.md)", "[G02](G02.md)", "[G01](G01.md)", "cycle"),
            ("[G01](G01.md)", "[See G02](G02.md)", "", "Missing parent"),
            ("[G01](G01.md)", "[G02](G01.md)", "", "Invalid child"),
            ("[G01](G01.md)", "[G02](G02.md)", "[G03](G03.md)", "Broken link"),
        ]:
            with self.subTest(error=error):
                (d / "experiments.md").write_text(root)
                (d / "G01.md").write_text(first)
                (d / "G02.md").write_text(second)
                self.assertIn(error, self.cli("check", self.project, code=1))

    def test_clean_start(self):
        self.cli("check", ROOT / "template" / "zh")
        self.cli("init", self.project, "--dry-run")
        self.assertFalse(self.project.exists())
        for name in ("数学理论", "社会调查", "计算机视觉"):
            path = self.project / name
            self.cli("init", path, "--date", "2026-01-01")
            self.assertIn(name, (path / "AGENTS.md").read_text())
            self.assertIn("2026-01-01", (path / "Labmory/01_project/goals.md").read_text())
            self.assertNotIn("[WARN]", self.cli("check", path))

    def test_limits_follow_deployed_language(self):
        for lang, agents_limit, prefs_limit, locale in [
            ("zh", 2500, 600, "en_US"), ("en", 3500, 1000, "zh_CN")
        ]:
            project = self.project / lang
            env = dict(os.environ, LC_ALL=locale)
            self.cli("init", project, "--lang", lang, "--name", "Project " * 12)
            agents = project / "AGENTS.md"
            prefs = project / "Labmory/06_collaboration/preferences.md"
            with agents.open("a") as stream:
                stream.write("\nBuild instructions: run the project test suite.\n")
            self.assertNotIn("[WARN]", self.cli("check", project, env=env))
            for file, limit, lines in [(agents, agents_limit, 50), (prefs, prefs_limit, 30)]:
                original = file.read_text()
                for n in (limit, limit + 1):
                    body = original + "x" * (n - len(original))
                    file.write_text(body)
                    report = self.cli("check", project, env=env)
                    self.assertEqual("exceeds" in report, n > limit, report)
                    self.assertEqual(file.read_text(), body)
                for n in (lines, lines + 1):
                    file.write_text(original + "\n" * (n - len(original.splitlines())))
                    report = self.cli("check", project, env=env)
                    self.assertEqual("exceeds" in report, n > lines, report)
                file.write_text(original)

    def test_template_parity(self):
        zh, en = ROOT / "template" / "zh", ROOT / "template" / "en"
        def manifest(root):
            return {file.relative_to(root): sorted(re.findall(
                r"\]\(([^)]+)\)|({{[A-Z_]+}})", file.read_text()))
                for file in root.rglob("*.md")}
        self.assertEqual(manifest(zh), manifest(en))
        for root in (zh, en):
            self.assertNotIn("[WARN]", self.cli("check", root))
        for file in en.rglob("*.md"):
            self.assertNotRegex(file.read_text(), r"[一-鿿]")

    def test_language_selection(self):
        for i, (lang, messages, all_locale, override, expected) in enumerate([
            ("zh_CN.UTF-8", "", "", None, "en"),
            ("en_US", "zh-TW", "zh_CN", None, "en"),
            ("zh_CN", "zh_CN", "C", None, "en"),
            ("", "", "", None, "en"),
            ("de_DE", "", "", None, "en"),
            ("zh_CN", "", "", "en", "en"),
            ("en_US", "", "", "zh", "zh"),
        ]):
            path = self.project / str(i)
            env = dict(os.environ, LANG=lang, LC_MESSAGES=messages, LC_ALL=all_locale)
            args = [path, "--date", "2027-01-02"] + (["--lang", override] if override else [])
            preview = self.cli("init", *args, "--dry-run", env=env)
            self.assertIn(f"lang={expected}", preview)
            self.assertFalse(path.exists())
            self.cli("init", *args, env=env)
            source = ROOT / "template" / expected
            files = {p.relative_to(path) for p in path.rglob("*.md")}
            self.assertEqual(files, {p.relative_to(source) for p in source.rglob("*.md")})
            for f in files:
                content = (source / f).read_text(encoding="utf-8")
                rendered = content.replace("{{PROJECT_NAME}}", path.name).replace(
                    "{{INIT_DATE}}", "2027-01-02")
                self.assertEqual((path / f).read_text(encoding="utf-8"), rendered)
            self.assertNotIn("[WARN]", self.cli("check", path))
        self.cli("init", self.project / "bad", "--lang", "bad", code=2)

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
