"""Geometry kernel for rbx_mesh.py (standard library only).

Closed triangle meshes with per-vertex colour: shapes (rounded boxes, smooth lathes, tubes along paths,
bevelled extrusions, blobs from smooth-blended primitives), modifiers (subdivide, smooth, noise, twist,
taper, bend, inflate), crease-aware normals, baked shading into vertex colours, GLB and OBJ writers and a
z-buffer preview renderer.

Units are studs, Y is up, faces are counter-clockwise seen from outside.
"""
import json
import math
import random
import struct

TRIANGLE_LIMIT = 20000      # per mesh: https://create.roblox.com/docs/art/modeling/specifications
VERTEX_LIMIT = 65535


def hex_rgb(value):
    s = str(value).lstrip("#")
    if len(s) != 6:
        raise ValueError("colour must be #RRGGBB, got %r" % (value,))
    try:
        return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        raise ValueError("colour must be #RRGGBB, got %r" % (value,))


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 1.0, 0.0)


def rot_matrix(rotate):
    rx, ry, rz = [math.radians(a) for a in rotate]
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    # applied in the order X, then Y, then Z
    return ((cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz),
            (cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz),
            (-sy, sx * cy, cx * cy))


class Mesh:
    def __init__(self, verts=None, faces=None):
        self.v = verts or []
        self.f = faces or []
        self.col = None         # per-vertex (r, g, b)
        self.tint = None        # per-face brightness multiplier
        self.fcol = None        # per-face (r, g, b): overrides the vertex colours (block models)
        self.voxel = False      # built from blocks: edges may be shared by more than two faces
        self.crease = 35.0      # edges sharper than this stay hard
        self.top = ""           # name of the top-level part this belongs to
        self.material = None

    def add(self, x, y, z):
        self.v.append([float(x), float(y), float(z)])
        return len(self.v) - 1

    def quad(self, a, b, c, d):
        self.f.append((a, b, c))
        self.f.append((a, c, d))

    def copy(self):
        m = Mesh([list(p) for p in self.v], list(self.f))
        m.col = list(self.col) if self.col else None
        m.tint = list(self.tint) if self.tint else None
        m.fcol = list(self.fcol) if self.fcol else None
        m.voxel = self.voxel
        if hasattr(self, "name"):
            m.name = self.name
        m.crease, m.top, m.material = self.crease, self.top, self.material
        if hasattr(self, "base"):
            m.base = self.base
        return m

    def transform(self, at=(0, 0, 0), rotate=(0, 0, 0), scale=(1, 1, 1)):
        if isinstance(scale, (int, float)):
            scale = (scale, scale, scale)
        r = rot_matrix(rotate)
        for p in self.v:
            x, y, z = p[0] * scale[0], p[1] * scale[1], p[2] * scale[2]
            p[0] = r[0][0] * x + r[0][1] * y + r[0][2] * z + at[0]
            p[1] = r[1][0] * x + r[1][1] * y + r[1][2] * z + at[1]
            p[2] = r[2][0] * x + r[2][1] * y + r[2][2] * z + at[2]
        if scale[0] * scale[1] * scale[2] < 0:
            self.flip()
        return self

    def flip(self):
        self.f = [(a, c, b) for a, b, c in self.f]
        return self

    def bounds(self):
        if not self.v:
            return [0, 0, 0], [0, 0, 0]
        return ([min(p[i] for p in self.v) for i in range(3)], [max(p[i] for p in self.v) for i in range(3)])

    def volume(self):
        vol = 0.0
        for a, b, c in self.f:
            p, q, r = self.v[a], self.v[b], self.v[c]
            vol += _dot(p, _cross(q, r))
        return vol / 6.0

    def closed(self):
        edges = {}
        for a, b, c in self.f:
            for e in ((a, b), (b, c), (c, a)):
                edges[e] = edges.get(e, 0) + 1
        return bool(edges) and all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())

    def face_normals(self):
        out = []
        for a, b, c in self.f:
            out.append(_cross(_sub(self.v[b], self.v[a]), _sub(self.v[c], self.v[a])))     # length = 2 x area
        return out

    def vertex_normals(self):
        acc = [[0.0, 0.0, 0.0] for _ in self.v]
        for (a, b, c), n in zip(self.f, self.face_normals()):
            for i in (a, b, c):
                acc[i][0] += n[0]; acc[i][1] += n[1]; acc[i][2] += n[2]
        return [_norm(n) for n in acc]

    def neighbours(self):
        nb = [set() for _ in self.v]
        for a, b, c in self.f:
            nb[a].update((b, c)); nb[b].update((a, c)); nb[c].update((a, b))
        return nb


def merge(meshes):
    out = Mesh()
    out.col, out.tint = [], []
    for m in meshes:
        off = len(out.v)
        out.v += [list(p) for p in m.v]
        out.f += [(a + off, b + off, c + off) for a, b, c in m.f]
        out.col += list(m.col) if m.col else [(0.63, 0.63, 0.63)] * len(m.v)
        out.tint += list(m.tint) if m.tint else [1.0] * len(m.f)
    return out


# ------------------------------------------------------------------ curves
def catmull(points, steps, closed=False):
    """Smooth a polyline of tuples (any dimension) through its points."""
    pts = [tuple(float(c) for c in p) for p in points]
    if steps <= 1 or len(pts) < 3:
        return pts
    n = len(pts)
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1, p2 = pts[i % n], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        for s in range(steps):
            t = s / float(steps)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    if not closed:
        out.append(pts[-1])
    return out


# ------------------------------------------------------------------ shapes
def box(w=1, h=1, d=1):
    m = Mesh()
    x, y, z = w / 2.0, h / 2.0, d / 2.0
    for p in ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)):
        m.add(*p)
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (1, 2, 6, 5), (0, 4, 7, 3)):
        m.quad(*q)
    return m


def rounded_box(w=1, h=1, d=1, radius=0.1, segments=3):
    """A box with rounded edges and corners: the single biggest step from 'programmer art' to a made object."""
    half = (w / 2.0, h / 2.0, d / 2.0)
    r = max(1e-4, min(radius, min(half) * 0.999))
    s = max(1, int(segments))
    axes = []
    for H in half:
        inner = H - r
        coords = [-H + r * i / float(s) for i in range(s)] + [-inner, inner] + [H - r * i / float(s) for i in range(s - 1, -1, -1)]
        if inner < 1e-9:
            coords = [-H + r * i / float(s) for i in range(s)] + [0.0] + [H - r * i / float(s) for i in range(s - 1, -1, -1)]
        axes.append(coords)
    nx, ny, nz = [len(a) - 1 for a in axes]
    m = Mesh()
    ids = {}

    def vid(i, j, k):
        key = (i, j, k)
        if key not in ids:
            p = (axes[0][i], axes[1][j], axes[2][k])
            q = [max(-(half[a] - r), min(half[a] - r, p[a])) for a in range(3)]
            dvec = (p[0] - q[0], p[1] - q[1], p[2] - q[2])
            ln = math.sqrt(_dot(dvec, dvec))
            if ln > 1e-12:
                p = (q[0] + dvec[0] / ln * r, q[1] + dvec[1] / ln * r, q[2] + dvec[2] / ln * r)
            ids[key] = m.add(*p)
        return ids[key]

    def face(fixed, value, na, nb, flip):
        for a in range(na):
            for b in range(nb):
                def idx(u, v):
                    c = [0, 0, 0]
                    c[fixed] = value
                    c[(fixed + 1) % 3] = u
                    c[(fixed + 2) % 3] = v
                    return vid(*c)
                q = (idx(a, b), idx(a + 1, b), idx(a + 1, b + 1), idx(a, b + 1))
                m.quad(*(q if not flip else q[::-1]))
    n = (nx, ny, nz)
    for axis in range(3):
        na, nb = n[(axis + 1) % 3], n[(axis + 2) % 3]
        face(axis, n[axis], na, nb, False)
        face(axis, 0, na, nb, True)
    if m.volume() < 0:
        m.flip()
    return m


