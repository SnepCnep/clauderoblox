#!/usr/bin/env python3
"""Make detailed 3D models from a description: GLB files with baked colours for Studio's 3D Importer.
Standard library only.

    rbx_mesh.py list                                  # the model library
    rbx_mesh.py shapes                                # every shape, modifier and field you can use in a spec
    rbx_mesh.py make oak_tree chest --out assets/models
    rbx_mesh.py make rock --variations 3 --detail high --out assets/models
    rbx_mesh.py spec chest > chest.json               # a library model as a spec: edit it, or learn from it
    rbx_mesh.py make --spec my_model.json --out assets/models
    rbx_mesh.py example-scene > camp.json             # a whole scene that places library models: {"use": "lib:oak_tree"}
    rbx_mesh.py make house shop_stand --style stud --out assets/models        # same shapes, chunky studs on every flat top
    rbx_mesh.py make egg ore apple --style blocks --blocks 9 --studs mark --out assets/models   # rebuilt from big cubes
    rbx_mesh.py preview --spec my_model.json --out preview.png     # look before importing
    rbx_mesh.py check assets/models/chest.glb         # triangles, size, closed-surface check (GLB or OBJ)

A model is a tree of parts. A part is a shape plus modifiers, colour, placement and copies:
  shapes     box, rounded_box, cylinder, cone, capsule, sphere, torus, prism, wedge, arch, star, heart,
             lathe (spin an outline), extrude (thicken an outline, with bevel), tube (sweep along a path),
             blob (melt spheres, capsules, ellipsoids and boxes into one organic surface)
  modifiers  subdivide, round (smooth subdivision), smooth, noise, inflate, twist, taper, bend, bulge
  colour     color, color2 (gradient), shade (darker creases), jitter (per-face variation), flat / crease
  copies     mirror, repeat, radial (with random variation), groups, reusable components

Colours are baked into the vertices, so a whole model imports as one MeshPart in full colour. Parts with a
"material" (Neon, Glass...) become their own MeshPart. Units are studs, Y is up, the ground is y = 0.
"""
import argparse
import copy
import inspect
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _geom as G
import _models

PART_KEYS = {"name", "shape", "args", "color", "color2", "axis", "power", "shade", "jitter", "flat", "crease", "mods",
             "at", "rotate", "scale", "mirror", "repeat", "radial", "material"}
GROUP_KEYS = {"group", "parts", "at", "rotate", "scale", "mirror", "repeat", "radial", "material"}
USE_KEYS = {"use", "name", "at", "rotate", "scale", "mirror", "repeat", "radial", "material", "seed", "detail"}
MAX_TRIANGLES = 600000


def _vec(v, n=3, what="value"):
    if isinstance(v, (int, float)) and what == "scale":
        return (float(v),) * 3
    if not isinstance(v, (list, tuple)) or len(v) != n or not all(isinstance(x, (int, float)) for x in v):
        raise ValueError("%s must be a list of %d numbers, got %r" % (what, n, v))
    return tuple(float(x) for x in v)


