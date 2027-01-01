"""Locate Blender and query a trusted local stdio MCP server without client-specific APIs."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import uuid

HOME = Path(__file__).resolve().parents[3]


def find_blender(config):
    explicit = config.get("blender") or os.environ.get("BLENDER_BIN")
    if explicit:
        return [Path(explicit)] if Path(explicit).is_file() else []
    found = shutil.which("blender")
    if found:
        return [Path(found)]
    candidates = [Path("/Applications/Blender.app/Contents/MacOS/Blender"), Path("/snap/bin/blender")]
    if os.name == "nt":
        program = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        candidates.extend((program/"Blender Foundation").glob("Blender */blender.exe"))
        roots = [Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))/"Steam"]
        import string
        import ctypes
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i, letter in enumerate(string.ascii_uppercase):
            drive = letter + ":\\"
            if mask & (1 << i) and ctypes.windll.kernel32.GetDriveTypeW(drive) == 3:
                roots.extend([Path(drive)/"Steam", Path(drive)/"SteamLibrary"])
        candidates.extend(root/"steamapps/common/Blender/blender.exe" for root in roots)
    return sorted({p.resolve() for p in candidates if p.is_file()})


def query(command, action, instance=None, start=0):
    """One line-delimited JSON-RPC session. Only expose read operations."""
    env = dict(os.environ, BLENDER_HOST="127.0.0.1", DISABLE_TELEMETRY="true", PYTHONUTF8="1")
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf8", env=env) as proc:
        timer = threading.Timer(25, proc.kill)
        timer.start()

        def send(data):
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", **data}) + "\n")
            proc.stdin.flush()

        def call(i, method, **params):
            send({"id": i, "method": method, "params": params})
            for line in proc.stdout:
                reply = json.loads(line)
                if "method" in reply:
                    if "id" in reply:
                        send({"id": reply["id"], "error": {"code": -32601, "message": "Unsupported"}})
                    continue
                if reply.get("id") == i:
                    if "error" in reply:
                        raise ValueError(str(reply["error"]))
                    return reply["result"]
            raise ValueError("MCP closed or timed out")

        try:
            call(1, "initialize", protocolVersion="2025-06-18", capabilities={},
                 clientInfo={"name": "blender-production", "version": "1"})
            send({"method": "notifications/initialized"})
            names = {tool["name"] for tool in call(2, "tools/list")["tools"]}
            if "get_scene_info" not in names:
                raise ValueError("Missing get_scene_info")
            if action == "tools":
                return sorted(names & {"list_instances", "get_scene_info", "list_objects"})
            if action not in {"list_instances", "get_scene_info", "list_objects"} or action not in names:
                raise ValueError("Unsupported read operation: " + action)
            args = {}
            if action != "list_instances" and "list_instances" in names:
                if not instance:
                    raise ValueError("Run list_instances first and supply --instance ID")
                args["instance"] = instance
            elif instance:
                raise ValueError("This operation cannot target an instance")
            if action == "list_objects" and start:
                args["start"] = start
            result = call(3, "tools/call", name=action, arguments=args)
            if result.get("isError"):
                raise ValueError(str(result.get("content")))
            if result.get("structuredContent") is not None:
                return result["structuredContent"]
            blocks = result.get("content", [])
            values = []
            for block in blocks:
                try:
                    values.append(json.loads(block["text"]))
                except (KeyError, ValueError):
                    values.append(block)
            if action != "list_instances" and len(values) == 1:
                return values[0]
            return values
        finally:
            timer.cancel()
            proc.kill()


def live_query(action, instance, start):
    root = Path(os.environ.get("BLENDER_PRODUCTION_LIVE") or Path.home()/".blender-production/live")
    if action == "tools":
        return ["list_instances", "get_scene_info", "list_objects"]
    sessions = {}
    for ready in root.glob("*/ready"):
        try:
            if abs(time.time() - ready.stat().st_mtime) < 6:
                sessions[ready.parent.name] = json.loads(ready.read_bytes())
        except (OSError, ValueError):
            continue
    if action == "list_instances":
        return list(sessions.values())
    if instance not in sessions:
        raise ValueError("Choose a live instance from list_instances using --instance ID")
    if not 0 <= start <= 999999999:
        raise ValueError("Invalid start index")
    op = {"get_scene_info": "info", "list_objects": "list"}[action]
    request = root/instance/f"{op}-{start}-{uuid.uuid4().hex}.ask"
    reply = request.with_suffix(".out")
    request.touch(exist_ok=False)
    try:
        for _ in range(100):
            if reply.exists():
                return json.loads(reply.read_bytes())
            time.sleep(0.1)
        raise ValueError("Blender busy or session closed")
    finally:
        request.unlink(missing_ok=True)
        reply.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["status", "launch", "tools", "list_instances", "get_scene_info", "list_objects"])
    ap.add_argument("--local", action="store_true", help="Use bundled read-only sessions")
    ap.add_argument("--instance")
    ap.add_argument("--start", type=int, default=0)
    opts = ap.parse_args()
    path = HOME/"blender-production/runtime.json"
    config = json.loads(path.read_bytes()) if path.is_file() else {}
    if opts.action in {"status", "launch"}:
        paths = find_blender(config)
        if opts.action == "launch":
            if len(paths) != 1:
                ap.error("Select one Blender using --blender at installation or BLENDER_BIN")
            script = Path(__file__).with_name("live_scene.py")
            subprocess.Popen([str(paths[0]), "--disable-autoexec", "--python", str(script)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("Started a separate Blender session. Use list_instances --local to verify.")
            return 0
        print("Python:", sys.version.split()[0])
        print("Blender candidates:", [str(p) for p in paths])
        print("MCP helper:", "configured (unprobed)" if config.get("mcp") else "not configured")
        return int(len(paths) != 1)
    if opts.local or not config.get("mcp"):
        result = live_query(opts.action, opts.instance, opts.start)
    else:
        result = query(config["mcp"], opts.action, opts.instance, opts.start)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(str(exc))
