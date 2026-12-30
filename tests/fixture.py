"""Generate only disposable scenes inside a designated test folder."""
import sys
from pathlib import Path
import bpy

base = Path(sys.argv[sys.argv.index("--")+1])
assert bpy.app.background and not bpy.data.filepath and not list(base.glob("*.blend"))
left = bpy.data.objects["Cube"]
left.name = "Left"
mat = bpy.data.materials.new("Paint")
mat.use_nodes = True
left.data.materials.clear()
left.data.materials.append(mat)
right = left.copy()
right.name = "Right"
right.data = left.data.copy()
right.location.x = 3
bpy.context.collection.objects.link(right)


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=str(base/(name + ".blend")), copy=True)


def rough(mat, value):
    mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = value


rough(mat, .22)
save("before")
rough(mat, .8)
save("both")
rough(mat, .22)
left.data.materials[0] = mat.copy()
rough(left.data.materials[0], .8)
save("left")
mesh = bpy.data.meshes.new("Broken")
mesh.from_pydata([(0,0,0),(1,0,0),(2,0,0)], [], [(0,1,2)])
bpy.context.collection.objects.link(bpy.data.objects.new("Broken", mesh))
bad = bpy.data.images.new("Missing", width=4, height=4)
bad.source = "FILE"
bad.filepath = str(base/"missing.png")
bad.use_fake_user = True
save("bad")
