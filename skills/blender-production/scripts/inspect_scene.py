"""Read-only Blender scene and evaluated-mesh preflight. Run via blender -b."""
import argparse
import hashlib
import json
import sys
from array import array
from pathlib import Path

import bmesh
import bpy


def plain(value):
    if isinstance(value, (bool, int, str)) or value is None:
        return value
    if isinstance(value, float):
        return round(value, 7)
    if isinstance(value, bpy.types.ID):
        return value.name_full
    try:
        return [plain(x) for x in value]
    except TypeError:
        return type(value).__name__


def fields(obj, names):
    return {k: plain(getattr(obj, k)) for k in names.split() if hasattr(obj, k)}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def shader(block, stack=()):
    if not block:
        return None
    tree = getattr(block, "node_tree", None)
    data = fields(block, "name_full diffuse_color metallic roughness color")
    if tree and tree.name_full not in stack:
        nodes = {}
        for n in tree.nodes:
            d = fields(n, "bl_idname operation blend_type interpolation extension projection mute image")
            d["inputs"] = [plain(getattr(i, "default_value", None)) for i in n.inputs]
            d["outputs"] = [plain(getattr(i, "default_value", None)) for i in n.outputs]
            if getattr(n, "image", None):
                d["image_meta"] = fields(n.image, "filepath source")
                d["space"] = n.image.colorspace_settings.name
            if getattr(n, "color_ramp", None):
                d["ramp"] = [fields(i, "position color") for i in n.color_ramp.elements]
            if getattr(n, "node_tree", None):
                d["group"] = shader(n, stack + (tree.name_full,))
            nodes[n.name] = d
        data["nodes"] = nodes
        data["links"] = sorted((i.from_node.name, i.from_socket.identifier, i.to_node.name,
                                i.to_socket.identifier) for i in tree.links)
    return digest(data)


def geometry(obj, deps):
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    if mesh is None:
        raise ValueError("No evaluated mesh for " + obj.name)
    bm = bmesh.new()
    try:
        h = hashlib.sha256()
        def feed(items, prop, stride, fmt):
            buf = array(fmt, [0]) * (len(items) * stride)
            items.foreach_get(prop, buf)
            h.update(buf.tobytes())
        feed(mesh.vertices, "co", 3, "f")
        feed(mesh.edges, "vertices", 2, "i")
        feed(mesh.loops, "vertex_index", 1, "i")
        feed(mesh.polygons, "loop_start", 1, "i")
        indices = array("i", [0]) * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", indices)
        for uv in mesh.uv_layers:
            h.update(uv.name.encode())
            feed(uv.data, "uv", 2, "f")
        bm.from_mesh(mesh)
        return dict(vertices=len(bm.verts), faces=len(bm.faces),
                    triangles=sum(len(i.verts)-2 for i in bm.faces),
                    boundary=sum(e.is_boundary for e in bm.edges),
                    wire=sum(e.is_wire for e in bm.edges),
                    multi_face=sum(len(e.link_faces)>2 for e in bm.edges),
                    nonmanifold_vertices=sum(not v.is_manifold for v in bm.verts),
                    inconsistent_winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                    zero_area=sum(f.calc_area() <= 1e-12 for f in bm.faces),
                    fingerprint=h.hexdigest(), slots=hashlib.sha256(indices.tobytes()).hexdigest())
    finally:
        bm.free()
        evaluated.to_mesh_clear()


def missing_files():
    missing, manual = [], []
    for group in ("images", "libraries", "fonts", "sounds", "movieclips"):
        for item in getattr(bpy.data, group):
            path = item.filepath
            if not path or path == "<builtin>" or getattr(item, "packed_file", None):
                continue
            if getattr(item, "source", "") in {"TILED", "SEQUENCE"}:
                manual.append([group, item.name, path])
                continue
            if not Path(bpy.path.abspath(path, library=item.library)).is_file():
                missing.append([group, item.name, path])
    return sorted(missing), sorted(manual)


def report(targets, closed):
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    objects, issues, materials = {}, [], {}
    if targets:
        absent = set(targets) - {o.name for o in scene.objects}
        if absent:
            raise ValueError("Missing objects: " + str(sorted(absent)))
    for obj in scene.objects:
        if targets and obj.name not in targets:
            continue
        if obj.name in objects:
            raise ValueError("Duplicate linked name " + obj.name)
        ev = obj.evaluated_get(deps)
        data = fields(obj, "type parent hide_viewport hide_render")
        data["matrix"] = plain(ev.matrix_world)
        data["dimensions"] = plain(ev.dimensions)
        data["visible"] = obj.visible_get()
        data["collections"] = sorted(c.name_full for c in obj.users_collection)
        data["modifiers"] = [fields(m, "name type show_render show_viewport") for m in obj.modifiers]
        data["materials"] = []
        for slot in obj.material_slots:
            m = slot.material
            if m:
                if m.name_full not in materials:
                    materials[m.name_full] = shader(m)
                data["materials"].append([m.name_full, materials[m.name_full]])
            else:
                data["materials"].append(None)
        if obj.type == "MESH":
            g = data["mesh"] = geometry(obj, deps)
            data["face_materials"] = g.pop("slots")
            flags = ["wire", "multi_face", "inconsistent_winding", "zero_area"]
            if closed:
                flags.extend(["boundary", "nonmanifold_vertices"])
            if not g["faces"]:
                issues.append([obj.name, "no_faces"])
            if abs(ev.matrix_world.to_3x3().determinant()) == 0:
                issues.append([obj.name, "singular_transform"])
            issues.extend([obj.name, k, g[k]] for k in flags if g[k])
        if obj.type in {"CAMERA", "LIGHT"}:
            data["settings"] = fields(ev.data, "type lens sensor_width sensor_height sensor_fit "
                                      "ortho_scale shift_x shift_y clip_start clip_end color "
                                      "energy angle shape size size_y spot_size spot_blend")
        objects[obj.name] = data
    meshes = [d["mesh"] for d in objects.values() if "mesh" in d]
    if closed and not meshes:
        issues.append(["scene", "no_mesh_for_closed_check"])
    missing, manual = missing_files()
    r = scene.render
    settings = dict(scene=scene.name, layer=bpy.context.view_layer.name, frame=scene.frame_current,
                    camera=plain(scene.camera), world=shader(scene.world),
                    units=fields(scene.unit_settings,"system scale_length length_unit"),
                    render=fields(r, "engine resolution_x resolution_y resolution_percentage "
                                  "pixel_aspect_x pixel_aspect_y film_transparent use_border "
                                  "border_min_x border_max_x border_min_y border_max_y fps fps_base"),
                    color=fields(scene.view_settings, "view_transform look exposure gamma"))
    return dict(schema=1, source=bpy.data.filepath, blender=bpy.app.version_string,
                scope=dict(targets=sorted(targets), closed=closed), settings=settings, objects=objects,
                summary=dict(objects=len(objects), meshes=len(meshes),
                             triangles=sum(m["triangles"] for m in meshes)),
                issues=sorted(issues), missing=missing, manual=manual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--object", dest="targets", action="append", default=[])
    parser.add_argument("--closed", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result = report(args.targets, args.closed)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    print("BPS", result["summary"], "issues", len(result["issues"]), "missing", len(result["missing"]))
    if args.strict and (result["issues"] or result["missing"] or result["manual"]):
        raise RuntimeError("Review the BPS report")