def instances(meshes, node, label):
    """Apply a node's own placement, then mirror, repeat and radial copies. Returns a flat list of meshes."""
    at = _vec(node.get("at", (0, 0, 0)), 3, "at")
    rot = _vec(node.get("rotate", (0, 0, 0)), 3, "rotate")
    scale = _vec(node.get("scale", 1), 3, "scale")
    for m in meshes:
        m.transform(at, rot, scale)
    sets = [meshes]
    mirror = node.get("mirror")
    if mirror:
        if mirror not in ("x", "y", "z"):
            raise ValueError("%s: mirror must be \"x\", \"y\" or \"z\"" % label)
        sc = tuple(-1 if a == mirror else 1 for a in "xyz")
        sets = sets + [[m.copy().transform(scale=sc) for m in s] for s in sets]
    rep = node.get("repeat")
    if rep:
        count = int(rep.get("count", 2))
        if not 1 <= count <= 200:
            raise ValueError("%s: repeat count must be between 1 and 200" % label)
        off = _vec(rep.get("offset", (0, 0, 0)), 3, "repeat offset")
        rr = _vec(rep.get("rotate", (0, 0, 0)), 3, "repeat rotate")
        rs = float(rep.get("scale", 1.0))
        base = sets
        sets = []
        for k in range(count):
            for s in base:
                sets.append([m.copy().transform(rotate=tuple(a * k for a in rr), scale=rs ** k).transform(at=tuple(o * k for o in off))
                             for m in s] if k else s)
    rad = node.get("radial")
    if rad:
        count = int(rad.get("count", 2))
        if not 1 <= count <= 200:
            raise ValueError("%s: radial count must be between 1 and 200" % label)
        axis = rad.get("axis", "y")
        if axis not in ("x", "y", "z"):
            raise ValueError("%s: radial axis must be \"x\", \"y\" or \"z\"" % label)
        start, sweep = float(rad.get("start", 0)), float(rad.get("sweep", 360))
        vary = rad.get("vary") or {}
        rng = random.Random(int(vary.get("seed", 0)) * 7919 + count)
        base = sets
        sets = []
        for k in range(count):
            ang = start + (sweep * k / count if abs(sweep) >= 360 else sweep * k / max(1, count - 1))
            ang += rng.uniform(-1, 1) * float(vary.get("angle", 0))
            sc = 1.0 + rng.uniform(-1, 1) * float(vary.get("scale", 0))
            tilt = rng.uniform(-1, 1) * float(vary.get("tilt", 0))
            r = tuple(ang if a == axis else 0 for a in "xyz")
            for s in base:
                sets.append([m.copy().transform(rotate=(0, 0, tilt), scale=sc).transform(rotate=r) for m in s])
    return [m for s in sets for m in s]


def build_node(node, comps, top, material, depth=0):
    if depth > 12:
        raise ValueError("components are nested too deep (does one use itself?)")
    if not isinstance(node, dict):
        raise ValueError("every part must be an object, got %r" % (node,))
    material = node.get("material", material)
    if "use" in node:
        unknown = set(node) - USE_KEYS
        if unknown:
            raise ValueError("use %s: unknown field(s) %s" % (node["use"], ", ".join(sorted(unknown))))
        if str(node["use"]).startswith("lib:"):
            # a whole library model as one piece of a bigger scene
            lib_name = node["use"][4:]
            detail = node.get("detail", comps.get("__detail__", "medium"))
            if detail not in _models.DETAIL:
                raise ValueError("use %s: detail must be low, medium or high" % node["use"])
            lib = _models.library(detail, int(node.get("seed", comps.get("__seed__", 1))))
            if lib_name not in lib:
                raise ValueError("no library model %r (run `rbx_mesh.py list`)" % lib_name)
            sub_comps = dict(lib[lib_name].get("components") or {})
            sub_comps.update({k: v for k, v in comps.items() if k.startswith("__")})
            meshes = []
            for child in lib[lib_name]["parts"]:
                meshes += build_node(copy.deepcopy(child), sub_comps, top, material, depth + 1)
            return instances(meshes, node, "use " + node["use"])
        if node["use"] not in comps:
            raise ValueError("no component named %r (components: %s)" % (node["use"], ", ".join(sorted(comps)) or "none"))
        meshes = build_node(copy.deepcopy(comps[node["use"]]), comps, top, material, depth + 1)
        return instances(meshes, node, "use " + node["use"])
    if "group" in node or "parts" in node:
        unknown = set(node) - GROUP_KEYS
        if unknown:
            raise ValueError("group %s: unknown field(s) %s" % (node.get("group"), ", ".join(sorted(unknown))))
        meshes = []
        for child in node.get("parts") or []:
            meshes += build_node(child, comps, top, material, depth + 1)
        return instances(meshes, node, "group %s" % node.get("group"))
    name = str(node.get("name") or "part")
    unknown = set(node) - PART_KEYS
    if unknown:
        raise ValueError("part %s: unknown field(s) %s. Fields: %s" % (name, ", ".join(sorted(unknown)), ", ".join(sorted(PART_KEYS))))
    shape = node.get("shape")
    if shape not in G.SHAPES:
        raise ValueError("part %s: unknown shape %r (use %s)" % (name, shape, ", ".join(sorted(G.SHAPES))))
    try:
        m = G.SHAPES[shape](**(node.get("args") or {}))
    except TypeError as e:
        raise ValueError("part %s (%s): %s. Run `rbx_mesh.py shapes` for the arguments." % (name, shape, e))
    except (KeyError, IndexError) as e:
        raise ValueError("part %s (%s): missing or malformed argument %s" % (name, shape, e))
    G.apply_mods(m, node.get("mods"))
    G.paint(m, node.get("color", "#A0A0A0"), node.get("color2"), node.get("axis", "y"), float(node.get("power", 1.0)),
            float(node.get("shade", 0.35)), float(node.get("jitter", 0.0)), seed=len(name) * 31 + len(m.f))
    m.crease = 0.0 if node.get("flat") else float(node.get("crease", 35.0))
    m.top, m.material, m.name = top or name, material, name
    m.base = G.hex_rgb(node.get("color", "#A0A0A0"))
    return instances([m], node, "part " + name)


