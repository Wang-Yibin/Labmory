"""Exercise the standalone reader in projects created by the public installer."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class QueryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "new study"
        self.mem = self.project / "Labmory"
        self.q = self.mem / "query_memory.py"
        self.init("--lang", "zh")
        self.d = self.mem / "04_experiments"
        with (self.d / "experiments.md").open("a") as f:
            f.write("\n[G01](G01.md)\n")
        (self.d / "G01.md").write_text("# Phase A\nsummary\n[G02](G02.md)\n")
        (self.d / "G02.md").write_text(
            "# Phase B\n[Raw](../../runs/) `{run}/result.json`\n"
            "| ID | run | Result |\n|---|---|---|\n"
            "| EXP-001 | r1 | a,b |\n| EXP-0010 | r2 | other |\n"
        )
        (self.d / "archive_a.md").write_text("## HYP-020\nOld test EXP-001\n## HYP-021\nno\n")
        (self.d / "evidence.md").write_text("## CL-001\n[HYP-020](archive_a.md) EXP-001\n")

    def init(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", ROOT / "scripts/init_memory.py",
                                 self.project, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)

    def query(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", self.q, *args],
                           cwd=self.project.parent, capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        return p

    def test_deploy_and_protect(self):
        self.assertEqual(self.q.read_bytes(), (ROOT / "scripts/query_memory.py").read_bytes())
        self.init("--force", "--lang", "en")
        self.assertIn("04_experiments", self.query("tree").stdout)
        self.q.unlink()
        source = self.project / "keep"
        source.write_text("unchanged")
        self.q.symlink_to(source)
        self.init("--force", code=1)
        self.assertEqual(source.read_text(), "unchanged")

    def test_summary_and_table(self):
        self.assertIn("    G02 Phase B", self.query("tree").stdout)
        self.assertNotIn("EXP-001", self.query("get", "G02").stdout)
        p = self.query("group", "G02", "--format", "csv", "--limit", "1")
        self.assertIn("next: --offset 1", p.stderr)
        self.assertEqual(list(csv.reader(p.stdout.splitlines()))[1], ["EXP-001", "r1", "a,b"])
        self.assertIn("EXP-0010", self.query("group", "G02", "--offset", "1").stdout)
        self.query("group", "../other", code=2)
        self.query("tree", "--limit", "0", code=2)

    def test_experiments_overview(self):
        for name in ("experiments", "EXPERIMENTS", "Experiments"):
            result = self.query("get", name).stdout
            self.assertIn("04_experiments/experiments.md:1", result)
            self.assertIn("实验总览", result)
            self.assertNotIn("fallback", result)
            self.assertNotIn("子组链接", result)
            self.assertNotIn("G01.md", result)
        self.assertIn("G01.md", self.query("links", "experiments").stdout)

    def test_full_ids_in_parallel_citations(self):
        with (self.d / "experiments.md").open("a") as f:
            f.write("\n|ID|Claims|\n|---|---|\n"
                    "| EXP-007 | [CL-001](evidence.md)、[CL-002](evidence.md) |\n")
        with (self.d / "evidence.md").open("a") as f:
            f.write("See CL-001、CL-002\n")
        forward = self.query("links", "EXP-007").stdout
        self.assertIn("CL-001 CL-002", forward)
        reverse = self.query("links", "CL-002", "--reverse").stdout
        self.assertIn("experiments.md:", reverse)
        self.assertIn("evidence.md:", reverse)

    def test_get_fallback_only_for_non_ids(self):
        args = ("Old test", "--scope", "archive", "--limit", "1")
        fallback = self.query("get", *args).stdout
        self.assertEqual(fallback, "[fallback: non-ID -> search]\n" + self.query("search", *args).stdout)
        self.assertIn("archive_a.md", fallback)
        self.assertTrue(self.query("get", "EXP-999").stdout.startswith("0-0/0"))
        self.query("get", "  ", code=2)
        self.query("links", "Old test", code=2)

    def test_group_case_and_default_page(self):
        with (self.d / "G02.md").open("a") as f:
            for i in range(29):
                f.write(f"| EXP-{100+i} | r{i} | pending |\n")
        first = self.query("group", "g02").stdout
        self.assertEqual(first, self.query("group", "G02", "--limit", "30").stdout)
        self.assertIn("1-30/31 remaining=1 next: --offset 30", first)
        self.assertIn("EXP-128", self.query("group", "g02", "--offset", "30").stdout)
        self.assertEqual(self.query("group", "experiments").stdout,
                         self.query("group", "EXPERIMENTS").stdout)

    def test_record_and_archive(self):
        out = self.query("get", "EXP-001").stdout
        self.assertIn("runs/r1/result.json", out)
        self.assertNotIn("EXP-0010", out)
        self.assertIn("archive_a.md", out)
        self.assertNotIn("HYP-021", self.query("get", "HYP-020").stdout)
        self.assertIn("HYP-020", self.query("links", "CL-001").stdout)
        self.assertIn("evidence.md", self.query("links", "EXP-001", "--reverse").stdout)
        self.assertIn("G01.md", self.query("links", "G02", "--reverse").stdout)

    def test_blank_cells_and_unparsed_rows(self):
        with (self.d / "G02.md").open("a") as f:
            f.write("|EXP-002|r3||\n|EXP-003|wrong|\n")
        r = self.query("group", "G02", "--format", "csv")
        self.assertIn("Unparsed row", r.stderr)
        self.assertEqual(list(csv.reader(r.stdout.splitlines()))[-1], ["EXP-002", "r3", ""])
        self.assertIn("wrong", self.query("get", "EXP-003").stdout)
        with (self.d / "G02.md").open("a") as f:
            f.write("\n| A | B |\n|---|---|\n| C | D |\n")
        self.query("group", "G02", "--format", "csv", code=2)

    def test_links_and_paging_across_an_archive(self):
        out = self.query("links", "HYP-020", "--reverse").stdout
        self.assertIn("evidence.md", out)
        self.assertNotIn("HYP-021", out)
        result = self.query("search", "EXP-001", "--limit", "1", "--offset", "1")
        self.assertIn("2-2/", result.stdout)
        self.assertIn("next: --offset 2", result.stdout)

    def test_scope_paging_read_only(self):
        outside = self.project / "private.md"
        outside.write_text("old test hidden")
        (self.d / "linked.md").symlink_to(outside)
        snapshot = {p: p.read_bytes() for p in self.mem.rglob("*") if p.is_file()}
        out = self.query("search", "OLD", "test", "--scope", "experiments").stdout
        self.assertIn("archive_a.md", out)
        self.assertNotIn("hidden", out)
        self.assertIn("0-0/0", self.query("search", "absentXYZ").stdout)
        self.assertIn("next:", self.query("get", "EXP-001", "--limit", "1").stdout)
        self.assertEqual(snapshot, {p: p.read_bytes() for p in self.mem.rglob("*") if p.is_file()})