def lathe(profile, sides=16, smooth=0):
    """Spin a side outline [(radius, y), ...] (bottom to top) around the Y axis. smooth > 0 rounds the outline."""
    pts = [(max(0.0, float(r)), float(y)) for r, y in profile]
    if len(pts) < 2:
        raise ValueError("a lathe profile needs at least 2 points")
    if sides < 3:
        raise ValueError("sides must be 3 or more")
    if smooth and len(pts) > 2:
        pts = [(max(0.0, r), y) for r, y in catmull(pts, int(smooth) + 1)]
    if pts[0][0] > 1e-9:
        pts.insert(0, (0.0, pts[0][1]))
    if pts[-1][0] > 1e-9:
        pts.append((0.0, pts[-1][1]))
    clean = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-9 or abs(p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    pts = clean
    m = Mesh()
    rings = []
    for r, y in pts:
        if r <= 1e-9:
            rings.append([m.add(0, y, 0)])
        else:
            rings.append([m.add(r * math.cos(2 * math.pi * i / sides), y, r * math.sin(2 * math.pi * i / sides))
                          for i in range(sides)])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(lo) == 1 and len(hi) == 1:
                continue
            if len(lo) == 1:
                m.f.append((lo[0], hi[i], hi[j]))
            elif len(hi) == 1:
                m.f.append((lo[j], lo[i], hi[0]))
            else:
                m.quad(lo[i], hi[i], hi[j], lo[j])
    return m


def cylinder(r=0.5, h=1, sides=16, bevel=0.0):
    b = min(bevel, r * 0.9, h * 0.45)
    if b > 0:
        return lathe([(r - b, -h / 2.0), (r, -h / 2.0 + b), (r, h / 2.0 - b), (r - b, h / 2.0)], sides)
    return lathe([(r, -h / 2.0), (r, h / 2.0)], sides)


def cone(r=0.5, h=1, sides=16, r_top=0.0):
    return lathe([(r, -h / 2.0), (r_top, h / 2.0)], sides)


def capsule(r=0.3, h=1.2, sides=16, rings=4):
    body = max(0.0, h / 2.0 - r)
    prof = [(r * math.cos(math.radians(-90 + 90.0 * i / rings)), -body + r * math.sin(math.radians(-90 + 90.0 * i / rings)))
            for i in range(rings + 1)]
    prof += [(r * math.cos(math.radians(90.0 * i / rings)), body + r * math.sin(math.radians(90.0 * i / rings)))
             for i in range(rings + 1)]
    return lathe(prof, sides)


def sphere(r=0.5, detail=2):
    t = (1 + math.sqrt(5)) / 2
    m = Mesh()
    for p in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
              (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)):
        m.add(*p)
    m.f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
           (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
           (8, 6, 7), (9, 8, 1)]
    for _ in range(max(0, min(5, int(detail)))):
        subdivide(m)
    for p in m.v:
        n = math.sqrt(_dot(p, p))
        p[0], p[1], p[2] = p[0] * r / n, p[1] * r / n, p[2] * r / n
    return m


def torus(r=0.5, tube=0.15, sides=24, tube_sides=10):
    m = Mesh()
    for i in range(sides):
        a = 2 * math.pi * i / sides
        for j in range(tube_sides):
            b = 2 * math.pi * j / tube_sides
            m.add((r + tube * math.cos(b)) * math.cos(a), tube * math.sin(b), (r + tube * math.cos(b)) * math.sin(a))
    for i in range(sides):
        for j in range(tube_sides):
            a, b = i * tube_sides + j, i * tube_sides + (j + 1) % tube_sides
            c, d = ((i + 1) % sides) * tube_sides + (j + 1) % tube_sides, ((i + 1) % sides) * tube_sides + j
            m.quad(a, b, c, d)
    return m


def tube(path, radius=0.2, sides=10, smooth=4, cap="round", squash=1.0):
    """Sweep a circle along a 3D path: branches, handles, horns, tails, pipes, ropes. radius may be one number or
    a list (one per path point, interpolated), and 0 at an end makes a point. cap: round, flat."""
    pts = [tuple(float(c) for c in p) for p in path]
    if len(pts) < 2:
        raise ValueError("a tube path needs at least 2 points")
    radii = [float(radius)] * len(pts) if isinstance(radius, (int, float)) else [float(x) for x in radius]
    if len(radii) != len(pts):
        raise ValueError("give one radius, or one radius per path point")
    joined = [p + (r,) for p, r in zip(pts, radii)]
    joined = catmull(joined, int(smooth)) if smooth and len(pts) > 2 else joined
    pts = [j[:3] for j in joined]
    radii = [max(0.0, j[3]) for j in joined]
    if cap == "round":
        for end in (0, -1):
            r = radii[end]
            if r > 1e-6:
                a, b = (pts[0], pts[1]) if end == 0 else (pts[-1], pts[-2])
                d = _norm(_sub(a, b))
                extra = [((a[0] + d[0] * r * k, a[1] + d[1] * r * k, a[2] + d[2] * r * k), r * math.sqrt(max(0.0, 1 - k * k)))
                         for k in (0.5, 0.85, 1.0)]
                if end == 0:
                    pts = [e[0] for e in reversed(extra)] + pts
                    radii = [e[1] for e in reversed(extra)] + radii
                else:
                    pts = pts + [e[0] for e in extra]
                    radii = radii + [e[1] for e in extra]
    # parallel-transport frames so the tube does not twist
    tangents = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        tangents.append(_norm(_sub(b, a)))
    t0 = tangents[0]
    ref = (0.0, 1.0, 0.0) if abs(t0[1]) < 0.9 else (1.0, 0.0, 0.0)
    normal = _norm(_cross(t0, ref))
    m = Mesh()
    rings = []
    for i, (p, t, r) in enumerate(zip(pts, tangents, radii)):
        if i > 0:
            normal = _norm(_sub(normal, tuple(c * _dot(normal, t) for c in t)))
        binorm = _cross(t, normal)
        if r <= 1e-6:
            rings.append([m.add(*p)])
        else:
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                ca, sa = math.cos(a) * r, math.sin(a) * r * squash
                ring.append(m.add(p[0] + normal[0] * ca + binorm[0] * sa, p[1] + normal[1] * ca + binorm[1] * sa,
                                  p[2] + normal[2] * ca + binorm[2] * sa))
            rings.append(ring)
    if len(rings[0]) > 1:
        rings.insert(0, [m.add(*pts[0])])
    if len(rings[-1]) > 1:
        rings.append([m.add(*pts[-1])])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(lo) == 1 and len(hi) == 1:
                continue
            if len(lo) == 1:
                m.f.append((lo[0], hi[j], hi[i]))
            elif len(hi) == 1:
                m.f.append((lo[i], lo[j], hi[0]))
            else:
                m.quad(lo[i], lo[j], hi[j], hi[i])
    if m.volume() < 0:
        m.flip()
    return m


def _area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2.0


def triangulate(poly):
    idx = list(range(len(poly)))
    out = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(cross(a, b, poly[j]) >= -1e-12 and cross(b, c, poly[j]) >= -1e-12 and cross(c, a, poly[j]) >= -1e-12
                   for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2))
            idx.pop(k)
            clipped = True
            break
        if not clipped:
            raise ValueError("could not triangulate the outline: it must be a simple polygon (no crossing edges, "
                             "no repeated points)")
    out.append(tuple(idx))
    return out


def _inset(poly, amount):
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*e1) or 1.0, math.hypot(*e2) or 1.0
        n1 = (-e1[1] / l1, e1[0] / l1)          # inward for a counter-clockwise polygon
        n2 = (-e2[1] / l2, e2[0] / l2)
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        scale = amount / max(k, 0.35)
        out.append((p1[0] + (n1[0] + n2[0]) * scale, p1[1] + (n1[1] + n2[1]) * scale))
    return out


def extrude(points, depth=0.3, bevel=0.0, smooth=0):
    """Give a flat outline [(x, y), ...] thickness along Z. bevel chamfers the front and back edges; smooth > 0
    rounds the outline through its points."""
    poly = [(float(x), float(y)) for x, y in points]
    if smooth and len(poly) > 2:
        poly = [tuple(p) for p in catmull(poly, int(smooth) + 1, closed=True)]
    if len(poly) < 3:
        raise ValueError("an outline needs at least 3 points")
    if abs(_area(poly)) < 1e-9:
        raise ValueError("the outline has no area")
    if _area(poly) < 0:
        poly.reverse()
    n = len(poly)
    tris = triangulate(poly)
    b = min(float(bevel), depth * 0.45)
    inner = None
    if b > 1e-6:
        inner = _inset(poly, b)
        try:
            if _area(inner) <= 0:
                raise ValueError
            tris_in = triangulate(inner)
        except ValueError:
            inner = None                      # the outline is too thin for this bevel: leave the edge sharp
    m = Mesh()
    if inner is None:
        rings = [[m.add(x, y, depth / 2.0) for x, y in poly], [m.add(x, y, -depth / 2.0) for x, y in poly]]
        front, back, caps = rings[0], rings[1], tris
    else:
        rings = [[m.add(x, y, depth / 2.0) for x, y in inner], [m.add(x, y, depth / 2.0 - b) for x, y in poly],
                 [m.add(x, y, -depth / 2.0 + b) for x, y in poly], [m.add(x, y, -depth / 2.0) for x, y in inner]]
        front, back, caps = rings[0], rings[-1], tris_in
    for a, bb, c in caps:
        m.f.append((front[a], front[bb], front[c]))
        m.f.append((back[a], back[c], back[bb]))
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            m.quad(lo[i], hi[i], hi[j], lo[j])
    return m


def star(points=5, r=0.5, r_inner=0.22, depth=0.2, bevel=0.0):
    out = []
    for i in range(points * 2):
        a = math.radians(90 + i * 180.0 / points)
        rr = r if i % 2 == 0 else r_inner
        out.append((rr * math.cos(a), rr * math.sin(a)))
    return extrude(out, depth, bevel)


def heart(size=1.0, depth=0.3, bevel=0.0, steps=40):
    out = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((-x / 34.0 * size, (y + 2.5) / 34.0 * size))
    return extrude(out, depth, bevel)


def prism(sides=6, r=0.5, h=1.0, bevel=0.0):
    return cylinder(r, h, sides, bevel)


def wedge(w=1, h=1, d=1):
    """A ramp: full height at the back (-Z), zero at the front (+Z). Roofs, ramps, blades."""
    m = extrude([(-d / 2.0, -h / 2.0), (d / 2.0, -h / 2.0), (-d / 2.0, h / 2.0)], w)
    m.transform(rotate=(0, -90, 0))
    return m