def build(spec, detail="medium", seed=1, scale=None):
    if not isinstance(spec, dict) or not isinstance(spec.get("parts"), list) or not spec["parts"]:
        raise ValueError('a model needs a "parts" list')
    comps = dict(spec.get("components") or {})
    comps["__detail__"] = spec.get("detail", detail)
    comps["__seed__"] = seed
    leaves = []
    for i, node in enumerate(spec["parts"]):
        top = str(node.get("name") or node.get("group") or node.get("use") or "part_%d" % (i + 1)) if isinstance(node, dict) else ""
        leaves += build_node(node, comps, top, None)
        if sum(len(m.f) for m in leaves) > MAX_TRIANGLES:
            raise ValueError("the model passed %d triangles; lower sides, detail, resolution or copies" % MAX_TRIANGLES)
    G.ground_shade(leaves, float(spec.get("ground_shade", 0.12)))
    return scale_model(leaves, float(scale if scale else spec.get("scale", 1.0)))


AVATAR_HEIGHT = 5.0      # a Roblox character is about 5 studs tall; sizes are judged against that


def scale_model(leaves, factor):
    if abs(factor - 1.0) > 1e-9:
        if not 0.01 <= factor <= 200:
            raise ValueError("scale must be between 0.01 and 200")
        for m in leaves:
            m.transform(scale=factor)
    return leaves


def flat_grid(smooth, blocks=10, block_size=None, seed=1):
    """The cube grid in the flat colours of the design, sitting on the stud grid. This is exactly what the
    parts export writes, so pictures made from it show the real result."""
    filled, lo, cell = G.voxels(smooth, int(blocks), 0.0, seed, block_size)
    palette = sorted({getattr(m, "base", (0.63, 0.63, 0.63)) for m in smooth})
    flat = {}
    for key, (col, mat) in filled.items():
        flat[key] = (min(palette, key=lambda p: sum((p[i] - col[i]) ** 2 for i in range(3))), mat)
    lo = [round(lo[0] / cell) * cell, round(lo[1] / cell) * cell, round(lo[2] / cell) * cell]
    return flat, lo, cell


def stylise(leaves, spec, style=None, blocks=None, studs=None, seed=1, stud_size=None, block_size=None, shaded=False):
    """Apply a stud style when the spec or the command line asks for it.
    stud   = keep the shapes, add chunky round studs on every flat top (brick-built town and prop packs)
    blocks = rebuild the model from big cubes (stepped eggs, ores, fruit, blocky trees)"""
    st = spec.get("stud") if isinstance(spec.get("stud"), dict) else {}
    style = style or spec.get("style") or ("stud" if st else None)
    if style in (None, "smooth"):
        return leaves
    if style == "stud":
        lo = [min(m.bounds()[0][i] for m in leaves) for i in range(3)]
        hi = [max(m.bounds()[1][i] for m in leaves) for i in range(3)]
        size = float(stud_size or st.get("size") or 0)
        if size <= 0:                                 # chunky by default: about a dozen studs along the longest side
            size = max(0.25, round(max(hi[i] - lo[i] for i in range(3)) / 12.0 * 2) / 2.0)
        extra, _ = G.add_studs(leaves, size)
        return leaves + extra
    if style == "blocks":
        n = int(blocks or st.get("blocks", 10))
        grid = None if shaded else flat_grid(leaves, n, block_size, seed)
        out, _ = G.studify(leaves, n, studs or st.get("studs", "mark"), float(st.get("jitter", 0.02)) if shaded else 0.0, seed, block_size, grid)
        return out
    raise ValueError("style must be \"smooth\", \"stud\" or \"blocks\"")


