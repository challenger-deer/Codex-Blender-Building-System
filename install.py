"""Offline installer for Blender Production System. Python 3.10+, stdlib only."""
import argparse
import hashlib
import io
import json
import os
import sys
import shutil
from dataclasses import dataclass
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
BEGIN = "<!-- blender-production:start -->"
END = "<!-- blender-production:end -->"


@dataclass(frozen=True)
class Agent:
    env: str
    folder: str
    global_rule: str | None
    project_rule: str


AGENTS = {
    "codex": Agent("CODEX_HOME", ".codex", "AGENTS.md", "AGENTS.md"),
    "claude": Agent("CLAUDE_CONFIG_DIR", ".claude", "CLAUDE.md", "CLAUDE.md"),
    "dsh": Agent("DSH_HOME", ".dsh", "AGENTS.md", "AGENTS.md"),
    "workbuddy": Agent("", ".workbuddy", None, ".codebuddy/rules/blender-production.md"),
}
ENTRY = "skills/blender-production/SKILL.md"
RUNTIME = "blender-production/runtime.json"


def sha(content):
    return hashlib.sha256(content).hexdigest() if content is not None else None


def encode(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def read(p):
    return p.read_bytes() if p.exists() else None


def target(base, key):
    rel = PurePosixPath(key)
    if rel.is_absolute() or ".." in rel.parts or ":" in key or "\\" in key or not rel.parts:
        raise ValueError("Unsafe relative path: " + key)
    p = base.joinpath(*rel.parts)
    if not p.resolve().is_relative_to(base):
        raise ValueError(f"Path escapes destination: {p}")
    for part in rel.parents:
        if (base / part).is_symlink():
            raise ValueError(f"Linked directory: {base / part}")
    if p.is_symlink():
        raise ValueError(f"Linked file: {p}")
    return p


def payload():
    deps = ROOT / "dependencies"
    lock = json.loads((deps / "lock.json").read_bytes())
    raw = (deps / "blender-skills.zip").read_bytes()
    if sha(raw) != lock["sha256"]:
        raise ValueError("Dependency archive failed verification")
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for name in z.namelist():
            if not name.endswith(".md") or "skills/" + name in files:
                raise ValueError(name)
            files["skills/" + name] = z.read(name)
    if len(files) != lock["files"] or sum(k.endswith("/SKILL.md") for k in files) != lock["skills"]:
        raise ValueError("Dependency counts disagree with lock")
    files["blender-production/third-party-license.txt"] = (deps / "LICENSE.blender-skills.txt").read_bytes()
    for f in sorted((ROOT / "skills").rglob("*")):
        if f.is_file() and f.suffix in {".py", ".md", ".yaml", ".json"}:
            key = f.relative_to(ROOT).as_posix()
            if key in files or f.is_symlink():
                raise ValueError("Duplicate or linked skill: " + key)
            files[key] = f.read_bytes()
    return files


def instructions(template, agent):
    body = (ROOT / "templates" / template).read_text("utf8").strip()
    if template == "global.md":
        spec = AGENTS[agent]
        location = f"~/{spec.folder}"
        if spec.env:
            location = f"{spec.env}（默认 {location}）"
        if agent == "codex":
            location = "Codex 主目录（CODEX_HOME，默认 ~/.codex）"
        body = body.replace("{{HOME}}", location)
    return body


def adapt(agent, runtime):
    files = payload()
    spec = AGENTS[agent]
    if agent != "codex":
        for key in list(files):
            if key.endswith("/agents/openai.yaml"):
                del files[key]
        for key in ("skills/blender-production/references/tools.md",
                    "skills/chinese-rural-architecture/references/checks.md"):
            text = files[key].decode()
            if spec.env:
                text = text.replace("CODEX_HOME", spec.env).replace(".codex", spec.folder)
            else:
                text = "\n".join("$homeDir = Join-Path $HOME '.workbuddy'" if line.startswith("$homeDir =")
                                  else line for line in text.split("\n"))
            files[key] = text.encode()
    # Desktop WorkBuddy discovers user skills. Do not assume a global AGENTS.md reader.
    if agent == "workbuddy":
        files[ENTRY] += ("\n" + instructions("global.md", agent) + "\n").encode()
    if runtime:
        files[RUNTIME] = encode(runtime)
    skills = [k for k in files if k.endswith("/SKILL.md")]
    if len(skills) != 97 or any(("name: " + k.split("/")[1] + "\n").encode()
                                not in files[k].replace(b"\r\n", b"\n") for k in skills):
        raise ValueError("Expected 97 named skill entries")
    return files


def merge(old, template, expected, agent="codex"):
    current = (old or b"").decode("utf-8")
    newline = "\r\n" if "\r\n" in current else "\n"
    block = "\n".join([BEGIN, instructions(template, agent), END])
    if BEGIN in current or END in current:
        if current.count(BEGIN) != 1 or current.count(END) != 1 or current.index(BEGIN) >= current.index(END):
            raise ValueError("Invalid managed markers: " + template)
        start, finish = current.index(BEGIN), current.index(END) + len(END)
        actual = current[start:finish].replace("\r\n", "\n")
        if actual != block and sha(actual.encode()) != expected:
            raise ValueError("Local changes to managed block: " + template)
        content = current[:start] + block.replace("\n", newline) + current[finish:]
    else:
        sep = "" if not current else (newline if current.endswith("\n") else newline * 2)
        content = current + sep + block.replace("\n", newline) + newline
    return content.encode(), sha(block.encode())


def plan(home, project, agent="codex", runtime=None):
    spec = AGENTS[agent]
    changes = {}
    store = target(home, "blender-production/installed.json")
    receipt = json.loads(read(store) or b"{}")
    prev = receipt.get("files", {})
    expected = json.loads((ROOT/"dependencies/previous.json").read_bytes())
    saved = read(target(home, RUNTIME))
    if RUNTIME in prev and sha(saved) != prev[RUNTIME]:
        raise ValueError("Local runtime configuration changed or missing: " + str(home))
    settings = json.loads(saved) if RUNTIME in prev else {}
    if runtime:
        settings.update(runtime)
    files = adapt(agent, settings)
    conflict = []
    def stage(p, content):
        old = read(p)
        if old != content:
            changes[p] = old, content
    for key, content in files.items():
        p = target(home, key)
        old = read(p)
        if old is not None and old.replace(b"\r\n", b"\n") == content.replace(b"\r\n", b"\n"):
            files[key] = old
            continue
        if old is not None and sha(old) not in {prev.get(key), expected.get(key)}:
            conflict.append(str(p))
            continue
        stage(p, content)
    if conflict:
        raise ValueError("Local files differ, no changes made:\n" + "\n".join(conflict))
    for key in set(prev) - set(files):
        print("Review retired file (left intact):", key)
    blocks = dict(receipt.get("blocks", {}))
    for base, template, rule in [(home, "global.md", spec.global_rule),
                                 (project, "AGENTS.md", spec.project_rule)]:
        if base is None or not rule:
            continue
        if rule == "AGENTS.md" and (base / "AGENTS.override.md").is_file() and (base / "AGENTS.override.md").stat().st_size:
            raise ValueError("Active override takes priority, merge explicitly: " + str(base))
        p = target(base, rule)
        if agent == "workbuddy":
            result = ("---\nalwaysApply: true\n---\n\n" + instructions("global.md", agent)
                      + "\n\n" + instructions(template, agent) + "\n").encode()
            marker = sha(result)
            if read(p) is not None and sha(read(p)) not in {marker, blocks.get(str(p))}:
                raise ValueError("Local changes to rule: " + str(p))
        else:
            result, marker = merge(read(p), template, blocks.get(str(p)), agent)
        if len(result) > 32768:
            raise ValueError("Guidance exceeds default size: " + str(p))
        blocks[str(p)] = marker
        stage(p, result)
    if project:
        state = target(project, "PROJECT_STATE.md")
        if not state.exists():
            stage(state, files["skills/blender-production/assets/PROJECT_STATE.md"])
    stage(store, encode({"files":{k:sha(v) for k,v in files.items()}, "blocks":blocks}))
    return changes


def replace(path, blob):
    if blob is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        out.write(blob)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def apply(changes):
    done = []
    try:
        for p, (old, new) in changes.items():
            if read(p) != old:
                raise ValueError("Concurrent change: " + str(p))
            replace(p, new)
            done.append(p)
            if read(p) != new:
                raise OSError("Verification failed: " + str(p))
    except BaseException:
        for p in reversed(done):
            old, new = changes[p]
            if read(p) == new:
                replace(p, old)
        raise


def backup(home, project, changes, key, group, members):
    directory = target(home, "blender-production/backups/" + key)
    directory.mkdir(parents=True, exist_ok=False)
    entries = []
    for i, (p, (old, new)) in enumerate(changes.items()):
        if old is not None:
            (directory / str(i)).write_bytes(old)
        entries.append({"path":str(p), "old":sha(old), "new":sha(new)})
    (directory / "manifest.json").write_bytes(encode({"entries":entries, "project":str(project), "group":group,
                                                     "members":members}))
    return key


def rollback(home, project, key, agent, group, members):
    spec = AGENTS[agent]
    if not key.replace("-", "").isdigit():
        raise ValueError("Expected a backup ID")
    folder = target(home, "blender-production/backups/" + key)
    data = json.loads((folder / "manifest.json").read_bytes())
    if data.get("group", "codex") != group:
        raise ValueError("Use the original --agent for rollback")
    if data.get("members", ["codex"]) != members:
        raise ValueError("Detected clients changed. Restore the original client set for rollback.")
    if str(project) != data["project"]:
        raise ValueError("Supply the original --project if one was used")
    changes = {}
    for i, item in enumerate(data["entries"]):
        p = Path(item["path"])
        if project and p in (project/spec.project_rule, project/"PROJECT_STATE.md"):
            p = target(project, p.relative_to(project).as_posix())
        else:
            rel = p.relative_to(home).as_posix()
            if not (rel.startswith("skills/") or rel in {spec.global_rule, RUNTIME, "blender-production/installed.json",
                                                           "blender-production/third-party-license.txt"}):
                raise ValueError("Unexpected backup path: " + rel)
            p = target(home, rel)
        current, old = read(p), read(folder / str(i))
        if sha(current) != item["new"] or sha(old) != item["old"]:
            raise ValueError(f"Changed since installation or corrupt backup: {p}")
        changes[p] = current, old
    return changes



def destinations(args):
    names = list(AGENTS) if args.agent == "all" else [args.agent]
    if args.agent == "auto":
        names = [name for name, spec in AGENTS.items()
                 if ((args.root/spec.folder).expanduser().is_dir() if args.root else
                     Path(os.environ.get(spec.env) or Path.home()/spec.folder).expanduser().is_dir()
                     or shutil.which(name))]
        if not names:
            raise ValueError("No client detected. Choose --agent explicitly.")
    if args.codex_home and args.agent != "codex":
        raise ValueError("--codex-home only applies to Codex. Use --root for isolated installs.")
    homes = {}
    for name in names:
        spec = AGENTS[name]
        if args.root:
            path = args.root / spec.folder
        else:
            path = args.codex_home or Path(os.environ.get(spec.env) or Path.home()/spec.folder)
        home = path.expanduser().resolve()
        if any(home.is_relative_to(other) or other.is_relative_to(home) for other in homes.values()):
            raise ValueError("Agent homes must be separate directories")
        homes[name] = home
    return homes


def executable(path):
    p = Path(path).expanduser().resolve(strict=True)
    if not p.is_file():
        raise ValueError("Expected a file: " + str(p))
    return str(p)


def configuration(args):
    config = {}
    blender = args.blender
    if blender:
        config["blender"] = executable(blender)
    if args.use_codex_bridge:
        base = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"blender-local"
        python = base/"venv"/("Scripts/python.exe" if os.name == "nt" else "bin/python")
        config["mcp"] = [executable(python), executable(base/"server.py")]
    elif args.mcp:
        config["mcp"] = [executable(args.mcp)]
        if args.mcp_script:
            config["mcp"].append(executable(args.mcp_script))
    elif args.mcp_script:
        raise ValueError("--mcp-script needs --mcp")
    return config


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--agent", choices=[*AGENTS, "all", "auto"], default="codex")
    dest = ap.add_mutually_exclusive_group()
    dest.add_argument("--codex-home", type=Path)
    dest.add_argument("--root", type=Path, help="Isolate all client homes under this directory")
    ap.add_argument("--project", type=Path, help="Existing project for guidance and shared state")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--blender", type=Path, help="Pin a Blender binary instead of runtime discovery")
    bridge = ap.add_mutually_exclusive_group()
    bridge.add_argument("--mcp", type=Path, help="Trusted local stdio MCP executable")
    bridge.add_argument("--use-codex-bridge", action="store_true",
                        help="Reuse an existing trusted blender-local venv and server.py")
    ap.add_argument("--mcp-script", type=Path, help="Optional Python server script for --mcp")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Read-only. Exit 1 for drift.")
    group.add_argument("--rollback", metavar="BACKUP_ID")
    args = ap.parse_args()
    homes = destinations(args)
    project = args.project.expanduser().resolve() if args.project else None
    if project is not None and (not project.is_dir() or project in homes.values()):
        raise ValueError("Expected a separate, existing project directory")
    config = {} if args.rollback else configuration(args)
    changes, batches = {}, {}
    # Plan every host before writing. Shared AGENTS.md and state have a single owner.
    for name, home in homes.items():
        print(name, home, "| Project:", project or "(global only)")
        batch = (rollback(home, project, args.rollback, name, args.agent, list(homes)) if args.rollback
                 else plan(home, project, name, config))
        batches[home] = {}
        for path, pair in batch.items():
            if path in changes:
                if changes[path] != pair:
                    raise ValueError("Incompatible shared destination: " + str(path))
                continue
            batches[home][path] = changes[path] = pair
    if "workbuddy" in homes and not project:
        print("WorkBuddy: copy the project rule from README.md into .codebuddy/rules/blender-production.md.")
    if not changes:
        print("Verified: 97 skills per client and managed files. Client discovery and MCP not tested.")
        return 0
    print("Files to change:", len(changes))
    for p in list(changes)[:8]:
        print("+" if changes[p][0] is None else "~", p)
    if args.dry_run or args.check:
        return int(args.check)
    if not args.rollback:
        key = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        for home, batch in batches.items():
            backup(home, project, batch, key, args.agent, list(homes))
        print("Backup ID:", key, flush=True)
    apply(changes)
    print("Restored." if args.rollback else "Installed 97 skills per client. Start a new session.")
    if not args.rollback:
        for name, home in homes.items():
            script = home/"skills/blender-production/scripts/runtime.py"
            print(name, "runtime check:", f'python -X utf8 "{script}" status')
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
