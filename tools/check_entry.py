"""Check fresh Codex prompt assembly without sending a request or printing the prompt."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def check(exe, project, global_only):
    cmd = [exe, "debug", "prompt-input", "请制作一架民航飞机的静态展示模型。"]
    r = subprocess.run(cmd, cwd=project, capture_output=True, timeout=60)
    if r.returncode:
        raise RuntimeError("Codex debug prompt-input failed. Check installed CLI and project trust.")
    text = json.dumps(json.loads(r.stdout), ensure_ascii=False).replace("\\\\", "/")
    required = ["Blender 建模与交付", "blender-production/SKILL.md",
                "vehicle-artist/SKILL.md", "chinese-rural-architecture/SKILL.md"]
    if not global_only:
        required.append("Blender 项目约定")
    missing = [x for x in required if x not in text]
    print("Missing:" if missing else "Prompt discovery OK:", missing or required)
    return int(bool(missing))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--codex", default=shutil.which("codex.exe" if os.name == "nt" else "codex"))
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--global-only", action="store_true")
    opts = p.parse_args()
    if not opts.codex:
        p.error("Pass the path to the Codex executable with --codex")
    sys.exit(check(opts.codex, opts.project.resolve(strict=True), opts.global_only))
