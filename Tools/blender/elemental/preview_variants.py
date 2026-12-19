"""Renders each element of Elemental.blend from the front and three-quarter, into renders/."""
import bpy, math, os
from mathutils import Euler
HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
scene = bpy.context.scene; cam = scene.camera
scene.render.resolution_x, scene.render.resolution_y = 420, 520
parts = [o for o in bpy.data.objects if o.type == "MESH"]
for el in ("Fire", "Water", "Earth", "Air"):
    for o in parts:
        n = o.name[len("Elemental_"):]
        o.hide_render = n.startswith("V") and not n.startswith("V%s_" % el)
    for view, yaw in (("front", 0), ("tq", 35)):
        a = math.radians(yaw); d = 3.6
        cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75); cam.rotation_euler = Euler((math.radians(86), 0, a))
        scene.render.filepath = os.path.join(HERE, "renders", "%s_%s.png" % (el, view))
        bpy.ops.render.render(write_still=True)
print("PREVIEW done")