def outputs(name, leaves, split=False):
    """Group leaves into the meshes that will be written: [(mesh name, [leaves], material)]."""
    groups, order = {}, []
    for m in leaves:
        key = (m.top, m.material) if split else (None, m.material)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(m)
    out = []
    for key in order:
        base = key[0] if split else (name if key[1] is None else "%s_%s" % (name, str(key[1]).lower()))
        chunks, cur, tris = [], [], 0
        for m in groups[key]:
            for piece in G.split_for_limits(m):
                if cur and tris + len(piece.f) > G.TRIANGLE_LIMIT:
                    chunks.append(cur)
                    cur, tris = [], 0
                cur.append(piece)
                tris += len(piece.f)
        chunks.append(cur)
        for i, c in enumerate(chunks):
            out.append((base if len(chunks) == 1 else "%s_%d" % (base, i + 1), c, key[1]))
    return out


def report(name, leaves, outs=None):
    lo = [min(m.bounds()[0][i] for m in leaves) for i in range(3)]
    hi = [max(m.bounds()[1][i] for m in leaves) for i in range(3)]
    rep = {"name": name, "triangles": sum(len(m.f) for m in leaves), "size_studs": [round(hi[i] - lo[i], 2) for i in range(3)],
           "height_in_avatars": round((hi[1] - lo[1]) / AVATAR_HEIGHT, 2), "meshes": [], "problems": []}
    bad_open, bad_inside = set(), set()
    for m in leaves:
        label = getattr(m, "name", None) or m.top or name
        if getattr(m, "voxel", False):
            continue                      # block models are solid, but blocks touching on one edge share that edge
        if not m.closed():
            bad_open.add(label)
        elif m.volume() <= 0:
            bad_inside.add(label)
    for label in sorted(bad_open):
        rep["problems"].append("%s is not a closed surface%s" % (label, "" if "blob" not in label else " (raise the blob resolution)"))
    for label in sorted(bad_inside):
        rep["problems"].append("%s is inside out" % label)
    for oname, group, material in outs or []:
        tris = sum(len(m.f) for m in group)
        rep["meshes"].append({"name": oname, "triangles": tris, "material": material})
        if tris > G.TRIANGLE_LIMIT:
            rep["problems"].append("%s has %d triangles (limit %d per mesh)" % (oname, tris, G.TRIANGLE_LIMIT))
    return rep


def save_png(path, rows):
    import _raster
    h, w = len(rows), len(rows[0])
    cv = _raster.Canvas(w, h)
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            cv.px[y * w + x] = [p[0], p[1], p[2], 1.0]
    cv.save(path)


def avatar_dummy(x, z):
    """A plain block figure 5 studs tall, drawn next to a model so its size can be judged."""
    grey, dark = "#B8BEC6", "#8D949D"
    spec = {"ground_shade": 0, "parts": [
        {"name": "legs", "shape": "rounded_box", "args": {"w": 1.9, "h": 2.0, "d": 0.95, "radius": 0.08, "segments": 1}, "at": [0, 1.0, 0], "color": dark},
        {"name": "torso", "shape": "rounded_box", "args": {"w": 2.0, "h": 2.0, "d": 1.0, "radius": 0.08, "segments": 1}, "at": [0, 3.0, 0], "color": grey},
        {"name": "arm", "shape": "rounded_box", "args": {"w": 0.95, "h": 2.0, "d": 0.95, "radius": 0.08, "segments": 1}, "at": [1.5, 3.0, 0], "color": grey, "mirror": "x"},
        {"name": "head", "shape": "rounded_box", "args": {"w": 1.2, "h": 1.1, "d": 1.2, "radius": 0.3, "segments": 3}, "at": [0, 4.55, 0], "color": grey},
    ]}
    leaves = build(spec)
    for m in leaves:
        m.transform(at=(x, 0, z))
    return leaves