def arch(w=2, h=2, thickness=0.3, depth=0.5, segments=10):
    """A doorway or window arch: two legs and a half circle on top."""
    ro = w / 2.0
    ri = max(0.01, ro - thickness)
    straight = max(0.0, h - ro)
    outer = [(ro, 0.0)] + [(ro * math.cos(math.pi * i / segments), straight + ro * math.sin(math.pi * i / segments))
                           for i in range(segments + 1)] + [(-ro, 0.0)]
    inner = [(-ri, 0.0)] + [(-ri * math.cos(math.pi * i / segments), straight + ri * math.sin(math.pi * i / segments))
                            for i in range(segments + 1)] + [(ri, 0.0)]
    pts = []
    for p in outer + inner:
        if not pts or abs(p[0] - pts[-1][0]) > 1e-9 or abs(p[1] - pts[-1][1]) > 1e-9:
            pts.append(p)
    return extrude(pts, depth)


def gear(teeth=10, r=1.0, tooth=0.22, depth=0.3, bevel=0.03):
    """A toothed wheel lying in the XY plane: machines, clocks, mechanisms. r is the outer radius."""
    teeth = max(4, int(teeth))
    inner = r - tooth
    pts = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth
        step = 2 * math.pi / teeth
        for frac, rad in ((0.0, inner), (0.18, inner), (0.3, r), (0.7, r), (0.82, inner)):
            a = a0 + step * frac
            pts.append((rad * math.cos(a), rad * math.sin(a)))
    return extrude(pts, depth, bevel)


def stud(size=1.0, sides=10):
    """One raised stud as used on classic bricks, sitting on y = 0. size is the block size it belongs to."""
    return lathe([(0.3 * size, 0.0), (0.3 * size, 0.17 * size)], sides)


def brick(w=4, h=1.2, d=2, studs=True, stud_size=1.0, sides=10, radius=0.03):
    """A classic toy brick: a box with a grid of round studs on top (one per stud_size). The base sits on y = 0."""
    body = rounded_box(w, h, d, radius, 1).transform(at=(0, h / 2.0, 0)) if radius > 0 else box(w, h, d).transform(at=(0, h / 2.0, 0))
    if not studs:
        return body
    nx, nz = max(1, int(round(w / stud_size))), max(1, int(round(d / stud_size)))
    if nx * nz > 400:
        raise ValueError("a brick this size would get %d studs; raise stud_size" % (nx * nz))
    parts = [body]
    for i in range(nx):
        for k in range(nz):
            parts.append(stud(stud_size, sides).transform(at=(-w / 2.0 + (i + 0.5) * w / nx, h, -d / 2.0 + (k + 0.5) * d / nz)))
    out = Mesh()
    for part in parts:
        off = len(out.v)
        out.v += part.v
        out.f += [(a + off, b + off, c + off) for a, b, c in part.f]
    return out


# ------------------------------------------------------------------ blobs (smooth-blended primitives)
def _blob_item(it):
    kind = it.get("type", "sphere")
    if kind == "sphere":
        c, r = [float(x) for x in it["at"]], float(it["r"])
        return (lambda x, y, z: math.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r,
                [c[i] - r for i in range(3)], [c[i] + r for i in range(3)])
    if kind == "ellipsoid":
        c, r = [float(x) for x in it["at"]], [max(1e-6, float(x)) for x in it["r"]]
        mn = min(r)

        def f(x, y, z):
            k = math.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
            return (k - 1.0) * mn
        return f, [c[i] - r[i] for i in range(3)], [c[i] + r[i] for i in range(3)]
    if kind == "capsule":
        a, b = [float(x) for x in it["a"]], [float(x) for x in it["b"]]
        r1 = float(it["r"])
        r2 = float(it.get("r2", r1))
        ab = _sub(b, a)
        den = _dot(ab, ab) or 1e-12

        def f(x, y, z):
            t = max(0.0, min(1.0, ((x - a[0]) * ab[0] + (y - a[1]) * ab[1] + (z - a[2]) * ab[2]) / den))
            dx, dy, dz = x - a[0] - ab[0] * t, y - a[1] - ab[1] * t, z - a[2] - ab[2] * t
            return math.sqrt(dx * dx + dy * dy + dz * dz) - (r1 + (r2 - r1) * t)
        rm = max(r1, r2)
        return f, [min(a[i], b[i]) - rm for i in range(3)], [max(a[i], b[i]) + rm for i in range(3)]
    if kind == "box":
        c, s = [float(x) for x in it["at"]], [float(x) / 2.0 for x in it["size"]]
        rd = float(it.get("round", 0.0))

        def f(x, y, z):
            qx, qy, qz = abs(x - c[0]) - s[0] + rd, abs(y - c[1]) - s[1] + rd, abs(z - c[2]) - s[2] + rd
            return math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, qy, qz), 0.0) - rd
        return f, [c[i] - s[i] for i in range(3)], [c[i] + s[i] for i in range(3)]
    raise ValueError("unknown blob item type %r (use sphere, ellipsoid, capsule, box)" % (kind,))


def blob(items, blend=0.3, resolution=32):
    """Melt primitives into one smooth organic surface: creatures, clouds, foliage, rocks, drips. Each item is
    {"type": "sphere"|"ellipsoid"|"capsule"|"box", ...}; "subtract": true carves it out. blend is how far
    neighbouring items flow into each other; resolution is the grid size (16-72, cost grows with its cube)."""
    if not items:
        raise ValueError("a blob needs at least one item")
    res = max(8, min(72, int(resolution)))
    k = max(1e-4, float(blend))
    funcs = [(_blob_item(it), bool(it.get("subtract"))) for it in items]
    solid = [f for f, sub in funcs if not sub]
    if not solid:
        raise ValueError("a blob needs at least one item that is not subtracted")
    lo = [min(f[1][i] for f in solid) for i in range(3)]
    hi = [max(f[2][i] for f in solid) for i in range(3)]
    size = max(hi[i] - lo[i] for i in range(3))
    cell = size / res
    pad = cell * 2 + k * 0.5
    lo = [c - pad for c in lo]
    n = [int(math.ceil((hi[i] + pad - lo[i]) / cell)) for i in range(3)]
    nx, ny, nz = n[0] + 1, n[1] + 1, n[2] + 1
    BIG = 1e9
    val = [BIG] * (nx * ny * nz)

    def span(a, b, axis, count):
        return max(0, int(math.floor((a - lo[axis]) / cell))), min(count, int(math.ceil((b - lo[axis]) / cell)) + 1)
    for (f, blo, bhi), sub in funcs:
        m = k + cell * 2
        x0, x1 = span(blo[0] - m, bhi[0] + m, 0, nx)
        y0, y1 = span(blo[1] - m, bhi[1] + m, 1, ny)
        z0, z1 = span(blo[2] - m, bhi[2] + m, 2, nz)
        for iz in range(z0, z1):
            z = lo[2] + iz * cell
            for iy in range(y0, y1):
                y = lo[1] + iy * cell
                base = (iz * ny + iy) * nx
                for ix in range(x0, x1):
                    d = f(lo[0] + ix * cell, y, z)
                    cur = val[base + ix]
                    if sub:
                        if cur < BIG:
                            h = max(k - abs(-d - cur), 0.0) / k
                            val[base + ix] = max(cur, -d) + h * h * k * 0.25
                    elif cur >= BIG:
                        val[base + ix] = d
                    else:
                        h = max(k - abs(d - cur), 0.0) / k
                        val[base + ix] = min(cur, d) - h * h * k * 0.25
    # surface nets: one vertex per cell the surface passes through, placed at the mean of the edge crossings
    m = Mesh()
    cellv = {}
    corners = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1))
    cedges = ((0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7))
    for iz in range(nz - 1):
        for iy in range(ny - 1):
            for ix in range(nx - 1):
                base = (iz * ny + iy) * nx + ix
                vals = (val[base], val[base + 1], val[base + nx], val[base + nx + 1],
                        val[base + nx * ny], val[base + nx * ny + 1], val[base + nx * ny + nx], val[base + nx * ny + nx + 1])
                neg = sum(1 for v in vals if v < 0)
                if neg == 0 or neg == 8:
                    continue
                sx = sy = sz = 0.0
                cnt = 0
                for a, b in cedges:
                    va, vb = vals[a], vals[b]
                    if (va < 0) != (vb < 0):
                        t = va / (va - vb)
                        ca, cb = corners[a], corners[b]
                        sx += ca[0] + (cb[0] - ca[0]) * t
                        sy += ca[1] + (cb[1] - ca[1]) * t
                        sz += ca[2] + (cb[2] - ca[2]) * t
                        cnt += 1
                cellv[(ix, iy, iz)] = m.add(lo[0] + (ix + sx / cnt) * cell, lo[1] + (iy + sy / cnt) * cell,
                                            lo[2] + (iz + sz / cnt) * cell)
    for iz in range(1, nz - 1):
        for iy in range(1, ny - 1):
            for ix in range(1, nx - 1):
                base = (iz * ny + iy) * nx + ix
                v0 = val[base]
                for axis, step in ((0, 1), (1, nx), (2, nx * ny)):
                    v1 = val[base + step]
                    if (v0 < 0) == (v1 < 0):
                        continue
                    if axis == 0:
                        q = [(ix, iy - 1, iz - 1), (ix, iy, iz - 1), (ix, iy, iz), (ix, iy - 1, iz)]
                    elif axis == 1:
                        q = [(ix - 1, iy, iz - 1), (ix - 1, iy, iz), (ix, iy, iz), (ix, iy, iz - 1)]
                    else:
                        q = [(ix - 1, iy - 1, iz), (ix, iy - 1, iz), (ix, iy, iz), (ix - 1, iy, iz)]
                    try:
                        ids = [cellv[c] for c in q]
                    except KeyError:
                        continue
                    if v0 < 0:
                        m.quad(ids[0], ids[1], ids[2], ids[3])
                    else:
                        m.quad(ids[3], ids[2], ids[1], ids[0])
    if not m.f:
        raise ValueError("the blob is empty: items too small for this resolution, or everything was subtracted")
    if m.volume() < 0:
        m.flip()
    return m


