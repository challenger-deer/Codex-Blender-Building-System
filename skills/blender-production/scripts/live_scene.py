"""Optional read-only Blender session. No socket, command evaluation or startup changes."""
import atexit
import json
import os
from pathlib import Path
import re
import time
import uuid

import bpy

ROOT = Path(os.environ.get("BLENDER_PRODUCTION_LIVE") or Path.home()/".blender-production/live")
SESSION = ROOT / (str(os.getpid()) + "-" + uuid.uuid4().hex)
SESSION.mkdir(mode=0o700, parents=True)
READY = SESSION/"ready"


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    os.replace(temp, path)


def poll():
    try:
        scene = bpy.context.scene
        if not scene:
            return 0.5
        info = dict(instance=SESSION.name, path=bpy.data.filepath, dirty=bpy.data.is_dirty,
                    name=scene.name, version=bpy.app.version_string, frame=scene.frame_current,
                    camera=scene.camera.name if scene.camera else None, object_count=len(scene.objects),
                    mode=bpy.context.mode)
        now = time.time()
        if not READY.exists() or now - READY.stat().st_mtime >= 1:
            write(READY, info)
        for item in SESSION.glob("*.ask"):
            # Requests encode only an operation, offset and random ID in the filename.
            match = re.fullmatch(r"(info|list)-([0-9]{1,9})-[0-9a-f]{32}", item.stem)
            if not match:
                continue
            item.unlink(missing_ok=True)
            result = info
            if match[1] == "list":
                start = int(match[2])
                objects = [{"name": o.name, "type": o.type} for o in scene.objects[start:start+80]]
                result = {"instance": SESSION.name, "start": start, "objects": objects,
                          "total": len(scene.objects)}
            write(item.with_suffix(".out"), result)
        for item in SESSION.glob("*.out"):
            if now - item.stat().st_mtime > 30:
                item.unlink(missing_ok=True)
    except (OSError, ReferenceError, RuntimeError):
        return 1.0
    return 0.4


def close():
    READY.unlink(missing_ok=True)
    try:
        SESSION.rmdir()
    except OSError:
        pass


atexit.register(close)
bpy.app.timers.register(poll, persistent=True)
