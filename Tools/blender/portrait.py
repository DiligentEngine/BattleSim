"""portrait.py: one unit's portrait, rendered headless from its .blend (portraits.py runs it):
blender -b <Unit>.blend --python portrait.py -- <out.png> <size> [zoom] [variant]. The model at the
first frame of its Idle, from the front three-quarters and a little above, orthographic, in its own
Toon materials and ink outline, on a transparent background; a variant's parts (<Model>_V<Variant>_...)
shown alone, as ModelVariant does in the game."""
import bpy, sys, math
from mathutils import Vector
args = sys.argv[sys.argv.index("--")+1:]
out, size = args[0], int(args[1]); zoom = float(args[2]) if len(args) > 2 else 1.0
variant = args[3] if len(args) > 3 else ""
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
idle = bpy.data.actions.get("Idle")
if idle:
    arm.animation_data_create(); arm.animation_data.action = idle
    sc.frame_set(int(idle.frame_range[0]))
# The character: meshes under the armature (and its children), shown in renders.
def under(o):
    p = o
    while p:
        if p == arm: return True
        p = p.parent
    return False
meshes = [o for o in sc.objects if o.type == 'MESH' and under(o) and not o.hide_render]
for o in sc.objects:
    if o.type == 'MESH' and not under(o): o.hide_render = True
    if "_V" in o.name:
        part = o.name.split("_V", 1)[1].split("_", 1)[0]
        o.hide_render = (part != variant)
meshes = [o for o in meshes if not o.hide_render]
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in meshes:
    e = o.evaluated_get(dg)
    pts += [e.matrix_world @ Vector(c) for c in e.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
h = hi.z - lo.z; w = max(hi.x - lo.x, hi.y - lo.y)
# Frame the top: head and chest, the feet cropped (as a portrait).
center = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + h * 0.6))
span = max(h * 0.78, w * 0.85) / zoom
cam = sc.camera or bpy.data.objects.new("PCam", bpy.data.cameras.new("PCam"))
if cam.name not in sc.objects: sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = span
yaw = math.radians(-28); pitch = math.radians(8)
d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
cam.location = center + d * (h * 6 + 5)
cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
cam.data.clip_end = h * 20 + 50
r = sc.render
r.resolution_x = r.resolution_y = size; r.resolution_percentage = 100
r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
r.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out, round(h,3), round(w,3))
