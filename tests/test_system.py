import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install

SKILL = ROOT/"skills/blender-production"
CHECK = SKILL/"scripts/check_delivery.py"
INSPECT = SKILL/"scripts/inspect_scene.py"
BL = os.environ.get("BLENDER_BIN") or shutil.which("blender")


def run(args, expected=0, cwd=None):
    p = sp.run(args, cwd=cwd, stdout=sp.PIPE, stderr=sp.STDOUT, timeout=120)
    out = p.stdout.decode("utf8", errors="replace")
    if p.returncode != expected:
        raise AssertionError(f"{p.returncode}, expected {expected}\n{out[-1400:]}")
    return out


class Temp(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="bps test ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base/"codex home"
        self.home.mkdir()
        self.project = self.base/"测试项目"
        self.project.mkdir()

    def setup_command(self, *args, expect=0):
        return run([sys.executable, "-X", "utf8", ROOT/"install.py", "--codex-home", self.home,
                    "--project", self.project, *args], expected=expect, cwd=self.project)


class Installation(Temp):
    def test_portable_repeat_and_rollback(self):
        prior = b"# existing\r\nKeep this\r\n"
        entry = self.home/"AGENTS.md"
        entry.write_bytes(prior)
        state = self.project/"PROJECT_STATE.md"
        state.write_bytes(b"User state")
        self.setup_command("--dry-run")
        self.assertEqual(entry.read_bytes(), prior)
        self.assertFalse((self.home/"skills").exists())
        line = self.setup_command()
        key = re.search(r"Backup ID: ([\d-]+)", line).group(1)
        self.assertEqual(len(list((self.home/"skills").glob("*/SKILL.md"))), 97)
        self.assertTrue(entry.read_bytes().startswith(prior))
        self.assertEqual(state.read_bytes(), b"User state")
        self.setup_command("--check")
        self.setup_command()
        self.assertEqual(entry.read_text("utf8").count(install.BEGIN), 1)
        self.setup_command("--rollback", key)
        self.assertEqual(entry.read_bytes(), prior)
        self.assertEqual(state.read_bytes(), b"User state")
        self.assertFalse((self.project/"AGENTS.md").exists())
        self.assertFalse(list((self.home/"skills").glob("*/SKILL.md")))

    def test_conflict_and_rollback_guard(self):
        p = self.home/"skills/blender-production/SKILL.md"
        p.parent.mkdir(parents=True)
        p.write_bytes(b"local edit")
        self.setup_command(expect=1)
        self.assertEqual(p.read_bytes(), b"local edit")
        self.assertFalse((self.home/"AGENTS.md").exists())
        p.unlink()
        key = re.search(r"Backup ID: ([\d-]+)", self.setup_command()).group(1)
        p.write_bytes(b"local edit")
        self.setup_command("--rollback", key, expect=1)
        self.assertEqual(p.read_bytes(), b"local edit")
        self.assertTrue((self.project/"AGENTS.md").exists())

    def test_upgrade_owned_file_keep_user_outside_block(self):
        self.setup_command()
        p = self.home/"skills/blender-production/SKILL.md"
        original = p.read_bytes()
        entry = self.home/"AGENTS.md"
        entry.write_bytes(entry.read_bytes() + b"\nUser note\n")
        files = install.payload()
        files["skills/blender-production/SKILL.md"] += b"\nNew release\n"
        with patch.object(install, "payload", return_value=files):
            plan = install.plan(self.home, self.project)
            self.assertEqual(len(plan), 2)
            install.apply(plan)
        self.assertEqual(p.read_bytes(), original + b"\nNew release\n")
        self.assertTrue(entry.read_bytes().endswith(b"User note\n"))

    def test_concurrent_edit_undo(self):
        a, b = self.project/"a", self.project/"b"
        a.write_bytes(b"old")
        b.write_bytes(b"user")
        with self.assertRaises(ValueError):
            install.apply({a:(b"old", b"new"), b:(None, b"new")})
        self.assertEqual(a.read_bytes(), b"old")
        self.assertEqual(b.read_bytes(), b"user")

    def test_traversal_and_overrides(self):
        for rel in ("../x", "/tmp/x", "C:/tmp/x", r"a\b"):
            with self.assertRaises(ValueError):
                install.target(self.home, rel)
        (self.home/"AGENTS.override.md").write_bytes(b"My override")
        self.setup_command(expect=1)
        self.assertFalse((self.home/"skills").exists())

    def test_relative_references(self):
        for f in (ROOT/"skills").rglob("*.md"):
            s = f.read_text(encoding="utf8")
            self.assertNotRegex(s, r"(?i)[a-z]:[\\/](users|steamLibrary|codex)[\\/]")
            for key in re.findall(r"\]\(([^)]+)\)", s):
                if not key.startswith(("http:", "https:", "#")):
                    self.assertTrue((f.parent/key.split("#")[0]).is_file(), (f, key))

    def test_integrity(self):
        dep = self.project/"dependencies"
        shutil.copytree(ROOT/"dependencies", dep)
        with (dep/"blender-skills.zip").open("ab") as f:
            f.write(b"broken")
        with patch.object(install,"ROOT",self.project), self.assertRaises(ValueError):
            install.payload()


@unittest.skipUnless(BL, "set BLENDER_BIN for Blender integration")
class Blender(Temp):
    def examine(self, name, *args, expected=0):
        report = self.project/(name+".json")
        run([BL, "-b", "--factory-startup", "--disable-autoexec", self.project/(name+".blend"),
             "--python-exit-code", "7", "--python", INSPECT, "--", "--out", report, *args], expected)
        return report

    def test_shared_material_and_bad_geometry(self):
        run([BL, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "7",
             "--python", ROOT/"tests/fixture.py", "--", self.project])
        original = (self.project/"before.blend").read_bytes()
        before = self.examine("before", "--closed", "--strict")
        both = self.examine("both", "--closed")
        left = self.examine("left", "--closed")
        bad = self.examine("bad", "--closed", "--strict", expected=7)
        self.assertEqual(original, (self.project/"before.blend").read_bytes())
        self.assertEqual(json.loads(before.read_bytes())["summary"]["meshes"], 2)
        flags = [x[1] for x in json.loads(bad.read_bytes())["issues"]]
        self.assertIn("boundary", flags)
        self.assertIn("zero_area", flags)
        self.assertTrue(json.loads(bad.read_bytes())["missing"])
        args = ["--before", before, "--expect", "Left", "materials"]
        def check(p, *rest, expected=0):
            return json.loads(run([sys.executable,CHECK,p,*rest],expected))
        self.assertFalse(check(left, *args)["unexpected"])
        self.assertIn(["objects","Right","materials"],check(both,*args,expected=1)["unexpected"])
        self.assertTrue(check(before, *args, expected=1)["expected_but_unchanged"])
        self.assertTrue(check(left,*args,"--allow","Ghost","mesh",expected=1)["unknown_fields"])
        self.assertTrue(check(left,*args,"--file", self.project/"absent.png",expected=1)["absent_or_empty"])
        self.assertTrue(check(bad,expected=1)["issues"])
        wrong = json.loads(left.read_bytes())
        wrong["blender"] = "other"
        left.write_bytes(install.encode(wrong))
        run([sys.executable, CHECK, left, *args], expected=1)


if __name__ == "__main__":
    unittest.main()
