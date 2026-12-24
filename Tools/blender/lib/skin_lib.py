"""skin_lib.py: geometry and skin weights built in code, for a unit made as one skinned mesh (Salamite's
line), from Lumin Arena's character tools.

Everything a character is made of goes through a Builder: shaped tubes (limbs, sleeves, boots),
lathes (robes, skirts, plinths), the sculpted head, hair locks swept over it. Each part says
which palette colour (or material) it wears and how it is weighted to the skeleton; finish()
turns the lot into one skinned mesh with clean material slots:

  Body    the palette texture (flat swatches), everything but what follows
  Jacket  the same texture, white and grey swatches only, so the game tints it (players)
  Face    the face texture (eyes, brows, mouth, blush), front-projected on the head
  Glow    heartstones and lantern light: the palette as base and emission

Blender coordinates: metres, Z up, the character faces -Y (glTF +Z after the Y-up export).
"""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

# ----------------------------------------------------------------- colour --
def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def lin(h, a=1.0):
    return tuple(srgb2lin(c) for c in rgb(h)) + (a,)

def shade(h, f):
    """f<1 darker, f>1 toward white."""
    r = rgb(h)
    r = [c * f for c in r] if f <= 1 else [c + (1 - c) * (f - 1) for c in r]
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255 + 0.5) for c in r)

def mixhex(a, b, t):
    ra, rb = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(int((x + (y - x) * t) * 255 + 0.5) for x, y in zip(ra, rb))

# ------------------------------------------------------------- frames --
def perp(v):
    a = Vector((1, 0, 0)) if abs(v.x) < 0.9 else Vector((0, 1, 0))
    return v.cross(a).normalized()

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def catmull(pts, n):
    """Resample a polyline through pts with a Catmull-Rom spline, n points."""
    pts = [Vector(p) for p in pts]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / (n - 1)) for i in range(n)]
    P = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    seg = len(pts) - 1
    out = []
    for i in range(n):
        t = i / (n - 1) * seg
        k = min(int(t), seg - 1)
        u = t - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u))
    return out

def interp_list(vals, n):
    """Linear resample of a list of scalars/tuples to n entries."""
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(vals) - 1)
        k = min(int(t), len(vals) - 2)
        u = t - k
        a, b = vals[k], vals[k + 1]
        if isinstance(a, (tuple, list)):
            out.append(tuple(x + (y - x) * u for x, y in zip(a, b)))
        else:
            out.append(a + (b - a) * u)
    return out

# ------------------------------------------------------------- shapes --
class Geo:
    """A loose piece of mesh: verts, faces, and edges to keep sharp."""
    def __init__(self):
        self.v, self.f, self.sharp = [], [], []

    def vert(self, p):
        self.v.append(Vector(p))
        return len(self.v) - 1

    def transform(self, M):
        self.v = [M @ p for p in self.v]
        return self