def preview(jobs, path, size=360, views=2, detail="medium", style=None, blocks=None, studs=None, scale=None, stud_size=None, avatar=True,
            block_size=None, outline=False, shaded=False):
    """One row of views per model when there are few models, otherwise one view each in a grid."""
    tiles = []
    for _, spec in jobs:
        leaves = stylise(build(spec, detail, 1, scale), spec, style, blocks, studs, 1, stud_size, block_size, shaded)
        is_blocks = (style or spec.get("style")) == "blocks" and not shaded
        if avatar:
            lo = [min(m.bounds()[0][i] for m in leaves) for i in range(3)]
            hi = [max(m.bounds()[1][i] for m in leaves) for i in range(3)]
            if (hi[1] - lo[1]) > 1.2 and max(hi[0] - lo[0], hi[2] - lo[2]) < 60:
                leaves = leaves + avatar_dummy(hi[0] + 2.2, hi[2] - 0.6)
        yaws = [35.0] if views == 1 or len(jobs) > 3 else [35.0, 215.0][:views] if views <= 2 else [35.0, 125.0, 215.0, 305.0][:views]
        for yaw in yaws:
            tiles.append(G.render(leaves, size=size, yaw=yaw, outline=2 if outline else 0, flat=is_blocks))
    cols = min(4, len(tiles))
    rows = []
    for r in range(0, len(tiles), cols):
        band = tiles[r:r + cols]
        while len(band) < cols:
            band.append([[(0.93, 0.94, 0.96)] * size for _ in range(size)])
        for y in range(size):
            rows.append([p for t in band for p in t[y]])
    save_png(path, rows)


def check_file(path):
    name = os.path.splitext(os.path.basename(path))[0]
    if path.lower().endswith(".glb"):
        named = G.read_glb(path)
    elif path.lower().endswith(".obj"):
        named, cur, verts = [], None, []
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                t = line.split()
                if not t:
                    continue
                if t[0] == "v" and len(t) >= 4:
                    verts.append([float(t[1]), float(t[2]), float(t[3])])
                elif t[0] in ("o", "g"):
                    cur = [" ".join(t[1:]) or "object", []]
                    named.append(cur)
                elif t[0] == "f":
                    if cur is None:
                        cur = ["object", []]
                        named.append(cur)
                    ids = [int(x.split("/")[0]) for x in t[1:]]
                    ids = [i - 1 if i > 0 else len(verts) + i for i in ids]
                    for k in range(1, len(ids) - 1):
                        cur[1].append((ids[0], ids[k], ids[k + 1]))
        out = []
        for oname, faces in named:
            if not faces:
                continue
            ids, vv, remap = {}, [], {}
            for i in sorted({i for f in faces for i in f}):
                key = tuple(round(c, 5) for c in verts[i])
                if key not in ids:
                    ids[key] = len(vv)
                    vv.append(list(verts[i]))
                remap[i] = ids[key]
            out.append((oname, G.Mesh(vv, [f2 for f2 in (tuple(remap[i] for i in f) for f in faces) if len(set(f2)) == 3])))
        named = out
    else:
        raise ValueError("%s: give a .glb or .obj file" % path)
    if not named:
        raise ValueError("%s has no meshes" % path)
    leaves = []
    for oname, m in named:
        m.name = m.top = oname
        leaves.append(m)
    rep = report(name, leaves, [(oname, [m], None) for oname, m in named])
    # A file holds whole meshes, not our separate closed parts: touching parts merge when welded, so an open
    # edge here is only a warning unless the mesh has a real hole.
    rep["note"] = "closed-surface results for files with overlapping parts can be false alarms; trust `make` output"
    return rep


def show(r):
    print("%s  %d triangles  %s studs (%.1fx a character's height)  %d mesh(es)%s"
          % (r["name"], r["triangles"], " x ".join(str(s) for s in r["size_studs"]), r["height_in_avatars"], len(r["meshes"]),
             "" if not r["problems"] else "  PROBLEMS"))
    for m in r["meshes"]:
        if m.get("material"):
            print("    %s: %d triangles, set Material to %s" % (m["name"], m["triangles"], m["material"]))
    if r.get("parts"):
        print("    as Roblox parts: %d parts, blocks of %s studs (.rbxmx and .build.luau)" % (r["parts"], r["block_size"]))
    for p in r["problems"]:
        print("  ! " + p)


