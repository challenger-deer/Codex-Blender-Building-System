import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install


class Clients(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="建模 test ")
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.project = self.base/"项目"
        self.project.mkdir()

    def invoke(self, *args, agent="all", code=0):
        p = subprocess.run([sys.executable, "-X", "utf8", ROOT/"install.py", "--agent", agent,
                            "--root", self.base, "--project", self.project, *args],
                           capture_output=True, encoding="utf8", timeout=60)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_full_install_and_rollback(self):
        prior = self.project/"CLAUDE.md"
        prior.write_bytes(b"# Personal\r\n")
        state = self.project/"PROJECT_STATE.md"
        state.write_bytes(b"Shared asset")
        self.invoke("--dry-run")
        self.assertEqual(list(self.base.iterdir()), [self.project])
        key = re.search(r"Backup ID: ([\d-]+)", self.invoke()).group(1)
        self.invoke("--check")
        self.assertNotIn("Backup ID:", self.invoke())
        for agent, spec in install.AGENTS.items():
            home = self.base/spec.folder
            self.assertEqual(len(list((home/"skills").glob("*/SKILL.md"))), 97)
            entry = (home/install.ENTRY).read_text("utf8")
            self.assertIn("runtime.py", entry)
            rule = (self.project/spec.project_rule).read_text("utf8")
            self.assertEqual(rule.count("## Blender 项目约定"), 1)
            if spec.global_rule:
                self.assertIn(spec.folder, (home/spec.global_rule).read_text("utf8"))
            else:
                self.assertTrue(rule.startswith("---\nalwaysApply: true\n---"))
                self.assertIn(".workbuddy", entry)
            for ref in ["blender-production/references/tools.md", "chinese-rural-architecture/references/checks.md"]:
                text = (home/"skills"/ref).read_text("utf8")
                self.assertIn(spec.folder, text)
                if agent != "codex":
                    self.assertNotIn("CODEX_HOME", text)
            self.assertTrue((home/"skills/chinese-rural-architecture/scripts/check_views.py").is_file())
            self.assertTrue((home/"skills/archviz/SKILL.md").is_file())
            self.assertTrue((home/"skills/unity-export/SKILL.md").is_file())
        self.assertEqual(state.read_bytes(), b"Shared asset")
        self.invoke("--rollback", key, agent="codex", code=1)
        self.invoke("--rollback", key)
        self.assertEqual(prior.read_bytes(), b"# Personal\r\n")
        self.assertEqual(state.read_bytes(), b"Shared asset")
        self.assertFalse((self.project/"AGENTS.md").exists())
        self.assertFalse(list(self.base.glob(".*/skills/*/SKILL.md")))

    def test_conflict_in_last_agent_blocks_everyone(self):
        conflict = self.project/install.AGENTS["workbuddy"].project_rule
        conflict.parent.mkdir(parents=True)
        conflict.write_bytes(b"custom")
        self.assertIn("Local changes", self.invoke(code=1))
        self.assertEqual(list(self.base.iterdir()), [self.project])
        self.assertEqual(conflict.read_bytes(), b"custom")

    def test_auto_and_single_agent(self):
        (self.base/".dsh").mkdir()
        self.invoke(agent="auto")
        self.assertTrue((self.base/".dsh"/install.ENTRY).is_file())
        self.assertFalse((self.base/".codex").exists())
        self.invoke(agent="claude")
        self.invoke(agent="dsh")
        self.invoke(agent="workbuddy")
        self.invoke(agent="codex")
        self.invoke("--check")
        self.assertEqual((self.project/"AGENTS.md").read_text("utf8").count(install.BEGIN), 1)

    def test_mcp_helper(self):
        server = self.base/"mock server.py"
        server.write_text("""
import sys, json
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    result = {}
    if msg["method"] == "tools/list":
        result = {"tools":[{"name":"get_scene_info"},{"name":"list_instances"}]}
    if msg["method"] == "tools/call":
        assert msg["params"] == {"name":"get_scene_info", "arguments":{"instance":"abc"}}
        result = {"content":[{"type":"text", "text":json.dumps({"object_count":3})}]}
    print(json.dumps({"jsonrpc":"2.0", "id":msg["id"], "result":result}), flush=True)
""", encoding="utf8")
        self.invoke("--mcp", sys.executable, "--mcp-script", server, agent="workbuddy")
        self.invoke("--check", agent="workbuddy")
        home = self.base/".workbuddy"
        cmd = [sys.executable, "-X", "utf8", home/"skills/blender-production/scripts/runtime.py", "get_scene_info"]
        err = subprocess.run(cmd, capture_output=True, timeout=35)
        self.assertNotEqual(err.returncode, 0)
        self.assertIn(b"--instance", err.stderr)
        out = subprocess.check_output([*cmd, "--instance", "abc"], timeout=35)
        self.assertEqual(json.loads(out)["object_count"], 3)
        (home/install.RUNTIME).write_bytes(b"{}")
        self.invoke(agent="workbuddy", code=1)


    def test_bundled_blender_session(self):
        import os
        import shutil
        blender = os.environ.get("BLENDER_BIN") or shutil.which("blender")
        if not blender:
            self.skipTest("set BLENDER_BIN for bundled session test")
        self.invoke("--blender", blender, agent="claude")
        scripts = self.base/".claude/skills/blender-production/scripts"
        driver = self.base/"driver.py"
        driver.write_text("""
import runpy, time, sys
session = runpy.run_path(sys.argv[-1])
for i in range(400):
    session["poll"]()
    if (session["ROOT"]/"stop").exists():
        break
    time.sleep(.05)
session["close"]()
""", encoding="utf8")
        root = self.base/"ipc"
        env = dict(os.environ, BLENDER_PRODUCTION_LIVE=str(root))
        proc = subprocess.Popen([blender, "-b", "--factory-startup", "--disable-autoexec",
                                 "--python-exit-code", "7", "--python", driver, "--", scripts/"live_scene.py"],
                                env=env, stdout=subprocess.DEVNULL)

        def query(*args):
            return json.loads(subprocess.check_output([sys.executable, "-X", "utf8", scripts/"runtime.py",
                                                       *args, "--local"], env=env, timeout=15))
        try:
            import time
            for _ in range(120):
                if list(root.glob("*/ready")) or proc.poll() is not None:
                    break
                time.sleep(.1)
            rows = query("list_instances")
            self.assertEqual(len(rows), 1)
            args = ["--instance", rows[0]["instance"]]
            info = query("get_scene_info", *args)
            items = query("list_objects", *args)
            self.assertGreater(info["object_count"], 0)
            self.assertEqual(len(items["objects"]), info["object_count"])
            self.assertFalse(info["dirty"])
        finally:
            if root.exists():
                (root/"stop").touch()
            proc.wait(timeout=30)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(query("list_instances"), [])
