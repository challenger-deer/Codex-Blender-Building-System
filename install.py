"""Offline installer for Blender Production System. Python 3.10+, stdlib only."""
import argparse
import hashlib
import io
import json
import os
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
BEGIN = "<!-- blender-production:start -->"
END = "<!-- blender-production:end -->"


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


def merge(old, template, expected):
    current = (old or b"").decode("utf-8")
    newline = "\r\n" if "\r\n" in current else "\n"
    block = "\n".join([BEGIN, (ROOT / "templates" / template).read_text("utf8").strip(), END])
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


def plan(home, project):
    changes = {}
    store = target(home, "blender-production/installed.json")
    receipt = json.loads(read(store) or b"{}")
    prev = receipt.get("files", {})
    expected = json.loads((ROOT/"dependencies/previous.json").read_bytes())
    files = payload()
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
    for base, template in [(home, "global.md"), (project, "AGENTS.md")]:
        if base is None:
            continue
        if (base / "AGENTS.override.md").is_file() and (base / "AGENTS.override.md").stat().st_size:
            raise ValueError("Active override takes priority, merge explicitly: " + str(base))
        p = target(base, "AGENTS.md")
        result, marker = merge(read(p), template, blocks.get(str(p)))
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


def backup(home, project, changes):
    key = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    directory = target(home, "blender-production/backups/" + key)
    directory.mkdir(parents=True, exist_ok=False)
    entries = []
    for i, (p, (old, new)) in enumerate(changes.items()):
        if old is not None:
            (directory / str(i)).write_bytes(old)
        entries.append({"path":str(p), "old":sha(old), "new":sha(new)})
    (directory / "manifest.json").write_bytes(encode({"entries":entries, "project":str(project)}))
    return key


def rollback(home, project, key):
    if not key.replace("-", "").isdigit():
        raise ValueError("Expected a backup ID")
    folder = target(home, "blender-production/backups/" + key)
    data = json.loads((folder / "manifest.json").read_bytes())
    if str(project) != data["project"]:
        raise ValueError("Supply the original --project if one was used")
    changes = {}
    for i, item in enumerate(data["entries"]):
        p = Path(item["path"])
        if project and p.parent == project and p.name in ("AGENTS.md", "PROJECT_STATE.md"):
            p = target(project, p.name)
        else:
            rel = p.relative_to(home).as_posix()
            if not (rel.startswith("skills/") or rel in {"AGENTS.md", "blender-production/installed.json",
                                                           "blender-production/third-party-license.txt"}):
                raise ValueError("Unexpected backup path: " + rel)
            p = target(home, rel)
        current, old = read(p), read(folder / str(i))
        if sha(current) != item["new"] or sha(old) != item["old"]:
            raise ValueError(f"Changed since installation or corrupt backup: {p}")
        changes[p] = current, old
    return changes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex"))
    ap.add_argument("--project", type=Path, help="Also add project instructions and seed missing state")
    ap.add_argument("--dry-run", action="store_true")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Read-only. Exit 1 if a write would be needed.")
    group.add_argument("--rollback", metavar="BACKUP_ID")
    args = ap.parse_args()
    home = args.codex_home.expanduser().resolve()
    project = args.project.expanduser().resolve() if args.project else None
    if project is not None and (not project.is_dir() or project == home):
        raise ValueError("Expected a separate, existing project directory")
    print("Codex home:", home, "| Project:", project or "(global only)")
    changes = rollback(home, project, args.rollback) if args.rollback else plan(home, project)
    if not changes:
        print("Verified: 2 custom skills, 95 pinned skills, managed instructions. No changes.")
        return 0
    print("Files to change:", len(changes))
    for p in list(changes)[:12]:
        print("+" if changes[p][0] is None else "~", p)
    if args.dry_run or args.check:
        return int(args.check)
    if not args.rollback:
        print("Backup ID:", backup(home, project, changes), flush=True)
    apply(changes)
    print("Restored." if args.rollback else "Installed and verified. Use a new session to check discovery.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