def load_specs(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    specs = data if isinstance(data, list) else data.get("models", [data])
    for s in specs:
        if not isinstance(s, dict) or not s.get("name") or not all(c.isalnum() or c == "_" for c in s["name"]):
            raise ValueError('each model needs a "name" made of letters, digits and _')
    return specs


def recolour(node, table):
    """Swap colours through a whole spec: the quick way to make tiers and rarities of one model."""
    if isinstance(node, dict):
        return {k: (table.get(str(v).upper(), v) if k in ("color", "color2") and isinstance(v, str) else recolour(v, table)) for k, v in node.items()}
    if isinstance(node, (list, tuple)):
        return [recolour(v, table) for v in node]
    return node


def gather(a):
    jobs = [(s["name"], s) for s in (load_specs(a.spec) if a.spec else [])]
    variations = getattr(a, "variations", 1)
    names = sorted(_models.library()) if getattr(a, "all", False) else a.names
    for n in names:
        if n not in _models.library():
            sys.exit("no model %r in the library. Run `rbx_mesh.py list`, or describe your own with --spec." % n)
        for v in range(variations):
            jobs.append((n if variations == 1 else "%s_%d" % (n, v + 1), _models.library(a.detail, a.seed + v)[n]))
    if not jobs:
        sys.exit("nothing to do: give model names%s or --spec FILE" % (", --all" if hasattr(a, "all") else ""))
    if getattr(a, "recolor", None):
        table = {}
        for pair in a.recolor:
            if "=" not in pair:
                sys.exit("--recolor takes FROM=TO pairs such as '#FFE9A8=#4CC9F0'")
            src, dst = pair.split("=", 1)
            G.hex_rgb(src), G.hex_rgb(dst)
            table[src.upper()] = dst
        jobs = [(n, recolour(spec, table)) for n, spec in jobs]
    if getattr(a, "name", None):
        if len(jobs) != 1 or not all(c.isalnum() or c == "_" for c in a.name):
            sys.exit("--name renames one model (letters, digits and _)")
        jobs = [(a.name, jobs[0][1])]
    return jobs


def cmd_shapes():
    print("SHAPES (args)")
    for name in sorted(G.SHAPES):
        fn = G.SHAPES[name]
        doc = (inspect.getdoc(fn) or "").split("\n")[0]
        print("  %-12s %s%s" % (name, str(inspect.signature(fn)), ("  -- " + doc) if doc else ""))
    print("\nBLOB ITEMS  {type: sphere, at, r} | {type: ellipsoid, at, r: [x,y,z]} | {type: capsule, a, b, r, r2} | "
          "{type: box, at, size, round}; add \"subtract\": true to carve")
    print("\nMODIFIERS (in order, in \"mods\": [...])")
    print("  {subdivide: n}  more triangles, same shape (do this before noise, bend or twist on coarse shapes)")
    print("  {round: n}      smooth subdivision: organic, rounded")
    print("  {smooth: n}     relax the surface")
    print("  {noise: {amount, scale, seed, octaves}}  bumps along the surface")
    print("  {inflate: x}  {twist: degrees}  {taper: top_scale}  {bend: degrees}")
    print("  {bulge: {amount, axis}}  push the middle out, edges stay: sails, cushions, curved shields")
    print("\nPART FIELDS")
    print("  name, shape, args, at [x,y,z], rotate [x,y,z] degrees, scale (number or [x,y,z])")
    print("  color, color2 (gradient end), axis (y, x, z, radial), power, shade (0-1, crease darkening, default 0.35),")
    print("  jitter (0-0.15, per-face variation), flat (true = faceted) or crease (degrees, default 35), material (Neon, Glass...)")
    print("  mirror (x|y|z), repeat {count, offset, rotate, scale}, radial {count, axis, start, sweep, vary {scale, angle, tilt, seed}}")
    print("\nSTRUCTURE")
    print("  {\"group\": name, \"parts\": [...], at, rotate, scale, mirror, repeat, radial}")
    print("  \"components\": {name: part-or-group} at the top, then {\"use\": name, at, rotate, scale, ...}")
    print("  top level: name, parts, components, ground_shade (default 0.12),")
    print("             scale (multiplier; a character is 5 studs tall),")
    print("             style: \"stud\" (studs on flat tops; stud: {size}) or \"blocks\" (big cubes; stud: {blocks, studs: round|all|mark|none})")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Make detailed 3D models (GLB with baked colours) for Roblox Studio's 3D Importer.")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("shapes")
    sub.add_parser("example-spec")
    sub.add_parser("example-scene")
    sp = sub.add_parser("spec")
    sp.add_argument("name")
    sp.add_argument("--detail", choices=sorted(_models.DETAIL), default="medium")
    sp.add_argument("--seed", type=int, default=1)
    m = sub.add_parser("make")
    m.add_argument("names", nargs="*")
    m.add_argument("--all", action="store_true")
    m.add_argument("--spec")
    m.add_argument("--detail", choices=sorted(_models.DETAIL), default="medium")
    m.add_argument("--variations", type=int, default=1)
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--style", choices=("smooth", "stud", "blocks"),
                   help="stud = same shapes with chunky studs on every flat top; blocks = rebuilt from big cubes")
    m.add_argument("--stud-size", type=float, help="stud style: distance between studs, in studs (default: about 12 along the longest side)")
    m.add_argument("--blocks", type=int, help="blocks style: cubes along the longest side (4-48, default 10)")
    m.add_argument("--studs", choices=("round", "all", "mark", "none"),
                   help="blocks style: square stud marks on all sides (default), round studs on top, round on all sides, or none")
    m.add_argument("--recolor", nargs="+", metavar="FROM=TO", help="swap colours, e.g. '#FFE9A8=#4CC9F0': tiers and rarities of one model")
    m.add_argument("--name", help="name for the result (one model)")
    m.add_argument("--scale", type=float, help="multiply the model's size (library models are already at character scale)")
    m.add_argument("--out", default="models")
    m.add_argument("--split", action="store_true", help="one mesh per top-level part instead of one coloured mesh")
    m.add_argument("--obj", action="store_true", help="also write an OBJ (no colours)")
    m.add_argument("--linear", action="store_true", help="write vertex colours as linear values instead of sRGB")
    m.add_argument("--no-vertex-colors", action="store_true", help="one flat material colour per mesh instead")
    m.add_argument("--json", action="store_true")
    m.add_argument("--parts", action="store_true",
                   help="blocks style: also write real Roblox Parts with stud surfaces (<name>.rbxmx and <name>.build.luau)")
    m.add_argument("--block-size", type=float, help="blocks style: exact cube size in studs (1 = one stud per cube) instead of --blocks")
    m.add_argument("--outline", action="store_true", help="with --parts: add a black outline (Highlight) around the model")
    m.add_argument("--shaded", action="store_true", help="blocks style: keep gradients and shading instead of flat design colours")
    v = sub.add_parser("preview")
    v.add_argument("names", nargs="*")
    v.add_argument("--spec")
    v.add_argument("--detail", choices=sorted(_models.DETAIL), default="medium")
    v.add_argument("--seed", type=int, default=1)
    v.add_argument("--style", choices=("smooth", "stud", "blocks"),
                   help="stud = same shapes with chunky studs on every flat top; blocks = rebuilt from big cubes")
    v.add_argument("--stud-size", type=float, help="stud style: distance between studs, in studs (default: about 12 along the longest side)")
    v.add_argument("--blocks", type=int, help="blocks style: cubes along the longest side (4-48, default 10)")
    v.add_argument("--studs", choices=("round", "all", "mark", "none"),
                   help="blocks style: square stud marks on all sides (default), round studs on top, round on all sides, or none")
    v.add_argument("--recolor", nargs="+", metavar="FROM=TO", help="swap colours, e.g. '#FFE9A8=#4CC9F0': tiers and rarities of one model")
    v.add_argument("--name", help="name for the result (one model)")
    v.add_argument("--scale", type=float, help="multiply the model's size (library models are already at character scale)")
    v.add_argument("--size", type=int, default=360)
    v.add_argument("--views", type=int, default=2, choices=(1, 2, 4))
    v.add_argument("--out", default="preview.png")
    v.add_argument("--block-size", type=float, help="blocks style: exact cube size in studs")
    v.add_argument("--outline", action="store_true", help="draw the black outline that --outline gives the parts export")
    v.add_argument("--shaded", action="store_true", help="blocks style: keep gradients and shading instead of flat design colours")
    v.add_argument("--no-avatar", action="store_true", help="leave out the 5-stud figure that shows the scale")
    c = sub.add_parser("check")
    c.add_argument("files", nargs="+")
    c.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            lib = _models.library()
            print("models (%d): %s" % (len(lib), ", ".join(sorted(lib))))
            print("detail: low, medium, high.  `rbx_mesh.py spec <name>` prints a model as a spec; `shapes` lists the building blocks.")
            return 0
        if a.cmd == "shapes":
            return cmd_shapes()
        if a.cmd == "example-spec":
            print(json.dumps(_models.EXAMPLE, indent=2))
            return 0
        if a.cmd == "example-scene":
            print(json.dumps(_models.CAMPSITE, indent=1))
            return 0
        if a.cmd == "spec":
            lib = _models.library(a.detail, a.seed)
            if a.name not in lib:
                sys.exit("no model %r in the library. Run `rbx_mesh.py list`." % a.name)
            print(json.dumps(dict({"name": a.name}, **lib[a.name]), indent=1))
            return 0
        if a.cmd == "check":
            reports = [check_file(f) for f in a.files]
            if a.json:
                print(json.dumps(reports, indent=2))
            else:
                for r in reports:
                    show(r)
            return 1 if any(any("triangles (limit" in p for p in r["problems"]) for r in reports) else 0
        if a.cmd == "preview":
            if not 120 <= a.size <= 800:
                sys.exit("--size must be between 120 and 800")
            jobs = gather(a)
            if len(jobs) > 16:
                sys.exit("preview at most 16 models at a time")
            preview(jobs, a.out, a.size, a.views, a.detail, a.style, a.blocks, a.studs, a.scale, a.stud_size, not a.no_avatar, a.block_size, a.outline, a.shaded)
            print("%s  (%s)" % (a.out, ", ".join(n for n, _ in jobs)))
            return 0
        if a.cmd == "make":
            if not 1 <= a.variations <= 16:
                sys.exit("--variations must be between 1 and 16")
            jobs = gather(a)
            os.makedirs(a.out, exist_ok=True)
            reports = []
            for name, spec in jobs:
                leaves = stylise(build(spec, a.detail, a.seed, a.scale), spec, a.style, a.blocks, a.studs, a.seed, a.stud_size, a.block_size, a.shaded)
                outs = outputs(name, leaves, a.split)
                named = [(oname, group) for oname, group, _ in outs]
                path = os.path.join(a.out, name + ".glb")
                G.write_glb(path, named, vertex_colors=not a.no_vertex_colors, linear=a.linear)
                if a.obj:
                    G.write_obj(os.path.join(a.out, name + ".obj"), named)
                r = report(name, leaves, outs)
                r["file"] = path
                if a.parts:
                    if (a.style or spec.get("style")) != "blocks":
                        sys.exit("--parts needs --style blocks: parts are boxes, so the model has to be built from blocks")
                    smooth = build(spec, a.detail, a.seed, a.scale)
                    st = spec.get("stud") if isinstance(spec.get("stud"), dict) else {}
                    flat, lo, cell = flat_grid(smooth, int(a.blocks or st.get("blocks", 10)), a.block_size, a.seed)
                    plist = G.parts_from_boxes(G.greedy_boxes(flat, 255), lo, cell)
                    studs_on = (a.studs or st.get("studs", "mark")) != "none"
                    G.write_rbxmx(os.path.join(a.out, name + ".rbxmx"), name, plist, studs_on, a.outline)
                    G.write_parts_luau(os.path.join(a.out, name + ".build.luau"), name, plist, studs_on, a.outline)
                    r["parts"] = len(plist)
                    r["block_size"] = round(cell, 3)
                with open(os.path.join(a.out, name + ".parts.json"), "w", encoding="utf-8") as f:
                    json.dump({"name": name, "size_studs": r["size_studs"], "triangles": r["triangles"],
                               "after_import": "Set each MeshPart's Color to white (255, 255, 255) so the baked colours show "
                                               "unchanged, then set the Material listed here where one is given.",
                               "meshes": r["meshes"]}, f, indent=2)
                reports.append(r)
            if a.json:
                print(json.dumps(reports, indent=2))
            else:
                for r in reports:
                    show(r)
                print("Import with Studio: File > Import 3D (the .glb). Check the size in the preview; set each MeshPart's "
                      "Color to white so the baked colours show; materials are listed in <name>.parts.json.")
            return 1 if any(r["problems"] for r in reports) else 0
    except (ValueError, OSError) as e:
        sys.exit("error: %s" % e)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