SHAPES = {"box": box, "rounded_box": rounded_box, "cylinder": cylinder, "cone": cone, "capsule": capsule,
          "sphere": sphere, "torus": torus, "lathe": lathe, "tube": tube, "extrude": extrude, "star": star,
          "heart": heart, "prism": prism, "wedge": wedge, "arch": arch, "blob": blob, "gear": gear, "brick": brick}


# ------------------------------------------------------------------ modifiers
def subdivide(m, times=1):
    """Split every triangle in four without moving anything: more points for noise, bend and twist to work on."""
    for _ in range(int(times)):
        cache, faces = {}, []

        def mid(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in cache:
                cache[key] = m.add(*[(m.v[a][i] + m.v[b][i]) / 2 for i in range(3)])
            return cache[key]
        for a, b, c in m.f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        m.f = faces
    return m


def loop_subdivide(m, times=1):
    """Loop subdivision: four times the triangles and a rounded, organic surface. Hard corners melt away."""
    for _ in range(int(times)):
        opp, nb = {}, m.neighbours()
        for a, b, c in m.f:
            for x, y, z in ((a, b, c), (b, c, a), (c, a, b)):
                opp.setdefault((x, y) if x < y else (y, x), []).append(z)
        old = [list(p) for p in m.v]
        for i, p in enumerate(old):
            k = len(nb[i])
            if k < 3:
                continue
            beta = 3.0 / 16 if k == 3 else 3.0 / (8 * k)
            s = [sum(old[j][a] for j in nb[i]) for a in range(3)]
            m.v[i] = [(1 - k * beta) * p[a] + beta * s[a] for a in range(3)]
        cache = {}

        def edge(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in cache:
                o = opp.get(key, [])
                if len(o) == 2:
                    cache[key] = m.add(*[0.375 * (old[a][i] + old[b][i]) + 0.125 * (old[o[0]][i] + old[o[1]][i]) for i in range(3)])
                else:
                    cache[key] = m.add(*[(old[a][i] + old[b][i]) / 2 for i in range(3)])
            return cache[key]
        faces = []
        for a, b, c in m.f:
            ab, bc, ca = edge(a, b), edge(b, c), edge(c, a)
            faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        m.f = faces
    return m


def smooth(m, times=1, amount=0.5):
    nb = m.neighbours()
    for _ in range(int(times)):
        for factor in (amount, -amount * 0.53):          # Taubin: smooth, then push back so it does not shrink
            new = []
            for i, p in enumerate(m.v):
                if not nb[i]:
                    new.append(p)
                    continue
                avg = [sum(m.v[j][a] for j in nb[i]) / len(nb[i]) for a in range(3)]
                new.append([p[a] + (avg[a] - p[a]) * factor for a in range(3)])
            m.v = new
    return m


def _hash3(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 362437) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 32767.5 - 1.0


def noise3(x, y, z, seed=0):
    ix, iy, iz = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)

    def lerp(a, b, t):
        return a + (b - a) * t
    c = [[[_hash3(ix + i, iy + j, iz + k, seed) for k in (0, 1)] for j in (0, 1)] for i in (0, 1)]
    return lerp(lerp(lerp(c[0][0][0], c[1][0][0], ux), lerp(c[0][1][0], c[1][1][0], ux), uy),
                lerp(lerp(c[0][0][1], c[1][0][1], ux), lerp(c[0][1][1], c[1][1][1], ux), uy), uz)


def fbm(x, y, z, seed=0, octaves=3):
    total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        total += amp * noise3(x * freq, y * freq, z * freq, seed + o * 17)
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return total / norm


def displace(m, amount=0.1, scale=1.0, seed=0, octaves=3):
    """Push points in and out along the surface with layered noise: rock, bark, dented metal, lumpy foliage."""
    normals = m.vertex_normals()
    for p, n in zip(m.v, normals):
        d = amount * fbm(p[0] * scale, p[1] * scale, p[2] * scale, int(seed), int(octaves))
        p[0] += n[0] * d; p[1] += n[1] * d; p[2] += n[2] * d
    return m


def inflate(m, amount=0.05):
    for p, n in zip(m.v, m.vertex_normals()):
        p[0] += n[0] * amount; p[1] += n[1] * amount; p[2] += n[2] * amount
    return m


def twist(m, degrees=90.0):
    lo, hi = m.bounds()
    h = (hi[1] - lo[1]) or 1.0
    for p in m.v:
        a = math.radians(degrees) * (p[1] - lo[1]) / h
        c, s = math.cos(a), math.sin(a)
        p[0], p[2] = p[0] * c - p[2] * s, p[0] * s + p[2] * c
    return m


def taper(m, top=0.5, bottom=1.0):
    lo, hi = m.bounds()
    h = (hi[1] - lo[1]) or 1.0
    for p in m.v:
        k = bottom + (top - bottom) * (p[1] - lo[1]) / h
        p[0] *= k; p[2] *= k
    return m


def bend(m, degrees=45.0):
    """Curve the shape's Y axis toward +X by this many degrees in total."""
    if abs(degrees) < 1e-6:
        return m
    lo, hi = m.bounds()
    h = (hi[1] - lo[1]) or 1.0
    theta = math.radians(degrees)
    radius = h / theta
    for p in m.v:
        a = theta * (p[1] - lo[1]) / h
        x = p[0]
        p[0] = radius - (radius - x) * math.cos(a)
        p[1] = lo[1] + (radius - x) * math.sin(a)
    return m


def bulge(m, amount=0.3, axis="z"):
    """Push the middle out along an axis, fading to nothing at the edges: sails, cushions, curved shields, bellies."""
    ai = {"x": 0, "y": 1, "z": 2}.get(axis, 2)
    lo, hi = m.bounds()
    others = [i for i in range(3) if i != ai]
    for p in m.v:
        k = 1.0
        for i in others:
            span = (hi[i] - lo[i]) or 1.0
            u = 2.0 * (p[i] - lo[i]) / span - 1.0
            k *= max(0.0, 1.0 - u * u)
        p[ai] += amount * k
    return m


def apply_mods(m, mods):
    for mod in mods or []:
        if not isinstance(mod, dict) or len(mod) != 1:
            raise ValueError("each modifier is one {name: value} pair, got %r" % (mod,))
        (name, val), = mod.items()
        kw = val if isinstance(val, dict) else None
        try:
            if name == "subdivide":
                subdivide(m, min(4, int(val)))
            elif name == "round":
                loop_subdivide(m, min(3, int(val)))
            elif name == "smooth":
                smooth(m, **kw) if kw else smooth(m, int(val))
            elif name == "noise":
                displace(m, **kw) if kw else displace(m, float(val))
            elif name == "inflate":
                inflate(m, float(val))
            elif name == "twist":
                twist(m, float(val))
            elif name == "taper":
                taper(m, **kw) if kw else taper(m, float(val))
            elif name == "bend":
                bend(m, float(val))
            elif name == "bulge":
                bulge(m, **kw) if kw else bulge(m, float(val))
            else:
                raise ValueError("unknown modifier %r (use subdivide, round, smooth, noise, inflate, twist, taper, bend, bulge)" % name)
        except TypeError as e:
            raise ValueError("modifier %s: %s" % (name, e))
        if len(m.f) > 400000:
            raise ValueError("a part grew past 400,000 triangles; lower subdivide/round")
    return m


# ------------------------------------------------------------------ colour
def paint(m, color="#A0A0A0", color2=None, axis="y", power=1.0, shade=0.35, jitter=0.0, seed=0):
    """Bake colour into the vertices: a base colour or a gradient to color2 along an axis, darker creases and
    lighter ridges (shade), and a small brightness difference per face (jitter) for a hand-made look."""
    c1 = hex_rgb(color)
    c2 = hex_rgb(color2) if color2 else None
    lo, hi = m.bounds()
    ai = {"x": 0, "y": 1, "z": 2}.get(axis, 1)
    span = (hi[ai] - lo[ai]) or 1.0
    rmax = max(math.hypot(p[0], p[2]) for p in m.v) or 1.0
    cols = []
    for p in m.v:
        if c2:
            t = math.hypot(p[0], p[2]) / rmax if axis == "radial" else (p[ai] - lo[ai]) / span
            t = max(0.0, min(1.0, t)) ** power
            cols.append(tuple(c1[i] + (c2[i] - c1[i]) * t for i in range(3)))
        else:
            cols.append(c1)
    if shade > 0 and len(m.v) > 8:
        normals, nb = m.vertex_normals(), m.neighbours()
        for i, p in enumerate(m.v):
            if not nb[i]:
                continue
            avg = [sum(m.v[j][a] for j in nb[i]) / len(nb[i]) for a in range(3)]
            edge = sum(math.sqrt(sum((m.v[j][a] - p[a]) ** 2 for a in range(3))) for j in nb[i]) / len(nb[i]) or 1.0
            cavity = _dot(_sub(avg, p), normals[i]) / edge          # > 0: neighbours stand above this point
            k = 1.0 - max(-0.35, min(1.0, cavity * 1.6)) * shade
            cols[i] = tuple(max(0.0, min(1.0, c * k)) for c in cols[i])
    m.col = cols
    if jitter > 0:
        rng = random.Random(seed)
        m.tint = [1.0 + rng.uniform(-jitter, jitter) for _ in m.f]
    return m


def ground_shade(meshes, amount=0.12):
    """Darken the lowest part of the whole model a little, as if it stands on the ground."""
    if amount <= 0 or not meshes:
        return
    lo = min(m.bounds()[0][1] for m in meshes)
    hi = max(m.bounds()[1][1] for m in meshes)
    span = (hi - lo) * 0.4 or 1.0
    for m in meshes:
        if not m.col:
            continue
        for i, p in enumerate(m.v):
            t = max(0.0, min(1.0, (p[1] - lo) / span))
            k = 1.0 - amount * (1.0 - t * t * (3 - 2 * t))
            m.col[i] = tuple(c * k for c in m.col[i])


# ------------------------------------------------------------------ stud style (models rebuilt from blocks)
def _column_index(leaves, lo, cell, n):
    out = []
    for m in leaves:
        buckets = {}
        for fi, (a, b, c) in enumerate(m.f):
            xs = (m.v[a][0], m.v[b][0], m.v[c][0])
            zs = (m.v[a][2], m.v[b][2], m.v[c][2])
            for ix in range(max(0, int((min(xs) - lo[0]) / cell)), min(n[0] - 1, int((max(xs) - lo[0]) / cell)) + 1):
                for iz in range(max(0, int((min(zs) - lo[2]) / cell)), min(n[2] - 1, int((max(zs) - lo[2]) / cell)) + 1):
                    buckets.setdefault((ix, iz), []).append(fi)
        out.append(buckets)
    return out


def _ray_down(leaves, index, key, px, pz):
    """Every crossing of a vertical line with the model: [(y, normal_y, colour, leaf index)], lowest first."""
    hits = []
    for li, m in enumerate(leaves):
        faces = index[li].get(key)
        if not faces:
            continue
        cols = m.col or [(0.63, 0.63, 0.63)] * len(m.v)
        for fi in faces:
            a, b, c = m.f[fi]
            A, B, C = m.v[a], m.v[b], m.v[c]
            den = (B[2] - C[2]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[2] - C[2])
            if abs(den) < 1e-12:
                continue
            w0 = ((B[2] - C[2]) * (px - C[0]) + (C[0] - B[0]) * (pz - C[2])) / den
            w1 = ((C[2] - A[2]) * (px - C[0]) + (A[0] - C[0]) * (pz - C[2])) / den
            w2 = 1.0 - w0 - w1
            if w0 < 0 or w1 < 0 or w2 < 0:
                continue
            nrm = _norm(_cross(_sub(B, A), _sub(C, A)))
            t = m.tint[fi] if m.tint else 1.0
            col = m.fcol[fi] if m.fcol else tuple(min(1.0, (w0 * cols[a][k] + w1 * cols[b][k] + w2 * cols[c][k]) * t) for k in range(3))
            hits.append((w0 * A[1] + w1 * B[1] + w2 * C[1], nrm[1], col, li))
    hits.sort(key=lambda h: h[0])
    return hits


def add_studs(leaves, pitch=1.0, max_studs=6000):
    """Put chunky round studs on every flat upward surface of a model, on a grid: the look of brick-built
    town and simulator packs, where the shapes stay clean and the studs say 'made of bricks'.
    Returns extra leaves (one stud mesh per material) to add to the model."""
    pitch = float(pitch)
    if pitch <= 0:
        raise ValueError("the stud size must be above 0")
    lo = [min(m.bounds()[0][i] for m in leaves) for i in range(3)]
    hi = [max(m.bounds()[1][i] for m in leaves) for i in range(3)]
    n = [max(1, int(math.ceil((hi[i] - lo[i]) / pitch - 1e-6))) for i in range(3)]
    lo[0] -= (n[0] * pitch - (hi[0] - lo[0])) / 2.0
    lo[2] -= (n[2] * pitch - (hi[2] - lo[2])) / 2.0
    if n[0] * n[2] > 40000:
        raise ValueError("the model is %d x %d studs at this stud size; use a bigger stud size" % (n[0], n[2]))
    index = _column_index(leaves, lo, pitch, n)
    eps = pitch * 0.02

    def tops(hits):
        """Upward faces that are really on the outside and have room for a stud."""
        out = []
        for i, (y, ny, col, li) in enumerate(hits):
            if ny < 0.97:
                continue
            above = hits[i + 1:]
            if any(h[0] - y < pitch * 0.3 for h in above if h[0] - y > eps):
                continue                                      # something sits right on top of it
            inside = False
            counts = {}
            for h in above:
                if h[0] - y > eps:
                    counts[h[3]] = counts.get(h[3], 0) + 1
            if any(c % 2 == 1 for c in counts.values()):
                inside = True                                 # this face is buried in another part
            if not inside:
                out.append((y, col, leaves[li].material))
        return out
    by_mat, count = {}, 0
    off = 0.3
    for ix in range(n[0]):
        for iz in range(n[2]):
            cx, cz = lo[0] + (ix + 0.5) * pitch, lo[2] + (iz + 0.5) * pitch
            centre = tops(_ray_down(leaves, index, (ix, iz), cx + 1e-4, cz + 1.3e-4))
            if not centre:
                continue
            corners_ok = []
            for dx, dz in ((-off, -off), (off, -off), (-off, off), (off, off)):
                corners_ok.append([t[0] for t in tops(_ray_down(leaves, index, (ix, iz), cx + dx * pitch, cz + dz * pitch))])
            for y, col, mat in centre:
                if not all(any(abs(y - yy) < eps for yy in ys) for ys in corners_ok):
                    continue                                  # the flat area does not cover the whole cell
                st = lathe([(0.31 * pitch, 0.0), (0.31 * pitch, 0.17 * pitch), (0.27 * pitch, 0.2 * pitch)], 10)
                st.transform(at=(cx, y, cz))
                mesh = by_mat.setdefault(mat, Mesh())
                if mesh.col is None:
                    mesh.col = []
                o = len(mesh.v)
                mesh.v += st.v
                mesh.f += [(a + o, b + o, c + o) for a, b, c in st.f]
                mesh.col += [tuple(min(1.0, c * 1.07 + 0.02) for c in col)] * len(st.v)
                count += 1
                if count > max_studs:
                    raise ValueError("more than %d studs; use a bigger stud size" % max_studs)
    out = []
    for mat, mesh in by_mat.items():
        mesh.crease, mesh.material, mesh.top, mesh.name = 40.0, mat, "studs", "studs"
        out.append(mesh)
    return out, count


def voxels(leaves, blocks=10, jitter=0.0, seed=0, cell=None):
    """Fill a grid of cubes from a model. Returns ({(ix, iy, iz): (colour, material)}, origin, cell size).
    Give cell (in studs) to use an exact block size instead of a number of blocks."""
    blocks = max(4, min(48, int(blocks)))
    lo = [min(m.bounds()[0][i] for m in leaves) for i in range(3)]
    hi = [max(m.bounds()[1][i] for m in leaves) for i in range(3)]
    if cell is None:
        cell = max(hi[i] - lo[i] for i in range(3)) / float(blocks)
    cell = float(cell)
    if max(hi[i] - lo[i] for i in range(3)) / cell > 96:
        raise ValueError("the model would be more than 96 blocks long; use bigger blocks")
    n = [max(1, int(math.ceil((hi[i] - lo[i]) / cell - 1e-6))) for i in range(3)]
    lo[0] -= (n[0] * cell - (hi[0] - lo[0])) / 2.0          # centre the grid sideways, keep the ground where it is
    lo[2] -= (n[2] * cell - (hi[2] - lo[2])) / 2.0
    grid = {}
    sub = ((0.27, 0.23), (0.77, 0.29), (0.31, 0.73), (0.71, 0.79))      # four rays per column, off the lattice
    for m in leaves:
        cols = m.col or [(0.63, 0.63, 0.63)] * len(m.v)
        buckets = {}
        for fi, (a, b, c) in enumerate(m.f):
            xs = (m.v[a][0], m.v[b][0], m.v[c][0])
            zs = (m.v[a][2], m.v[b][2], m.v[c][2])
            for ix in range(max(0, int((min(xs) - lo[0]) / cell)), min(n[0] - 1, int((max(xs) - lo[0]) / cell)) + 1):
                for iz in range(max(0, int((min(zs) - lo[2]) / cell)), min(n[2] - 1, int((max(zs) - lo[2]) / cell)) + 1):
                    buckets.setdefault((ix, iz), []).append(fi)
        for (ix, iz), faces in buckets.items():
            for sx, sz in sub:
                px, pz = lo[0] + (ix + sx) * cell, lo[2] + (iz + sz) * cell
                hits = []
                for fi in faces:
                    a, b, c = m.f[fi]
                    A, B, C = m.v[a], m.v[b], m.v[c]
                    den = (B[2] - C[2]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[2] - C[2])
                    if abs(den) < 1e-12:
                        continue
                    w0 = ((B[2] - C[2]) * (px - C[0]) + (C[0] - B[0]) * (pz - C[2])) / den
                    w1 = ((C[2] - A[2]) * (px - C[0]) + (A[0] - C[0]) * (pz - C[2])) / den
                    w2 = 1.0 - w0 - w1
                    if w0 < 0 or w1 < 0 or w2 < 0:
                        continue
                    t = m.tint[fi] if m.tint else 1.0
                    hits.append((w0 * A[1] + w1 * B[1] + w2 * C[1],
                                 tuple(min(1.0, (w0 * cols[a][k] + w1 * cols[b][k] + w2 * cols[c][k]) * t) for k in range(3))))
                hits.sort(key=lambda h: h[0])
                for k in range(0, len(hits) - 1, 2):
                    (y0, c0), (y1, c1) = hits[k], hits[k + 1]
                    j0 = int(math.floor((y0 - lo[1]) / cell + 0.5))
                    j1 = int(math.floor((y1 - lo[1]) / cell - 0.5))
                    if j1 < j0:                                   # thinner than a block: keep one block so it survives
                        j0 = j1 = int(math.floor(((y0 + y1) / 2.0 - lo[1]) / cell))
                    for iy in range(max(0, j0), min(n[1] - 1, j1) + 1):
                        yc = lo[1] + (iy + 0.5) * cell
                        grid.setdefault((ix, iy, iz), []).append((c0 if abs(yc - y0) < abs(yc - y1) else c1, m.material))
    if not grid:
        raise ValueError("nothing left after turning the model into blocks; use more blocks")
    rng = random.Random(seed)
    filled = {}
    for key, votes in grid.items():
        if len(votes) < 2 and len(grid) > 40 and (key[0], key[1] + 1, key[2]) not in grid and (key[0], key[1] - 1, key[2]) not in grid:
            continue                                               # one stray ray with nothing above or below: not really inside
        col = [sum(v[0][k] for v in votes) / len(votes) for k in range(3)]
        j = 1.0 + rng.uniform(-jitter, jitter)
        filled[key] = (tuple(min(1.0, c * j) for c in col), votes[-1][1])
    if not filled:
        filled = {k: (tuple(v[0][0]), v[0][1]) for k, v in grid.items()}
    return filled, lo, cell


def studify(leaves, blocks=10, studs="round", jitter=0.02, seed=0, cell=None, grid=None):
    """Rebuild a model from cubes on a grid, with round studs on the faces: the classic brick look.
    blocks = number of cubes along the model's longest side. studs: "top", "all" or "none".
    Returns new leaves (one block mesh and one stud mesh per material)."""
    if studs == "top":
        studs = "round"
    if studs not in ("round", "all", "mark", "none"):
        raise ValueError("studs must be \"round\" (on top), \"all\" (round, every side), \"mark\" (square stud marks on every side) or \"none\"")
    filled, lo, cell = grid if grid else voxels(leaves, blocks, jitter, seed, cell)
    dirs = (((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
            ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))), ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
            ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))), ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))))
    shade = {(0, 1, 0): 1.0, (0, -1, 0): 0.85, (1, 0, 0): 0.96, (-1, 0, 0): 0.93, (0, 0, 1): 0.98, (0, 0, -1): 0.9}
    by_mat, by_mat_marks = {}, {}
    for (ix, iy, iz), (col, mat) in filled.items():
        blocksm, studsm, ids = by_mat.setdefault(mat, (Mesh(), Mesh(), {}))
        if blocksm.fcol is None:
            blocksm.fcol, studsm.col = [], []
        for d, quad in dirs:
            if (ix + d[0], iy + d[1], iz + d[2]) in filled:
                continue
            q = []
            for cx, cy, cz in quad:
                key = (ix + cx, iy + cy, iz + cz)
                if key not in ids:
                    ids[key] = blocksm.add(lo[0] + key[0] * cell, lo[1] + key[1] * cell, lo[2] + key[2] * cell)
                q.append(ids[key])
            blocksm.quad(*q)
            fc = tuple(c * (shade[d] if mat is None else 1.0) for c in col)
            blocksm.fcol += [fc, fc]
            if studs == "mark":
                # the square stud mark of the classic stud texture, drawn as a thin ring just above the face
                axis = [abs(c) for c in d].index(1)
                a1, a2 = (axis + 1) % 3, (axis + 2) % 3
                base = [ix + 0.5, iy + 0.5, iz + 0.5]
                base[axis] += d[axis] * 0.512
                marks = by_mat_marks.setdefault(mat, Mesh())
                if marks.fcol is None:
                    marks.fcol = []
                ring = []
                for half in (0.31, 0.2):
                    for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = list(base)
                        p[a1] += s1 * half
                        p[a2] += s2 * half
                        ring.append(marks.add(lo[0] + p[0] * cell, lo[1] + p[1] * cell, lo[2] + p[2] * cell))
                for k in range(4):
                    q = (ring[k], ring[(k + 1) % 4], ring[4 + (k + 1) % 4], ring[4 + k])
                    pa, pb, pc = marks.v[q[0]], marks.v[q[1]], marks.v[q[2]]
                    if _dot(_cross(_sub(pb, pa), _sub(pc, pa)), d) < 0:
                        q = q[::-1]
                    marks.quad(*q)
                    mc = tuple(c * 0.8 for c in fc)
                    marks.fcol += [mc, mc]
            if studs == "all" or (studs == "round" and d == (0, 1, 0)):
                st = lathe([(0.31 * cell, 0.0), (0.31 * cell, 0.17 * cell), (0.27 * cell, 0.2 * cell)], 8)
                rot = {(0, 1, 0): (0, 0, 0), (0, -1, 0): (180, 0, 0), (1, 0, 0): (0, 0, -90), (-1, 0, 0): (0, 0, 90),
                       (0, 0, 1): (90, 0, 0), (0, 0, -1): (-90, 0, 0)}[d]
                centre = (lo[0] + (ix + 0.5 + d[0] * 0.5) * cell, lo[1] + (iy + 0.5 + d[1] * 0.5) * cell, lo[2] + (iz + 0.5 + d[2] * 0.5) * cell)
                st.transform(rotate=rot).transform(at=centre)
                off = len(studsm.v)
                studsm.v += st.v
                studsm.f += [(a + off, b + off, c + off) for a, b, c in st.f]
                sc = tuple(min(1.0, c * 1.1 + 0.03) for c in col)
                studsm.col += [sc] * len(st.v)
    out = []
    for mat, (blocksm, studsm, _) in by_mat.items():
        for mesh, name, crease in ((blocksm, "blocks", 0.0), (studsm, "studs", 40.0), (by_mat_marks.get(mat) or Mesh(), "marks", 0.0)):
            if mesh.f:
                mesh.crease, mesh.material, mesh.top, mesh.name = crease, mat, name, name
                mesh.voxel = name != "studs"
                out.append(mesh)
    return out, cell


