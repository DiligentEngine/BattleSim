"""toon_lib.py: the roster's Blender toolkit (from golem_model.py), for a unit's model script.

- Materials, named <Unit>_<Name> as units.py knows them: toon (lit, shade: a two-tone ramp), unlit
  (emission), and the ink outline (an inverted-hull Solidify shell, backface culled).
- Rounded shapes: superq (a superquadric from a subdivided cube, with an optional taper), sphere, cone.
- Parts are rigid on bones (finish(ob, mat, bone)) or weighted (bind_weights); bind() parents them to
  the rig with the armature first in the stack, so the outline follows it.
- preview(): saves <Unit>.blend and front, three-quarter, side and back renders.

Models face -Y, stand on z = 0, metres; 30 fps."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

OUT_W = 0.013


class Unit:
    def __init__(self, name, here):
        self.name, self.here = name, here
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for d in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
            for x in list(d):
                d.remove(x)
        self.scene = bpy.context.scene
        self.scene.render.fps = 30
        self.parts = []      # (object, bone or None for weighted)
        self.outline = self.outline_mat()

    # ---- materials ----
    @staticmethod
    def lin(h):
        h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

    def toon(self, name, lit, shade, edge=0.12):
        m = bpy.data.materials.new(self.name + "_" + name); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
        s2r = nt.nodes.new("ShaderNodeShaderToRGB"); ramp = nt.nodes.new("ShaderNodeValToRGB")
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; em = nt.nodes.new("ShaderNodeEmission")
        ramp.color_ramp.interpolation = "CONSTANT"; ramp.color_ramp.elements[1].position = edge
        mix.inputs[6].default_value = (*self.lin(shade), 1); mix.inputs[7].default_value = (*self.lin(lit), 1)
        nt.links.new(dif.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
        m.diffuse_color = (*self.lin(lit), 1)
        return m

    def unlit(self, name, col, strength=1.0):
        m = bpy.data.materials.new(self.name + "_" + name); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (*self.lin(col), 1); em.inputs[1].default_value = strength
        nt.links.new(em.outputs[0], out.inputs[0]); m.diffuse_color = (*self.lin(col), 1)
        return m

    def outline_mat(self):
        m = bpy.data.materials.new(self.name + "_Outline"); m.use_nodes = True; m.use_backface_culling = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
        lp = nt.nodes.new("ShaderNodeLightPath"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        em.inputs[0].default_value = (*self.lin("#1F1A24"), 1)
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        return m

    # ---- parts ----
    def finish(self, ob, mat, bone, outline=True, smooth=True, width=OUT_W):
        """`ob` with `mat` (and the outline shell), rigid on `bone` (None: weighted by bind_weights)."""
        ob.data.materials.append(mat)
        if outline:
            ob.data.materials.append(self.outline)
            s = ob.modifiers.new("Outline", "SOLIDIFY"); s.thickness = width; s.offset = 1.0
            s.use_flip_normals = True; s.use_rim = False; s.material_offset = 1
        for p in ob.data.polygons:
            p.use_smooth = smooth
        self.parts.append((ob, bone))
        return ob

    def obj_from_bm(self, name, bm):
        me = bpy.data.meshes.new(self.name + "_" + name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.name + "_" + name, me); self.scene.collection.objects.link(ob)
        return ob

    def superq(self, name, center, half, n=2.0, cuts=5, taper=None, jitter=0.0, seed=0, bend=None):
        """A rounded box / ellipsoid (exponent n); taper(zrel) scales x and y along the height (zrel
        -1..1); bend(zrel) offsets y (a lean)."""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
        r = random.Random(seed)
        for v in bm.verts:
            d = v.co.normalized()
            k = (abs(d.x) ** n + abs(d.y) ** n + abs(d.z) ** n) ** (-1.0 / n)
            p = d * k
            if taper:
                t = taper(p.z); p.x *= t; p.y *= t
            if jitter:
                p *= 1.0 + r.uniform(-jitter, jitter)
            y = p.y * half[1] + (bend(p.z) if bend else 0.0)
            v.co = Vector((center[0] + p.x * half[0], center[1] + y, center[2] + p.z * half[2]))
        return self.obj_from_bm(name, bm)

    def sphere(self, name, center, radii, seg=16, rings=10):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
        for v in bm.verts:
            v.co = Vector((center[0] + v.co.x * radii[0], center[1] + v.co.y * radii[1], center[2] + v.co.z * radii[2]))
        return self.obj_from_bm(name, bm)

    def cone(self, name, base, tip, r0, r1=0.0, seg=12, round_tip=True):
        """A cone (or frustum) from `base` to `tip`, radius r0 to r1."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=max(r1, 0.0005), depth=1.0)
        a, b = Vector(base), Vector(tip); d = b - a
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        m = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length, 1))
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        return self.obj_from_bm(name, bm)

    def flat_shape(self, name, outline2d, thickness, plane="xz", at=(0, 0, 0), subdiv=0):
        """A thin plate from a 2D outline (a list of (u, v)), in the xz plane (facing -Y) by default."""
        bm = bmesh.new()
        vs = []
        for u, v in outline2d:
            co = (at[0] + u, at[1], at[2] + v) if plane == "xz" else (at[0] + u, at[1] + v, at[2])
            vs.append(bm.verts.new(co))
        f = bm.faces.new(vs)
        bmesh.ops.triangulate(bm, faces=[f])
        if subdiv:
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=False)
        ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        off = Vector((0, thickness, 0)) if plane == "xz" else Vector((0, 0, thickness))
        bmesh.ops.translate(bm, vec=off, verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.translate(bm, vec=-off / 2, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return self.obj_from_bm(name, bm)

    def surface(self, ob, x, z, front=True):
        o = Vector((x, -3.0 if front else 3.0, z)); d = Vector((0, 1 if front else -1, 0))
        hit, loc, nor, _ = ob.ray_cast(o, d)
        assert hit, (ob.name, x, z)
        if nor.dot(d) > 0:
            nor = -nor
        return loc, nor

    # ---- rig ----
    def rig(self, bones):
        """bones: (name, head, tail, parent, deform). Returns the rig object."""
        arm = bpy.data.armatures.new(self.name + "_Rig"); rig = bpy.data.objects.new(self.name + "_Rig", arm)
        self.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for name, head, tail, parent, deform in bones:
            b = arm.edit_bones.new(name); b.head = head; b.tail = tail; b.use_deform = deform
            if parent:
                b.parent = arm.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rig_ob = rig
        return rig

    def bind(self, weights=None):
        """Every part on the rig: a rigid part all on its bone; a weighted one (bone None) by
        weights[ob] = callable(vertex co) -> {bone: weight}."""
        rig = self.rig_ob
        for ob, b in self.parts:
            if b is not None:
                vg = ob.vertex_groups.new(name=b); vg.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
            else:
                fn = weights[ob.name]
                groups = {}
                for v in ob.data.vertices:
                    for bn, w in fn(v.co).items():
                        if bn not in groups:
                            groups[bn] = ob.vertex_groups.new(name=bn)
                        groups[bn].add([v.index], w, "REPLACE")
            ob.parent = rig
            m = ob.modifiers.new("Armature", "ARMATURE"); m.object = rig
            while ob.modifiers[0] != m:
                bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_up(modifier=m.name)

    def tris(self):
        dg = bpy.context.evaluated_depsgraph_get()
        return sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o, _ in self.parts)

    # ---- preview ----
    def preview(self, height=1.0, dist=3.0):
        scene = self.scene
        cam = bpy.data.objects.new(self.name + "_Cam", bpy.data.cameras.new(self.name + "_Cam")); scene.collection.objects.link(cam)
        cam.data.lens = 70; scene.camera = cam
        sun = bpy.data.objects.new(self.name + "_Sun", bpy.data.lights.new(self.name + "_Sun", "SUN")); scene.collection.objects.link(sun)
        sun.data.energy = 3.0; sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
        scene.world = scene.world or bpy.data.worlds.new("W"); scene.world.color = (0.9, 0.88, 0.92)
        scene.render.engine = "BLENDER_EEVEE"; scene.view_settings.view_transform = "Standard"
        scene.render.resolution_x, scene.render.resolution_y = 700, 800
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.here, self.name + ".blend"))
        os.makedirs(os.path.join(self.here, "renders"), exist_ok=True)
        for name, yaw in (("front", 0), ("threequarter", 35), ("side", 90), ("back", 180)):
            a = math.radians(yaw)
            cam.location = (math.sin(a) * dist, -math.cos(a) * dist, height * 0.75)
            cam.rotation_euler = Euler((math.radians(86), 0, a))
            scene.render.filepath = os.path.join(self.here, "renders", "model_%s.png" % name)
            bpy.ops.render.render(write_still=True)
        return cam