def tube(path, radii, segs=12, up=None, prof=None, cap0="dome", cap1="dome", dome0=1.0, dome1=1.0,
         twist=0.0, closed_ring=True, phase=0.0, domek=2):
    """A tube along `path` with an elliptical section per point.

    radii: per-point (rx, ry) (rx along the frame's side axis, ry along its up axis) or a scalar.
    prof(i, a): a radial multiplier at path point i and angle a (folds, lens shapes).
    up: the reference for the section's 'up' axis at the start (parallel-transported along).
    caps: 'dome' (rounded, smooth), 'flat' (with a sharp rim), 'point' (cone to a tip), None.
    """
    g = Geo()
    P = [Vector(p) for p in path]
    n = len(P)
    R = [(r, r) if not isinstance(r, (tuple, list)) else tuple(r) for r in radii]
    T = []
    for i in range(n):
        if i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i + 1] - P[i - 1])
        T.append(t.normalized())
    u0 = Vector(up) if up is not None else perp(T[0])
    U = []
    u = (u0 - T[0] * u0.dot(T[0])).normalized()
    for i in range(n):
        if i > 0:
            q = T[i - 1].rotation_difference(T[i])
            u = q @ u
            u = (u - T[i] * u.dot(T[i])).normalized()
        U.append(u.copy())
    rings = []

    def ring(c, t, uu, rx, ry, i, tw):
        s = t.cross(uu).normalized()
        idx = []
        for k in range(segs):
            a = 2 * math.pi * k / segs + phase + tw
            m = prof(i, a - tw) if prof else 1.0
            idx.append(g.vert(c + (s * math.cos(a) * rx + uu * math.sin(a) * ry) * m))
        return idx

    for i in range(n):
        rings.append(ring(P[i], T[i], U[i], R[i][0], R[i][1], i, twist * i / max(1, n - 1)))

    def dome(i, sign, f, kind):
        c, t, uu = P[i], T[i] * sign, U[i]
        rx, ry = R[i]
        if kind == "flat":
            cv = g.vert(c)
            return ("fan", cv)
        if kind == "point":
            cv = g.vert(c + t * (rx + ry) * 0.5 * f)
            return ("fan", cv)
        k = domek
        extra = []
        for j in range(1, k + 1):
            th = (math.pi / 2) * j / (k + 1)
            extra.append(ring(c + t * math.sin(th) * (rx + ry) * 0.5 * f, T[i], uu, rx * math.cos(th),
                              ry * math.cos(th), i, twist * i / max(1, n - 1)))
        cv = g.vert(c + t * (rx + ry) * 0.5 * f)
        return ("dome", extra, cv)

    def bridge(a, b):
        for k in range(segs):
            k2 = (k + 1) % segs
            g.f.append((a[k], a[k2], b[k2], b[k]))

    for i in range(n - 1):
        bridge(rings[i], rings[i + 1])

    def capit(i, sign, kind, f):
        if kind is None:
            return
        res = dome(i, sign, f, kind)
        base = rings[i]
        if res[0] == "fan":
            cv = res[1]
            for k in range(segs):
                k2 = (k + 1) % segs
                if sign > 0:
                    g.f.append((base[k], base[k2], cv))
                else:
                    g.f.append((base[k2], base[k], cv))
            if kind == "flat":
                for k in range(segs):
                    g.sharp.append((base[k], base[(k + 1) % segs]))
        else:
            _, extra, cv = res
            prev = base
            for r in extra:
                if sign > 0:
                    bridge(prev, r)
                else:
                    bridge(r, prev)
                prev = r
            for k in range(segs):
                k2 = (k + 1) % segs
                if sign > 0:
                    g.f.append((prev[k], prev[k2], cv))
                else:
                    g.f.append((prev[k2], prev[k], cv))

    capit(0, -1, cap0, dome0)
    capit(n - 1, 1, cap1, dome1)
    g.f = [tuple(reversed(f)) for f in g.f]
    return g

def lathe(profile, segs=24, sx=1.0, sy=1.0, prof=None, center=(0, 0, 0), sharp_rows=()):
    """Surface of revolution about Z. profile: [(r, z)], a pole where r == 0.
    prof(row, a) -> radial multiplier. sharp_rows: profile rows whose ring is a sharp edge."""
    g = Geo()
    c = Vector(center)
    rows = []
    for j, (r, z) in enumerate(profile):
        if r < 1e-6:
            rows.append([g.vert(c + Vector((0, 0, z)))])
        else:
            row = []
            for k in range(segs):
                a = 2 * math.pi * k / segs
                m = prof(j, a) if prof else 1.0
                row.append(g.vert(c + Vector((r * m * math.cos(a) * sx, r * m * math.sin(a) * sy, z))))
            rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                g.f.append((a[0], b[k2], b[k]))
            elif len(b) == 1:
                g.f.append((a[k], a[k2], b[0]))
            else:
                g.f.append((a[k], a[k2], b[k2], b[k]))
    for j in sharp_rows:
        row = rows[j]
        for k in range(len(row)):
            g.sharp.append((row[k], row[(k + 1) % len(row)]))
    # orientation: faces above wind outward when the profile runs bottom to top
    return g