def greedy_boxes(filled, levels=24):
    """Merge neighbouring cubes of the same colour into the fewest boxes: [(x, y, z, sx, sy, sz, colour, material)]
    in grid units. Colours are rounded to a small palette first so that areas of one colour really merge."""
    def snap(c):
        return tuple(round(ch * levels) / float(levels) for ch in c)
    cells = {k: (snap(c), mat) for k, (c, mat) in filled.items()}
    done, out = set(), []
    for key in sorted(cells, key=lambda k: (k[1], k[2], k[0])):
        if key in done:
            continue
        val = cells[key]
        x, y, z = key
        sx = 1
        while (x + sx, y, z) not in done and cells.get((x + sx, y, z)) == val:
            sx += 1
        sz = 1
        while all((x + i, y, z + sz) not in done and cells.get((x + i, y, z + sz)) == val for i in range(sx)):
            sz += 1
        sy = 1
        while all((x + i, y + sy, z + k) not in done and cells.get((x + i, y + sy, z + k)) == val for i in range(sx) for k in range(sz)):
            sy += 1
        for i in range(sx):
            for j in range(sy):
                for k in range(sz):
                    done.add((x + i, y + j, z + k))
        out.append((x, y, z, sx, sy, sz, val[0], val[1]))
    return out


MATERIAL_TOKENS = {None: 256, "Plastic": 256, "SmoothPlastic": 272, "Neon": 288, "Wood": 512, "Metal": 1088, "Glass": 1568}


