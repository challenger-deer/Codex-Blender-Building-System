"""Read-only Blender four-elevation preflight. See references/checks.md."""
import argparse
import json
import math
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def check(names, cameras):
    scene = bpy.context.scene
    layer = bpy.context.view_layer
    deps = bpy.context.evaluated_depsgraph_get()
    problems = []
    skipped = []
    points = []
    seen = set()
    mesh_count = 0

    def visit(node, render=True):
        coll = node.collection

        render = render and not coll.hide_render
        if node.exclude:
            render = False
        if coll.name in names:
            seen.add(coll.name)
        if render:
            for o in coll.objects:
                if o.name in objects:
                    enabled.add(o.name)
        for child in node.children:
            visit(child, render)

    objects = {}
    for name in names:
        coll = bpy.data.collections.get(name)
        if not coll:
            raise ValueError("Unknown collection: " + name)
        objects.update((o.name, o) for o in coll.all_objects)
    enabled = set()
    visit(layer.layer_collection)
    if set(names) - seen:
        raise ValueError("Collections outside active scene: " + str(set(names) - seen))

    for name, obj in sorted(objects.items()):
        if obj.type != 'MESH':
            skipped.append(name)
            continue
        vp = obj.visible_get(view_layer=layer)
        render = not obj.hide_render and name in enabled
        if vp != render:
            problems.append(["visibility", name, vp, render])
        if not (vp or render):
            skipped.append(name)
            continue
        for mod in obj.modifiers:
            if mod.show_viewport != mod.show_render:
                problems.append(["modifier", name, mod.name])
        if not vp:
            continue
        ob = obj.evaluated_get(deps)
        if not ob.data.vertices:
            skipped.append(name)
            continue
        points.extend(ob.matrix_world @ Vector(c) for c in ob.bound_box)
        mesh_count += 1
    if not points or not all(math.isfinite(x) for p in points for x in p):
        raise ValueError("No usable visible mesh bounds")
    if len(set(cameras)) != 4:
        raise ValueError("Four distinct cameras required")
    if scene.render.use_border:
        problems.append(["render_border"])
    views = {}
    directions = [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)]
    for name, direction in zip(cameras, directions):
        obj = scene.objects.get(name)
        if not obj or obj.type != "CAMERA" or obj.name not in layer.objects:
            raise ValueError("Missing camera in view layer: " + name)
        cam = obj.evaluated_get(deps)
        if cam.data.type != "ORTHO":
            raise ValueError("Expected orthographic camera: " + name)
        rot = cam.matrix_world.to_quaternion()
        ahead = rot @ Vector((0, 0, -1))
        up = rot @ Vector((0, 1, 0))
        if ahead.dot(Vector(direction)) < 0.99999 or up.z < 0.99999:
            problems.append(["orientation", name])
        coords = [world_to_camera_view(scene, cam, p) for p in points]
        x, y, z = zip(*coords)
        rect = [min(x), min(y), max(x), max(y)]
        if min(rect[:2]) < -1e-6 or max(rect[2:]) > 1.000001:
            problems.append(["outside_frame", name])
        if min(z) < cam.data.clip_start or max(z) > cam.data.clip_end:
            problems.append(["clip_depth", name])
        views[name] = [round(v, 5) for v in rect]
    return dict(file=bpy.data.filepath, scene=scene.name, layer=layer.name,
                frame=scene.frame_current, visible_meshes=mesh_count,
                skipped=skipped, bounds_uv=views, warnings=problems)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--collections", nargs="+", required=True)
    parser.add_argument("--cameras", nargs=4,
                        default=["CAM_Front", "CAM_Back", "CAM_Left", "CAM_Right"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    report = check(args.collections, args.cameras)
    print("CRA_REPORT " + json.dumps(report, allow_nan=False), flush=True)
    if report["warnings"]:
        raise RuntimeError("Review CRA_REPORT warnings")