def ellipsoid(c, r, segs=16, rings=10, rot=None):
    prof = [(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    g = lathe(prof, segs)
    M = Matrix.Translation(Vector(c))
    if rot is not None:
        M = M @ (rot.to_4x4() if not isinstance(rot, Matrix) or len(rot) == 3 else rot)
    M = M @ Matrix.Diagonal((r[0], r[1], r[2], 1))
    return g.transform(M)

def box(c, size, bev=0.3, segs=2, rot=None):
    """A rounded box: a superellipsoid-ish cube (bevelled), size = full extents."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev * min(size) * 0.5, segments=segs, affect="EDGES",
                        profile=0.5, clamp_overlap=True)
    g = Geo()
    m = {}
    for v in bm.verts:
        m[v] = g.vert(v.co)
    for f in bm.faces:
        g.f.append(tuple(m[v] for v in f.verts))
    bm.free()
    M = Matrix.Translation(Vector(c))
    if rot is not None:
        M = M @ rot.to_4x4()
    return g.transform(M)

def torus(c, R, r, segs=24, tsegs=8, sy=1.0, rot=None, rprof=None):
    """A ring about Z (major radius R, x/y scaled by (1, sy)), minor r. rprof(k, a) for the section."""
    g = Geo()
    grid = []
    for i in range(segs):
        t = 2 * math.pi * i / segs
        cc = Vector((R * math.cos(t), R * sy * math.sin(t), 0))
        n = Vector((sy * math.cos(t), math.sin(t), 0)).normalized()
        row = []
        for k in range(tsegs):
            p = 2 * math.pi * k / tsegs
            rr = r * (rprof(i, p) if rprof else 1.0)
            row.append(g.vert(cc + n * math.cos(p) * rr + Vector((0, 0, math.sin(p) * rr))))
        grid.append(row)
    for i in range(segs):
        for k in range(tsegs):
            i2, k2 = (i + 1) % segs, (k + 1) % tsegs
            g.f.append((grid[i][k], grid[i2][k], grid[i2][k2], grid[i][k2]))
    M = Matrix.Translation(Vector(c))
    if rot is not None:
        M = M @ rot.to_4x4()
    return g.transform(M)

def gem(c, w, h, facets=6, rot=None):
    """A cut crystal: a pointed top, a shorter point below."""
    g = lathe([(0, -h * 0.55), (w, 0), (w * 0.78, h * 0.42), (0, h)], facets)
    M = Matrix.Translation(Vector(c))
    if rot is not None:
        M = M @ rot.to_4x4()
    return g.transform(M)

def rot_to(d, roll=0.0):
    """Rotation taking +Z to d, then a roll about d."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    return (Quaternion(Vector(d).normalized(), roll) @ q).to_matrix()

def eul(x=0, y=0, z=0):
    from mathutils import Euler
    return Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_matrix()

# --------------------------------------------------------------- head --
class Head:
    """The sculpted chibi head: a big round cranium, full cheeks, a small soft chin, a flattish
    face and a gentle nose; surf(u, v) gives a point and normal on it for placing hair and ears."""
    def __init__(self, c, rx, ry, rz, chin=1.0, cheek=1.0, nose=1.0):
        self.c, self.rx, self.ry, self.rz = Vector(c), rx, ry, rz
        self.chin, self.cheek, self.nose = chin, cheek, nose

    def shape(self, d):
        """The head's surface point in direction d (unit, head space)."""
        x, y, z = d
        sx, sy, sz = self.rx, self.ry, self.rz
        lo = max(0.0, -z)
        # the jaw narrows toward the chin, the back narrows to the nape
        w = 1.0 - 0.20 * self.chin * lo ** 1.8
        dep = 1.0 - (0.26 if y > 0 else 0.10) * lo ** 1.5
        # the cranium swells up and back
        if z > 0:
            dep *= 1.0 + 0.06 * z * max(0.0, y)
            w *= 1.0 + 0.02 * z
        # the face is a little flatter than the skull
        if y < 0:
            dep *= 1.0 - 0.07 * (-y) * (1 - abs(z))
        p = Vector((x * sx * w, y * sy * dep, z * sz))
        # cheeks: soft fullness low on the face's sides
        ck = math.exp(-(((abs(x) - 0.55) / 0.30) ** 2 + ((z + 0.38) / 0.28) ** 2)) * (1 if y < 0 else 0)
        p += Vector((math.copysign(1, x) * 0.06 * sx, -0.05 * sy, 0)) * ck * self.cheek
        # the chin's tip comes forward a touch
        cn = math.exp(-((x / 0.30) ** 2 + ((z + 0.92) / 0.20) ** 2)) * (1 if y < 0 else 0)
        p += Vector((0, -0.05 * sy, -0.02 * sz)) * cn * self.chin
        # a small nose
        ns = math.exp(-((x / 0.085) ** 2 + ((z + 0.30) / 0.10) ** 2)) * (1 if y < 0 else 0)
        p += Vector((0, -0.045 * sy, 0)) * ns * self.nose
        return p

    def surf(self, u, v, lift=0.0, back=False):
        """Point on the head whose direction projects to x=u, z=v (front unless back), lifted
        along the normal by lift*rx; returns (point, normal) in world space."""
        y = math.sqrt(max(0.0, 1 - u * u - v * v))
        d = Vector((u, y if back else -y, v)).normalized()
        return self.at(d, lift)

    def at(self, d, lift=0.0):
        d = Vector(d).normalized()
        p = self.shape(d)
        e = 1e-3
        a = perp(d)
        b = d.cross(a)
        pa = self.shape((d + a * e).normalized())
        pb = self.shape((d + b * e).normalized())
        n = (pa - p).cross(pb - p).normalized()
        if n.dot(p) < 0:
            n = -n
        return self.c + p + n * self.rx * lift, n

    def sph(self, az, el, lift=0.0):
        """By angles: az 0 = front (-Y), +90 = the character's left (+X); el up from the equator."""
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        return self.at(d, lift)

    def mesh(self, segs=32, rings=22, scale=1.0, keep=None):
        """The head as a quad sphere-ish lathe, shaped. keep(d) -> bool drops faces (hair caps)."""
        g = Geo()
        rows = []
        for j in range(rings + 1):
            th = math.pi * j / rings
            z = -math.cos(th)
            r = math.sin(th)
            if j == 0 or j == rings:
                rows.append([g.vert(self.c + self.shape(Vector((0, 0, z))) * scale)])
                continue
            row = []
            for k in range(segs):
                a = 2 * math.pi * k / segs - math.pi / 2
                d = Vector((r * math.cos(a), r * math.sin(a), z))
                row.append(g.vert(self.c + self.shape(d) * scale))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for k in range(segs):
                k2 = (k + 1) % segs
                if len(a) == 1:
                    face = (a[0], b[k2], b[k])
                elif len(b) == 1:
                    face = (a[k], a[k2], b[0])
                else:
                    face = (a[k], a[k2], b[k2], b[k])
                if keep is not None:
                    cen = sum((g.v[i] for i in face), Vector()) / len(face) - self.c
                    if not keep(cen.normalized()):
                        continue
                g.f.append(face)
        return g

# --------------------------------------------------------------- hair --
def lock(pts, widths, thick, center, segs=8, curl=0.35, n=None, twist=0.0, root_cap=True, tip="point"):
    """A clump of hair: a lens-shaped ribbon swept through pts, its flat side facing away from
    `center`, curving round it (curl), tapering to a point. widths/thick: per control point."""
    pts = [Vector(p) for p in pts]
    n = n or max(6, len(pts) * 3)
    P = catmull(pts, n)
    W = interp_list(list(widths), n)
    Th = interp_list(list(thick), n) if isinstance(thick, (list, tuple)) else [thick] * n
    center = Vector(center)
    g = Geo()
    rings = []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        out = P[i] - center
        out = (out - t * out.dot(t)).normalized()
        side = t.cross(out).normalized()
        if twist:
            q = Quaternion(t, twist * i / (n - 1))
            out, side = q @ out, q @ side
        w, th = W[i], Th[i]
        row = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            # lens: thick in the middle, sharp at the edges; bent round the head (curl)
            x = ca * w
            y = sa * th * (abs(sa) ** 0.3) - curl * (ca * ca) * w * 0.35
            row.append(g.vert(P[i] + side * x + out * y))
        rings.append(row)
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            g.f.append((a[k], a[k2], b[k2], b[k]))
    if root_cap:
        cv = g.vert(P[0] - (P[1] - P[0]).normalized() * 0.002)
        for k in range(segs):
            g.f.append((rings[0][(k + 1) % segs], rings[0][k], cv))
    tipv = g.vert(P[-1] + (P[-1] - P[-2]).normalized() * (W[-1] + 0.004))
    for k in range(segs):
        g.f.append((rings[-1][k], rings[-1][(k + 1) % segs], tipv))
    g.f = [tuple(reversed(f)) for f in g.f]
    return g

# ------------------------------------------------------------ builder --
class Builder:
    """Collects parts; finish() makes one mesh object, weighted to an armature's bones."""
    def __init__(self, name, bones=None):
        self.name = name
        self.V, self.F, self.FMAT, self.FCOL, self.SMOOTH, self.W = [], [], [], [], [], []
        self.SHARP = []
        self.UVF = []      # per face: None (palette) or a callable p -> (u, v)
        self.bones = bones or {}
        self.face_uv = None

    def add(self, g, col, w, mat="Body", smooth=True, uv=None):
        """col: a palette hex; w: a bone name, a dict, or a callable p -> {bone: weight}."""
        base = len(self.V)
        for p in g.v:
            self.V.append(p.copy())
            if isinstance(w, str):
                self.W.append({w: 1.0})
            elif isinstance(w, dict):
                self.W.append(dict(w))
            else:
                self.W.append(w(p))
        for f in g.f:
            self.F.append(tuple(base + i for i in f))
            self.FMAT.append(mat)
            self.FCOL.append(col)
            self.SMOOTH.append(smooth)
            self.UVF.append(uv)
        for a, b in g.sharp:
            self.SHARP.append((base + a, base + b))
        return g

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    # -- weights --
    def chain(self, names, power=4.0, bias=None):
        """Inverse-distance blend over the bones named (rest segments)."""
        segs = [(n, Vector(self.bones[n][0]), Vector(self.bones[n][1])) for n in names]
        bias = bias or {}

        def f(p):
            ws = {}
            for n, a, b in segs:
                ab = b - a
                t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
                d = (a + ab * t - p).length
                ws[n] = bias.get(n, 1.0) / (d ** power + 1e-7)
            s = sum(ws.values())
            return {k: v / s for k, v in ws.items()}
        return f

    def finish(self, palette, face_img=None, mats=None):
        """palette: Palette (resolves colours to UVs). mats: {name: bpy material}."""
        me = bpy.data.meshes.new(self.name)
        bm = bmesh.new()
        bv = [bm.verts.new(p) for p in self.V]
        bm.verts.ensure_lookup_table()
        uvl = bm.loops.layers.uv.new("UVMap")
        order = [m for m in ("Body", "Jacket", "Face", "Glow") if m in set(self.FMAT)]
        order += sorted(set(self.FMAT) - set(order))
        midx = {m: i for i, m in enumerate(order)}
        made = []
        for fi, f in enumerate(self.F):
            try:
                face = bm.faces.new([bv[i] for i in f])
            except ValueError:
                made.append(None)
                continue
            face.material_index = midx[self.FMAT[fi]]
            face.smooth = self.SMOOTH[fi]
            uvf = self.UVF[fi]
            for loop in face.loops:
                if uvf is not None:
                    loop[uvl].uv = uvf(loop.vert.co)
                else:
                    loop[uvl].uv = palette.uv(self.FCOL[fi])
            made.append(face)
        bm.to_mesh(me)
        bm.free()
        # sharp edges
        if self.SHARP:
            key = {}
            for e in me.edges:
                key[tuple(sorted(e.vertices))] = e.index
            attr = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
            for a, b in self.SHARP:
                i = key.get(tuple(sorted((a, b))))
                if i is not None:
                    attr.data[i].value = True
        for m in order:
            me.materials.append(mats[m])
        ob = bpy.data.objects.new(self.name, me)
        # weights: keep the four strongest, normalised
        groups = {}
        for i, w in enumerate(self.W):
            top = sorted(w.items(), key=lambda kv: -kv[1])[:4]
            s = sum(v for _, v in top) or 1.0
            for n, v in top:
                if v / s < 0.01:
                    continue
                if n not in groups:
                    groups[n] = ob.vertex_groups.new(name=n)
                groups[n].add([i], v / s, "REPLACE")
        return ob

# ------------------------------------------------------------- palette --
class Palette:
    """Flat colour swatches in a small texture: 8 x 8 cells of 8 px (64 x 64)."""
    N, CELL = 8, 8

    def __init__(self):
        self.cols = []

    def uv(self, hexc):
        if hexc not in self.cols:
            self.cols.append(hexc)
        i = self.cols.index(hexc)
        cx, cy = i % self.N, i // self.N
        return ((cx + 0.5) / self.N, 1.0 - (cy + 0.5) / self.N)

    def image(self, name):
        S = self.N * self.CELL
        px = np.ones((S, S, 4), dtype=np.float32)
        for i, h in enumerate(self.cols):
            cx, cy = i % self.N, i // self.N
            r, g, b = rgb(h)
            # image rows go bottom-up in Blender
            y0 = S - (cy + 1) * self.CELL
            px[y0:y0 + self.CELL, cx * self.CELL:(cx + 1) * self.CELL, :3] = (r, g, b)
        im = bpy.data.images.new(name, S, S, alpha=True)
        im.colorspace_settings.name = "sRGB"
        im.pixels.foreach_set(px.ravel())
        im.pack()
        return im

def np_image(name, arr):
    """A Blender image from an (H, W, 4) float array, top row first, sRGB values."""
    H, W = arr.shape[:2]
    im = bpy.data.images.new(name, W, H, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).astype(np.float32).ravel())
    im.pack()
    return im

# ----------------------------------------------------------- materials --
def pbr_material(name, image, emissive=None, strength=1.0, base=(1, 1, 1, 1)):
    """A glTF-friendly material: Principled BSDF, base colour from the image (x base factor),
    rough and not metal; emissive: the image as emission too, at `strength`."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest" if image.size[0] <= 64 else "Linear"
    tex.name = "Albedo"
    if base != (1, 1, 1, 1):
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[7].default_value = base
        nt.links.new(tex.outputs[0], mul.inputs[6])
        nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    if emissive:
        nt.links.new(tex.outputs[0], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return m