def parts_from_boxes(boxes, lo, cell):
    """Boxes in grid units -> part records in studs: {name, size, position, color (0-255), material}."""
    parts = []
    for x, y, z, sx, sy, sz, col, mat in boxes:
        parts.append({"size": (round(sx * cell, 4), round(sy * cell, 4), round(sz * cell, 4)),
                      "position": (round(lo[0] + (x + sx / 2.0) * cell, 4), round(lo[1] + (y + sy / 2.0) * cell, 4),
                                   round(lo[2] + (z + sz / 2.0) * cell, 4)),
                      "color": tuple(max(0, min(255, int(round(c * 255)))) for c in col), "material": mat if mat in MATERIAL_TOKENS else "Plastic"})
    return parts


def write_rbxmx(path, name, parts, studs=True, outline=False, attributes=None):
    """A Roblox model file made of ordinary Parts (drag it into Studio). With studs=True every face gets the
    stud surface, which shows on Plastic parts. outline adds a black Highlight around the model."""
    def esc(t):
        return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    surf = 3 if studs else 0
    out = ['<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">',
           '\t<Item class="Model" referent="RBX0">', '\t\t<Properties>', '\t\t\t<string name="Name">%s</string>' % esc(name), '\t\t</Properties>']
    for i, p in enumerate(parts):
        r, g, b = p["color"]
        neon = p["material"] == "Neon"
        out += ['\t\t<Item class="Part" referent="RBX%d">' % (i + 1), '\t\t\t<Properties>',
                '\t\t\t\t<bool name="Anchored">true</bool>',
                '\t\t\t\t<CoordinateFrame name="CFrame"><X>%s</X><Y>%s</Y><Z>%s</Z><R00>1</R00><R01>0</R01><R02>0</R02><R10>0</R10>'
                '<R11>1</R11><R12>0</R12><R20>0</R20><R21>0</R21><R22>1</R22></CoordinateFrame>' % p["position"],
                '\t\t\t\t<Color3uint8 name="Color3uint8">%d</Color3uint8>' % (0xFF000000 | (r << 16) | (g << 8) | b),
                '\t\t\t\t<token name="Material">%d</token>' % MATERIAL_TOKENS.get(p["material"], 256),
                '\t\t\t\t<string name="Name">%s</string>' % ("Glow" if neon else "Block"),
                '\t\t\t\t<Vector3 name="size"><X>%s</X><Y>%s</Y><Z>%s</Z></Vector3>' % p["size"]]
        for face in ("Top", "Bottom", "Left", "Right", "Front", "Back"):
            out.append('\t\t\t\t<token name="%sSurface">%d</token>' % (face, 0 if neon else surf))
        out += ['\t\t\t</Properties>', '\t\t</Item>']
    if outline:
        out += ['\t\t<Item class="Highlight" referent="RBXH">', '\t\t\t<Properties>', '\t\t\t\t<string name="Name">Outline</string>',
                '\t\t\t\t<float name="FillTransparency">1</float>', '\t\t\t\t<float name="OutlineTransparency">0</float>',
                '\t\t\t\t<Color3 name="OutlineColor"><R>0</R><G>0</G><B>0</B></Color3>', '\t\t\t\t<token name="DepthMode">1</token>',
                '\t\t\t</Properties>', '\t\t</Item>']
    out += ['\t</Item>', '</roblox>']
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def write_parts_luau(path, name, parts, studs=True, outline=False, attributes=None):
    """A Luau script that builds the same model from Parts. Run it once in Studio's command bar (or through the
    Studio MCP): it puts the model in Workspace. Every API it uses is checked against the Roblox API dump."""
    lines = ["-- Generated by rbx_mesh.py (roblox-devkit): builds the model \"%s\" from %d parts." % (name, len(parts)),
             "-- Run once in Studio (command bar or Studio MCP). It is not a game script.",
             "local model = Instance.new(\"Model\")", "model.Name = \"%s\"" % name, "",
             "local STUDS = %s" % ("true" if studs else "false"),
             "local FACES = { \"TopSurface\", \"BottomSurface\", \"LeftSurface\", \"RightSurface\", \"FrontSurface\", \"BackSurface\" }", "",
             "-- size x, y, z, position x, y, z, colour r, g, b, glow", "local BLOCKS = {"]
    for p in parts:
        lines.append("\t{ %s, %s, %s, %s, %s, %s, %d, %d, %d, %s }," % (p["size"] + p["position"] + p["color"] + ("true" if p["material"] == "Neon" else "false",)))
    lines += ["}", "", "for _, b in BLOCKS do", "\tlocal part = Instance.new(\"Part\")", "\tpart.Anchored = true",
              "\tpart.Size = Vector3.new(b[1], b[2], b[3])", "\tpart.CFrame = CFrame.new(b[4], b[5], b[6])",
              "\tpart.Color = Color3.fromRGB(b[7], b[8], b[9])", "\tif b[10] then", "\t\tpart.Material = Enum.Material.Neon",
              "\t\tpart.Name = \"Glow\"", "\telse", "\t\tpart.Material = Enum.Material.Plastic -- the stud surface only shows on Plastic",
              "\t\tpart.Name = \"Block\"", "\t\tif STUDS then", "\t\t\tfor _, face in FACES do",
              "\t\t\t\t(part :: any)[face] = Enum.SurfaceType.Studs", "\t\t\tend", "\t\tend", "\tend", "\tpart.Parent = model", "end", ""]
    if outline:
        lines += ["local outline = Instance.new(\"Highlight\")", "outline.Name = \"Outline\"", "outline.FillTransparency = 1",
                  "outline.OutlineTransparency = 0", "outline.OutlineColor = Color3.new(0, 0, 0)",
                  "outline.DepthMode = Enum.HighlightDepthMode.Occluded", "outline.Parent = model", ""]
    for k, v in (attributes or {}).items():
        lines.append("model:SetAttribute(\"%s\", %s)" % (k, ("\"%s\"" % v) if isinstance(v, str) else v))
    lines += ["model.Parent = workspace", "print(\"Built %s: %d parts\")" % (name, len(parts)), ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ------------------------------------------------------------------ export
def corners(m):
    """Split vertices where an edge is sharper than the crease angle or the colour differs. Returns
    (positions, normals, colours, triangles)."""
    if isinstance(m, (list, tuple)):
        pos, nor, col, tri = [], [], [], []
        for leaf in m:
            p2, n2, c2, t2 = corners(leaf)
            off = len(pos)
            pos += p2; nor += n2; col += c2
            tri += [(x + off, y + off, z + off) for x, y, z in t2]
        return pos, nor, col, tri
    fn = m.face_normals()
    unit = [_norm(n) for n in fn]
    by_vert = [[] for _ in m.v]
    for fi, (a, b, c) in enumerate(m.f):
        by_vert[a].append(fi); by_vert[b].append(fi); by_vert[c].append(fi)
    cos_crease = math.cos(math.radians(m.crease))
    pos, nor, col, tri, seen = [], [], [], [], {}
    for fi, face in enumerate(m.f):
        out = []
        tint = m.tint[fi] if m.tint else 1.0
        for vi in face:
            if m.crease <= 0:
                n = unit[fi]
            else:
                acc = [0.0, 0.0, 0.0]
                for fj in by_vert[vi]:
                    if _dot(unit[fi], unit[fj]) >= cos_crease:
                        acc[0] += fn[fj][0]; acc[1] += fn[fj][1]; acc[2] += fn[fj][2]
                n = _norm(acc)
            base = m.fcol[fi] if m.fcol else m.col[vi] if m.col else (0.63, 0.63, 0.63)
            c = tuple(max(0, min(255, int(round(ch * tint * 255)))) for ch in base)
            key = (vi, int(round(n[0] * 127)), int(round(n[1] * 127)), int(round(n[2] * 127)), c)
            if key not in seen:
                seen[key] = len(pos)
                pos.append(m.v[vi]); nor.append(n); col.append(c)
            out.append(seen[key])
        tri.append(tuple(out))
    return pos, nor, col, tri


def split_for_limits(m):
    """Cut a mesh into pieces that each stay within the triangle and vertex limits."""
    if len(m.f) <= TRIANGLE_LIMIT:
        return [m]
    out = []
    for start in range(0, len(m.f), TRIANGLE_LIMIT):
        faces = m.f[start:start + TRIANGLE_LIMIT]
        used = sorted({i for f in faces for i in f})
        remap = {old: new for new, old in enumerate(used)}
        piece = Mesh([list(m.v[i]) for i in used], [tuple(remap[i] for i in f) for f in faces])
        piece.col = [m.col[i] for i in used] if m.col else None
        piece.tint = m.tint[start:start + TRIANGLE_LIMIT] if m.tint else None
        piece.fcol = m.fcol[start:start + TRIANGLE_LIMIT] if m.fcol else None
        piece.voxel = m.voxel
        piece.crease, piece.top, piece.material = m.crease, m.top, m.material
        out.append(piece)
    return out


def write_glb(path, named, vertex_colors=True, linear=False):
    """named = [(name, Mesh)]. One node and mesh per entry, vertex colours as COLOR_0."""
    def to_linear(c):
        c = c / 255.0
        return int(round((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) * 255))
    blob_parts, views, accessors, meshes, nodes, materials = [], [], [], [], [], []
    offset = 0

    def push(data, target=None):
        nonlocal offset
        pad = (-len(data)) % 4
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target:
            view["target"] = target
        views.append(view)
        blob_parts.append(data + b"\x00" * pad)
        offset += len(data) + pad
        return len(views) - 1
    materials.append({"name": "vertex_colour", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0.0,
                                                                         "roughnessFactor": 0.8}})
    for name, m in named:
        pos, nor, col, tri = corners(m)
        if len(pos) > VERTEX_LIMIT:
            raise ValueError("%s has %d vertices after splitting hard edges (limit %d): lower the detail or split the model"
                             % (name, len(pos), VERTEX_LIMIT))
        lo = [min(p[i] for p in pos) for i in range(3)]
        hi = [max(p[i] for p in pos) for i in range(3)]
        attrs = {}
        v = push(b"".join(struct.pack("<3f", *p) for p in pos), 34962)
        accessors.append({"bufferView": v, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": lo, "max": hi})
        attrs["POSITION"] = len(accessors) - 1
        v = push(b"".join(struct.pack("<3f", *n) for n in nor), 34962)
        accessors.append({"bufferView": v, "componentType": 5126, "count": len(nor), "type": "VEC3"})
        attrs["NORMAL"] = len(accessors) - 1
        mat = 0
        if vertex_colors:
            data = b"".join(struct.pack("<4B", *((tuple(to_linear(x) for x in c) if linear else c) + (255,))) for c in col)
            v = push(data, 34962)
            accessors.append({"bufferView": v, "componentType": 5121, "normalized": True, "count": len(col), "type": "VEC4"})
            attrs["COLOR_0"] = len(accessors) - 1
        else:
            avg = [sum(c[i] for c in col) / (255.0 * len(col)) for i in range(3)]
            materials.append({"name": name, "pbrMetallicRoughness": {"baseColorFactor": avg + [1.0], "metallicFactor": 0.0,
                                                                     "roughnessFactor": 0.8}})
            mat = len(materials) - 1
        flat = [i for t in tri for i in t]
        v = push(struct.pack("<%dH" % len(flat), *flat), 34963)
        accessors.append({"bufferView": v, "componentType": 5123, "count": len(flat), "type": "SCALAR"})
        meshes.append({"name": name, "primitives": [{"attributes": attrs, "indices": len(accessors) - 1, "material": mat}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1})
    doc = {"asset": {"version": "2.0", "generator": "rbx_mesh.py (roblox-devkit)"}, "scene": 0,
           "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": materials,
           "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": offset}]}
    js = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    js += b" " * ((-len(js)) % 4)
    binary = b"".join(blob_parts)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(binary)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\x00") + binary)


def read_glb(path):
    """Read back what write_glb wrote (and other simple GLB files): [(name, Mesh)]."""
    with open(path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2:
        raise ValueError("%s is not a GLB 2.0 file" % path)
    jl = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + jl].decode("utf-8"))
    binary = data[20 + jl + 8:]

    def acc(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        fmt = {5126: "f", 5123: "H", 5125: "I", 5121: "B"}[a["componentType"]]
        vals = struct.unpack_from("<%d%s" % (a["count"] * n, fmt), binary, start)
        return [vals[k:k + n] for k in range(0, len(vals), n)] if n > 1 else list(vals)
    out = []
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            pos = acc(prim["attributes"]["POSITION"])
            idx = acc(prim["indices"])
            # weld identical positions again so the closed-surface check works on split vertices
            ids, verts, remap = {}, [], []
            for p in pos:
                key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
                if key not in ids:
                    ids[key] = len(verts)
                    verts.append(list(p))
                remap.append(ids[key])
            m = Mesh(verts, [(remap[idx[k]], remap[idx[k + 1]], remap[idx[k + 2]]) for k in range(0, len(idx), 3)])
            m.f = [f for f in m.f if len(set(f)) == 3]
            out.append((mesh.get("name", "mesh"), m))
    return out


def write_obj(path, named):
    lines = ["# generated by rbx_mesh.py (roblox-devkit). Units: studs, Y up. No colours: prefer the .glb."]
    off = 0
    for name, m in named:
        pos, nor, _, tri = corners(m)
        lines.append("o %s" % name)
        lines += ["v %.5f %.5f %.5f" % tuple(p) for p in pos]
        lines += ["vn %.4f %.4f %.4f" % tuple(n) for n in nor]
        lines += ["f %d//%d %d//%d %d//%d" % (a + 1 + off, a + 1 + off, b + 1 + off, b + 1 + off, c + 1 + off, c + 1 + off)
                  for a, b, c in tri]
        off += len(pos)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ------------------------------------------------------------------ preview renderer
def render(meshes, size=360, yaw=35.0, pitch=18.0, ss=2, bg=(0.93, 0.94, 0.96), outline=0, flat=False):
    """Z-buffer render with smooth shading and vertex colours. Returns (width, height, rows of RGB floats)."""
    W = H = size * ss
    zbuf = [-1e18] * (W * H)
    img = [bg] * (W * H)
    r = rot_matrix((0, yaw, 0))
    r2 = rot_matrix((pitch, 0, 0))

    def xf(p):
        x = r[0][0] * p[0] + r[0][1] * p[1] + r[0][2] * p[2]
        y = r[1][0] * p[0] + r[1][1] * p[1] + r[1][2] * p[2]
        z = r[2][0] * p[0] + r[2][1] * p[1] + r[2][2] * p[2]
        return (r2[0][0] * x + r2[0][1] * y + r2[0][2] * z, r2[1][0] * x + r2[1][1] * y + r2[1][2] * z,
                r2[2][0] * x + r2[2][1] * y + r2[2][2] * z)
    prepared = []
    lo, hi = [1e18] * 3, [-1e18] * 3
    for m in meshes:
        pos, nor, col, tri = corners(m)
        tp = [xf(p) for p in pos]
        tn = [xf(n) for n in nor]
        for p in tp:
            for i in range(3):
                lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
        prepared.append((tp, tn, col, tri))
    span = max(hi[0] - lo[0], hi[1] - lo[1], 1e-6)
    sc = W * 0.82 / span
    ox = W / 2.0 - (lo[0] + hi[0]) / 2 * sc
    oy = H / 2.0 + (lo[1] + hi[1]) / 2 * sc
    key = _norm((0.45, 0.75, 0.55))
    fill = _norm((-0.6, 0.2, 0.5))
    for tp, tn, col, tri in prepared:
        for a, b, c in tri:
            p0, p1, p2 = tp[a], tp[b], tp[c]
            x0, y0 = ox + p0[0] * sc, oy - p0[1] * sc
            x1, y1 = ox + p1[0] * sc, oy - p1[1] * sc
            x2, y2 = ox + p2[0] * sc, oy - p2[1] * sc
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if area >= -1e-9:                       # back-facing (screen y points down, so front faces are negative)
                continue
            minx, maxx = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1)
            miny, maxy = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
            inv = 1.0 / area
            n0, n1, n2 = tn[a], tn[b], tn[c]
            c0, c1, c2 = col[a], col[b], col[c]
            for py in range(miny, maxy + 1):
                fy = py + 0.5
                row = py * W
                for px in range(minx, maxx + 1):
                    fx = px + 0.5
                    w0 = ((x1 - fx) * (y2 - fy) - (x2 - fx) * (y1 - fy)) * inv
                    w1 = ((x2 - fx) * (y0 - fy) - (x0 - fx) * (y2 - fy)) * inv
                    w2 = 1.0 - w0 - w1
                    if w0 < -1e-4 or w1 < -1e-4 or w2 < -1e-4:
                        continue
                    z = w0 * p0[2] + w1 * p1[2] + w2 * p2[2]
                    if z <= zbuf[row + px]:
                        continue
                    zbuf[row + px] = z
                    nx = w0 * n0[0] + w1 * n1[0] + w2 * n2[0]
                    ny = w0 * n0[1] + w1 * n1[1] + w2 * n2[1]
                    nz = w0 * n0[2] + w1 * n1[2] + w2 * n2[2]
                    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                    nx, ny, nz = nx / ln, ny / ln, nz / ln
                    if flat:      # plastic parts under even daylight: strong colour, soft shading
                        light = 0.62 + 0.14 * (ny * 0.5 + 0.5) + 0.3 * max(0.0, nx * key[0] + ny * key[1] + nz * key[2])
                        rim = 0.0
                    else:
                        light = 0.34 + 0.2 * (ny * 0.5 + 0.5) + 0.62 * max(0.0, nx * key[0] + ny * key[1] + nz * key[2]) \
                            + 0.16 * max(0.0, nx * fill[0] + ny * fill[1] + nz * fill[2])
                        rim = (1.0 - max(0.0, nz)) ** 3 * 0.12
                    img[row + px] = (min(1.0, (w0 * c0[0] + w1 * c1[0] + w2 * c2[0]) / 255.0 * light + rim),
                                     min(1.0, (w0 * c0[1] + w1 * c1[1] + w2 * c2[1]) / 255.0 * light + rim),
                                     min(1.0, (w0 * c0[2] + w1 * c1[2] + w2 * c2[2]) / 255.0 * light + rim))
    if outline > 0:
        # a dark line around the silhouette, like a Highlight outline: grow the covered area and paint the ring
        r = int(outline * ss)
        cov = [z > -1e17 for z in zbuf]
        grown = list(cov)
        for y in range(H):
            row = y * W
            run = 0
            for x in range(W):
                run = r if cov[row + x] else run - 1
                if run > 0:
                    grown[row + x] = True
            run = 0
            for x in range(W - 1, -1, -1):
                run = r if cov[row + x] else run - 1
                if run > 0:
                    grown[row + x] = True
        wide = list(grown)
        for x in range(W):
            run = 0
            for y in range(H):
                run = r if grown[y * W + x] else run - 1
                if run > 0:
                    wide[y * W + x] = True
            run = 0
            for y in range(H - 1, -1, -1):
                run = r if grown[y * W + x] else run - 1
                if run > 0:
                    wide[y * W + x] = True
        for i in range(W * H):
            if wide[i] and not cov[i]:
                img[i] = (0.05, 0.05, 0.07)
    out = []
    for y in range(size):
        row = []
        for x in range(size):
            acc = [0.0, 0.0, 0.0]
            for dy in range(ss):
                for dx in range(ss):
                    p = img[(y * ss + dy) * W + x * ss + dx]
                    acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]
            k = 1.0 / (ss * ss)
            row.append((acc[0] * k, acc[1] * k, acc[2] * k))
        out.append(row)
    return out
