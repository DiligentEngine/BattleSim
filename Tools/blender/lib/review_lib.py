"""Lumin Arena characters: rendering the review sheets and UI images in the concepts' look.

Only for the renders: the exported .glb keep their plain PBR materials (the game's Toon.hlsl does
the shading). Here each material becomes an emission-based cel shader close to Toon.hlsl (one
lit/dark cut, the dark side the albedo in violet, a soft rim), and an inverted hull (a Solidify
modifier with flipped normals and a back-culled ink material) draws the outline.
"""
import bpy, math, os
from mathutils import Vector
from skin_lib import lin

SHADOW = (0.6, 0.52, 0.84)     # Toon.hlsl's ShadowColor
INK = "#2b2238"


def _clear(nt):
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return out, em


def toonify(mat, tint=None, glow=1.0):
    """Turns a PBR material built by lumgeo.pbr_material into a cel material, in place."""
    nt = mat.node_tree
    tex = nt.nodes.get("Albedo")
    img = tex.image if tex else None
    interp = tex.interpolation if tex else "Linear"
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    emissive = bsdf is not None and bsdf.inputs["Emission Strength"].default_value > 0 and \
        bsdf.inputs["Emission Color"].is_linked
    estr = bsdf.inputs["Emission Strength"].default_value if bsdf else 0
    out, em = _clear(nt)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.interpolation = interp
    alb = t.outputs[0]
    if tint is not None:
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[7].default_value = tint
        nt.links.new(alb, mul.inputs[6])
        alb = mul.outputs[2]
    if emissive:
        # the glow: the albedo, bright, a touch of white in the middle
        nt.links.new(alb, em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0 + 0.35 * glow * estr
        mat.surface_render_method = "DITHERED"
        return mat
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.10
    cr.elements[0].color = SHADOW + (1,)
    cr.elements[1].position = 0.15
    cr.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(alb, mix.inputs[6])
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[7])
    # rim: a soft lift at grazing angles
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.35
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.interpolation = "CONSTANT"
    rr.color_ramp.elements[0].color = (0, 0, 0, 1)
    rr.color_ramp.elements[1].position = 0.75
    rr.color_ramp.elements[1].color = (0.07, 0.065, 0.06, 1)
    nt.links.new(lw.outputs["Facing"], rr.inputs[0])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs[0].default_value = 1.0
    nt.links.new(mix.outputs[2], add.inputs[6])
    nt.links.new(rr.outputs[0], add.inputs[7])
    nt.links.new(add.outputs[2], em.inputs["Color"])
    return mat


def ink_material():
    m = bpy.data.materials.get("Ink")
    if m:
        return m
    m = bpy.data.materials.new("Ink")
    m.use_nodes = True
    _, em = _clear(m.node_tree)
    em.inputs["Color"].default_value = lin(INK)
    m.use_backface_culling = True
    return m


def game_ink_material():
    """The exported outline's material: black albedo and the ink as emission, so under the game's
    cel shader (Tools/Look/Toon.hlsl) it is the ink whatever the light."""
    m = bpy.data.materials.get("Outline")
    if m:
        return m
    m = bpy.data.materials.new("Outline")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Emission Color"].default_value = lin(INK)
    bsdf.inputs["Emission Strength"].default_value = 1.0
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = True
    return m


def game_outline(ob, thickness):
    """An inverted hull for the game, first in the stack so the skin deforms it too (Solidify keeps
    the vertex groups). The caller exports with modifiers applied, then removes it."""
    me = ob.data
    if "Outline" not in [m.name for m in me.materials if m]:
        me.materials.append(game_ink_material())
    idx = [m.name for m in me.materials].index("Outline")
    mod = ob.modifiers.new("GameOutline", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = idx
    mod.use_quality_normals = True
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return mod


def remove_game_outline(ob):
    mod = ob.modifiers.get("GameOutline")
    if mod:
        ob.modifiers.remove(mod)
    me = ob.data
    names = [m.name if m else "" for m in me.materials]
    if "Outline" in names:
        me.materials.pop(index=names.index("Outline"))


def outline(ob, thickness=0.006):
    """An inverted hull on a mesh object (after its armature)."""
    me = ob.data
    if "Ink" not in [m.name for m in me.materials if m]:
        me.materials.append(ink_material())
    idx = [m.name for m in me.materials].index("Ink")
    mod = ob.modifiers.new("Outline", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = idx
    mod.use_quality_normals = True
    return mod


def ground_material():
    m = bpy.data.materials.get("GroundShadow")
    if m:
        return m
    m = bpy.data.materials.new("GroundShadow")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin("#3a2f55")
    # a soft-edged disc: the alpha falls off toward the rim
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.22, 0.22, 0.22, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], grad.inputs[0])
    nt.links.new(grad.outputs[1], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def shadow_disc(rx, ry, collection, name="Shadow"):
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type="NGON", location=(0, 0, 0.002))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (rx, ry, 1)
    ob.data.materials.append(ground_material())
    for c in ob.users_collection:
        c.objects.unlink(ob)
    collection.objects.link(ob)
    ob.visible_shadow = False
    return ob


def setup(res=(700, 1050)):
    sc = bpy.context.scene
    # EEVEE: BLENDER_EEVEE_NEXT in Blender 4.2 to 4.x, BLENDER_EEVEE again from 5.0.
    engines = sc.render.bl_rna.properties["engine"].enum_items.keys()
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.fps = 30
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = lin("#d8dcf0")
    bg.inputs[1].default_value = 0.25

    def sun(name, rot, strength, angle=3):
        ob = bpy.data.objects.get(name)
        if ob is None:
            ld = bpy.data.lights.new(name, "SUN")
            ob = bpy.data.objects.new(name, ld)
            sc.collection.objects.link(ob)
        ob.data.energy = strength
        ob.data.use_shadow = False
        ob.data.angle = math.radians(angle)
        ob.rotation_euler = [math.radians(a) for a in rot]
        return ob
    sun("Key", (52, 0, -30), 3.2)
    sun("Rim", (70, 0, 150), 1.6)
    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cd = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cd)
        sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def frame_ortho(cam, target, scale, tilt=8.0, yaw=0.0, dist=12.0, shift=(0, 0)):
    """An orthographic camera looking at target from the front (-Y), tilted down, turned by yaw."""
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.data.shift_x, cam.data.shift_y = shift
    t, y = math.radians(tilt), math.radians(yaw)
    d = Vector((math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (math.radians(90 - tilt), 0, y)
    cam.data.clip_end = 100


def frame_persp(cam, target, lens, tilt=8.0, yaw=0.0, dist=4.0):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.shift_x = cam.data.shift_y = 0
    t, y = math.radians(tilt), math.radians(yaw)
    d = Vector((math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (math.radians(90 - tilt), 0, y)


def render(path):
    sc = bpy.context.scene
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
