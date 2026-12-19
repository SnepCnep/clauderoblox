#!/usr/bin/env python3
"""Make custom emoji and icons for a Roblox game: PNG files, a sprite sheet and a Luau module. Stdlib only.

    rbx_emoji.py list                                   # the built-in designs
    rbx_emoji.py make smile heart star --out assets/emoji
    rbx_emoji.py make --all --size 128 --palette '{"base":"#7CE38B"}' --out assets/emoji
    rbx_emoji.py make --spec my_emoji.json --out assets/emoji
    rbx_emoji.py sheet assets/emoji --out assets/emoji_sheet.png --luau src/shared/Emoji.luau
    rbx_emoji.py example-spec                           # prints a spec to start from

Every design is original and drawn from simple shapes, so a set shares one palette and outline and looks like
it belongs to your game. A spec is JSON: {"name": "...", "shapes": [...]} with normalised coordinates
(0,0 top-left, 1,1 bottom-right). Shape types: circle, ellipse, rect, polygon, line, arc.

The PNGs still have to be uploaded to Roblox (Asset Manager or Creator Dashboard) and pass moderation.
Chat between players must go through TextChatService, which does not show custom images inside messages:
use these for reactions, stickers, UI and name tags, not for a self-made chat.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _raster as R

PALETTE = {
    "base": "#FFD23F",      # face / main colour
    "shade": "#F6A21E",     # bottom of the gradient
    "outline": "#5B3A00",
    "feature": "#3B2400",   # eyes, mouth, brows
    "accent": "#FF4D6D",    # hearts, tongue, cheeks
    "white": "#FFFFFF",
    "cool": "#4CC9F0",      # tears, gems
    "dark": "#2B2D42",
}
OW = 0.035   # outline width


def _face(p):
    return [{"type": "circle", "cx": .5, "cy": .5, "r": .43, "fill": p["base"], "fill2": p["shade"],
             "outline": p["outline"], "outline_width": OW},
            {"type": "ellipse", "cx": .38, "cy": .26, "rx": .16, "ry": .08, "fill": "#FFFFFF55", "rotate": -20}]


def _eyes(p, kind="dot", y=.42):
    out = []
    for cx in (.35, .65):
        if kind == "dot":
            out.append({"type": "ellipse", "cx": cx, "cy": y, "rx": .05, "ry": .065, "fill": p["feature"]})
        elif kind == "happy":      # ^ ^
            out.append({"type": "arc", "cx": cx, "cy": y + .03, "rx": .07, "ry": .06, "start": 200, "end": 340,
                        "width": .04, "fill": p["feature"]})
        elif kind == "closed":     # sleepy
            out.append({"type": "arc", "cx": cx, "cy": y - .01, "rx": .07, "ry": .05, "start": 20, "end": 160,
                        "width": .04, "fill": p["feature"]})
        elif kind == "wide":
            out.append({"type": "circle", "cx": cx, "cy": y, "r": .085, "fill": p["white"], "outline": p["feature"],
                        "outline_width": .015})
            out.append({"type": "circle", "cx": cx, "cy": y, "r": .04, "fill": p["feature"]})
        elif kind == "heart":
            out.append({"type": "polygon", "points": _heart(cx, y, .1), "fill": p["accent"]})
    return out


def _mouth(p, kind):
    if kind == "smile":
        return [{"type": "arc", "cx": .5, "cy": .55, "rx": .2, "ry": .15, "start": 20, "end": 160, "width": .045, "fill": p["feature"]}]
    if kind == "sad":
        return [{"type": "arc", "cx": .5, "cy": .76, "rx": .17, "ry": .11, "start": 200, "end": 340, "width": .045, "fill": p["feature"]}]
    if kind == "flat":
        return [{"type": "line", "points": [[.36, .68], [.64, .68]], "width": .045, "fill": p["feature"]}]
    if kind == "open":
        pts = [[.29, .58]] + [[x / 1.0, y / 1.0] for x, y in R.arc_points(.5, .58, .21, .2, 0, 180, 18)]
        return [{"type": "polygon", "points": pts, "fill": p["feature"]},
                {"type": "ellipse", "cx": .5, "cy": .72, "rx": .09, "ry": .045, "fill": p["accent"]}]
    if kind == "o":
        return [{"type": "ellipse", "cx": .5, "cy": .7, "rx": .07, "ry": .09, "fill": p["feature"]}]
    return []


def _heart(cx, cy, size, steps=90):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append([cx + x / 34.0 * size * 2, cy - (y + 2.5) / 34.0 * size * 2])
    return pts


def _star(cx, cy, r_out, r_in, points=5, rot=-90):
    out = []
    for i in range(points * 2):
        a = math.radians(rot + i * 180.0 / points)
        r = r_out if i % 2 == 0 else r_in
        out.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return out


def _drop(cx, cy, w, h, steps=24):
    pts = [[cx, cy - h]]
    for x, y in R.arc_points(cx, cy, w, w, -30, 210, steps):
        pts.append([x, y])
    return pts


def designs(p):
    d = {}
    d["smile"] = _face(p) + _eyes(p) + _mouth(p, "smile")
    d["grin"] = _face(p) + _eyes(p) + _mouth(p, "open")
    d["laugh"] = _face(p) + _eyes(p, "happy") + _mouth(p, "open")
    d["sad"] = _face(p) + _eyes(p) + _mouth(p, "sad")
    d["cry"] = d["sad"] + [{"type": "polygon", "points": _drop(.3, .62, .045, .12), "fill": p["cool"],
                            "outline": p["outline"], "outline_width": .012}]
    d["angry"] = _face(dict(p, base="#FF7A59", shade="#E0452B")) + _eyes(p, y=.46) + _mouth(p, "sad") + [
        {"type": "line", "points": [[.25, .3], [.43, .37]], "width": .045, "fill": p["feature"]},
        {"type": "line", "points": [[.75, .3], [.57, .37]], "width": .045, "fill": p["feature"]}]
    d["cool"] = _face(p) + _mouth(p, "smile") + [
        {"type": "rect", "cx": .35, "cy": .42, "w": .22, "h": .15, "radius": .05, "fill": p["dark"]},
        {"type": "rect", "cx": .65, "cy": .42, "w": .22, "h": .15, "radius": .05, "fill": p["dark"]},
        {"type": "line", "points": [[.1, .38], [.9, .38]], "width": .035, "fill": p["dark"]},
        {"type": "line", "points": [[.29, .39], [.34, .44]], "width": .02, "fill": "#FFFFFF88"}]
    d["love"] = _face(p) + _eyes(p, "heart") + _mouth(p, "smile")
    d["wink"] = _face(p) + [_eyes(p)[0], _eyes(p, "happy")[1]] + _mouth(p, "smile")
    d["wow"] = _face(p) + _eyes(p, "wide", y=.4) + _mouth(p, "o")
    d["sleepy"] = _face(p) + _eyes(p, "closed") + _mouth(p, "flat")
    d["heart"] = [{"type": "polygon", "points": _heart(.5, .5, .43), "fill": p["accent"], "fill2": "#C9184A",
                   "outline": "#590D22", "outline_width": OW},
                  {"type": "ellipse", "cx": .33, "cy": .33, "rx": .09, "ry": .05, "fill": "#FFFFFF66", "rotate": -35}]
    d["star"] = [{"type": "polygon", "points": _star(.5, .53, .45, .2), "fill": p["base"], "fill2": p["shade"],
                  "outline": p["outline"], "outline_width": OW}]
    d["fire"] = [
        {"type": "polygon", "points": [[.5, .06], [.62, .3], [.74, .24], [.86, .62], [.72, .88], [.5, .95], [.28, .88],
                                       [.14, .62], [.24, .36], [.36, .46]], "fill": "#FF9F1C", "fill2": "#E63946",
         "outline": "#6A040F", "outline_width": OW},
        {"type": "polygon", "points": [[.5, .46], [.62, .66], [.6, .82], [.5, .88], [.4, .82], [.38, .66]],
         "fill": "#FFE66D"}]
    d["bolt"] = [{"type": "polygon", "points": [[.6, .05], [.2, .55], [.45, .55], [.36, .95], [.8, .4], [.54, .4]],
                  "fill": p["base"], "fill2": p["shade"], "outline": p["outline"], "outline_width": OW}]
    d["check"] = [{"type": "circle", "cx": .5, "cy": .5, "r": .43, "fill": "#52B788", "fill2": "#2D6A4F",
                   "outline": "#1B4332", "outline_width": OW},
                  {"type": "line", "points": [[.3, .52], [.44, .66], [.71, .36]], "width": .09, "fill": p["white"]}]
    d["cross"] = [{"type": "circle", "cx": .5, "cy": .5, "r": .43, "fill": "#EF476F", "fill2": "#C9184A",
                   "outline": "#590D22", "outline_width": OW},
                  {"type": "line", "points": [[.34, .34], [.66, .66]], "width": .09, "fill": p["white"]},
                  {"type": "line", "points": [[.66, .34], [.34, .66]], "width": .09, "fill": p["white"]}]
    d["coin"] = [{"type": "circle", "cx": .5, "cy": .5, "r": .43, "fill": p["base"], "fill2": p["shade"],
                  "outline": p["outline"], "outline_width": OW},
                 {"type": "circle", "cx": .5, "cy": .5, "r": .32, "fill": p["shade"], "fill2": p["base"]},
                 {"type": "polygon", "points": _star(.5, .51, .2, .09), "fill": p["base"]},
                 {"type": "ellipse", "cx": .36, "cy": .24, "rx": .12, "ry": .05, "fill": "#FFFFFF66", "rotate": -25}]
    d["gem"] = [{"type": "polygon", "points": [[.28, .16], [.72, .16], [.92, .4], [.5, .92], [.08, .4]],
                 "fill": p["cool"], "fill2": "#4361EE", "outline": "#1D2A6B", "outline_width": OW},
                {"type": "polygon", "points": [[.08, .4], [.92, .4], [.5, .92]], "fill": "#00000022"},
                {"type": "polygon", "points": [[.36, .4], [.64, .4], [.5, .92]], "fill": "#FFFFFF22"},
                {"type": "polygon", "points": [[.28, .16], [.5, .16], [.36, .4], [.08, .4]], "fill": "#FFFFFF44"}]
    d["thumbs_up"] = [
        {"type": "rect", "cx": .22, "cy": .68, "w": .18, "h": .4, "radius": .04, "fill": p["cool"],
         "outline": p["outline"], "outline_width": OW},
        {"type": "polygon", "points": [[.36, .5], [.48, .12], [.6, .14], [.62, .42], [.86, .42], [.9, .52], [.84, .88],
                                       [.36, .88]], "fill": p["base"], "fill2": p["shade"], "outline": p["outline"],
         "outline_width": OW}]
    d["skull"] = [
        {"type": "rect", "cx": .5, "cy": .78, "w": .36, "h": .22, "radius": .05, "fill": "#F1F3F5",
         "outline": p["dark"], "outline_width": OW},
        {"type": "circle", "cx": .5, "cy": .44, "r": .36, "fill": "#F8F9FA", "fill2": "#DEE2E6", "outline": p["dark"],
         "outline_width": OW},
        {"type": "rect", "cx": .5, "cy": .74, "w": .34, "h": .2, "radius": .04, "fill": "#E9ECEF"},
        {"type": "ellipse", "cx": .35, "cy": .46, "rx": .095, "ry": .11, "fill": p["dark"]},
        {"type": "ellipse", "cx": .65, "cy": .46, "rx": .095, "ry": .11, "fill": p["dark"]},
        {"type": "polygon", "points": [[.5, .58], [.55, .67], [.45, .67]], "fill": p["dark"]},
        {"type": "line", "points": [[.42, .76], [.42, .86]], "width": .022, "fill": p["dark"]},
        {"type": "line", "points": [[.5, .76], [.5, .86]], "width": .022, "fill": p["dark"]},
        {"type": "line", "points": [[.58, .76], [.58, .86]], "width": .022, "fill": p["dark"]}]
    return d


EXAMPLE = {
    "name": "slime",
    "size": 128,
    "shapes": [
        {"type": "ellipse", "cx": 0.5, "cy": 0.62, "rx": 0.42, "ry": 0.32, "fill": "#7CE38B", "fill2": "#2FA84F",
         "outline": "#145A2A", "outline_width": 0.035},
        {"type": "ellipse", "cx": 0.36, "cy": 0.45, "rx": 0.12, "ry": 0.05, "fill": "#FFFFFF66", "rotate": -15},
        {"type": "circle", "cx": 0.38, "cy": 0.62, "r": 0.05, "fill": "#0B2E14"},
        {"type": "circle", "cx": 0.62, "cy": 0.62, "r": 0.05, "fill": "#0B2E14"},
        {"type": "arc", "cx": 0.5, "cy": 0.68, "rx": 0.1, "ry": 0.07, "start": 20, "end": 160, "width": 0.035, "fill": "#0B2E14"},
    ],
}


def load_specs(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    specs = data if isinstance(data, list) else data.get("emoji", [data])
    for s in specs:
        if not isinstance(s, dict) or not s.get("name") or not isinstance(s.get("shapes"), list):
            raise ValueError('each emoji needs "name" and a "shapes" list')
        if not all(c.isalnum() or c == "_" for c in s["name"]):
            raise ValueError("emoji name %r: use letters, digits and _ only" % s["name"])
    return specs


def read_png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("%s is not a PNG" % path)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def cmd_make(a):
    palette = dict(PALETTE)
    if a.palette:
        extra = json.loads(a.palette)
        unknown = set(extra) - set(PALETTE)
        if unknown:
            sys.exit("unknown palette key(s) %s; keys: %s" % (", ".join(sorted(unknown)), ", ".join(PALETTE)))
        for v in extra.values():
            R.colour(v)
        palette.update(extra)
    built = designs(palette)
    specs = []
    if a.spec:
        specs += load_specs(a.spec)
    names = sorted(built) if a.all else a.names
    for n in names:
        if n not in built:
            sys.exit("no built-in design %r. Run `rbx_emoji.py list`, or draw your own with --spec." % n)
        specs.append({"name": n, "shapes": built[n]})
    if not specs:
        sys.exit("nothing to make: give names, --all or --spec FILE")
    if not 16 <= a.size <= 1024:
        sys.exit("--size must be between 16 and 1024")
    os.makedirs(a.out, exist_ok=True)
    report = []
    for s in specs:
        cv = R.render(s, a.size)
        path = os.path.join(a.out, s["name"] + ".png")
        cv.save(path)
        report.append({"name": s["name"], "file": path, "size": a.size, "coverage": round(cv.coverage(), 2)})
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        for r in report:
            warn = "  (nearly empty: check the spec)" if r["coverage"] < 0.05 else ""
            print("%s  %dx%d  %d%% filled%s" % (r["file"], r["size"], r["size"], r["coverage"] * 100, warn))
        print("Look at the PNGs before uploading. Then: rbx_emoji.py sheet %s --out <sheet.png> --luau <Emoji.luau>" % a.out)
    return 0


def cmd_sheet(a):
    files = sorted(f for f in os.listdir(a.dir) if f.lower().endswith(".png"))
    if not files:
        sys.exit("no PNG files in %s" % a.dir)
    sizes = {read_png_size(os.path.join(a.dir, f)) for f in files}
    if len(sizes) != 1 or len({s[0] for s in sizes} | {s[1] for s in sizes}) != 1:
        sys.exit("all PNGs must be square and the same size; found %s" % sorted(sizes))
    cell = sizes.pop()[0]
    pad = 2
    step = cell + pad * 2
    cols = int(math.ceil(math.sqrt(len(files))))
    rows = int(math.ceil(len(files) / float(cols)))
    w, h = cols * step, rows * step
    if max(w, h) > 1024:
        sys.exit("%d icons of %dpx need a %dx%d sheet; keep a sheet at 1024 or less (use a smaller --size or two sheets)"
                 % (len(files), cell, w, h))
    # Rebuild from the PNGs so a sheet can also be made from hand-edited files.
    import zlib
    sheet = R.Canvas(w, h)
    rects = {}
    for i, f in enumerate(files):
        data = open(os.path.join(a.dir, f), "rb").read()
        pos, idat = 8, b""
        ctype_ok = True
        while pos < len(data):
            n = int.from_bytes(data[pos:pos + 4], "big")
            tag = data[pos + 4:pos + 8]
            body = data[pos + 8:pos + 8 + n]
            if tag == b"IHDR" and (body[8], body[9], body[12]) != (8, 6, 0):
                ctype_ok = False
            if tag == b"IDAT":
                idat += body
            pos += 12 + n
        if not ctype_ok:
            sys.exit("%s: only 8-bit RGBA PNGs without interlacing can go on a sheet" % f)
        raw = zlib.decompress(idat)
        stride = cell * 4
        prev = bytearray(stride)
        ox, oy = (i % cols) * step + pad, (i // cols) * step + pad
        for y in range(cell):
            ft = raw[y * (stride + 1)]
            line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
            for x in range(stride):
                left = line[x - 4] if x >= 4 else 0
                up = prev[x]
                ul = prev[x - 4] if x >= 4 else 0
                if ft == 1:
                    line[x] = (line[x] + left) & 255
                elif ft == 2:
                    line[x] = (line[x] + up) & 255
                elif ft == 3:
                    line[x] = (line[x] + ((left + up) >> 1)) & 255
                elif ft == 4:
                    pa, pb, pc = abs(up - ul), abs(left - ul), abs(left + up - 2 * ul)
                    line[x] = (line[x] + (left if pa <= pb and pa <= pc else up if pb <= pc else ul)) & 255
            prev = line
            for x in range(cell):
                sheet.px[(oy + y) * w + ox + x] = [line[x * 4 + k] / 255.0 for k in range(4)]
        rects[os.path.splitext(f)[0]] = (ox, oy)
    sheet.bleed(pad)
    sheet.save(a.out)
    print("%s  %dx%d  %d icons of %dpx" % (a.out, w, h, len(files), cell))
    if a.luau:
        lines = ["--!strict",
                 "-- Generated by rbx_emoji.py (roblox-devkit). Upload %s, then put its asset id in `image`." % os.path.basename(a.out),
                 "-- Usage: label.Image = Emoji.image; label.ImageRectSize = Emoji.cell; label.ImageRectOffset = Emoji.icons.smile",
                 "local Emoji = {",
                 '\timage = "rbxassetid://0",',
                 "\tcell = Vector2.new(%d, %d)," % (cell, cell),
                 "\ticons = {"]
        for name in sorted(rects):
            key = name if (name[0].isalpha() or name[0] == "_") and all(c.isalnum() or c == "_" for c in name) else None
            lines.append("\t\t%s = Vector2.new(%d, %d)," % (key if key else '["%s"]' % name.replace('"', ""), rects[name][0], rects[name][1]))
        lines += ["\t},", "}", "", "return Emoji", ""]
        os.makedirs(os.path.dirname(os.path.abspath(a.luau)), exist_ok=True)
        with open(a.luau, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(a.luau)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Make custom emoji and icons (PNG, sprite sheet, Luau module).")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("example-spec")
    m = sub.add_parser("make")
    m.add_argument("names", nargs="*")
    m.add_argument("--all", action="store_true")
    m.add_argument("--spec")
    m.add_argument("--size", type=int, default=128)
    m.add_argument("--palette", help="JSON object overriding palette colours")
    m.add_argument("--out", default="emoji")
    m.add_argument("--json", action="store_true")
    s = sub.add_parser("sheet")
    s.add_argument("dir")
    s.add_argument("--out", required=True)
    s.add_argument("--luau")
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            print("designs: " + ", ".join(sorted(designs(PALETTE))))
            print("palette keys: " + ", ".join("%s=%s" % kv for kv in PALETTE.items()))
            return 0
        if a.cmd == "example-spec":
            print(json.dumps(EXAMPLE, indent=2))
            return 0
        if a.cmd == "make":
            return cmd_make(a)
        if a.cmd == "sheet":
            return cmd_sheet(a)
    except (ValueError, KeyError, OSError) as e:
        sys.exit("error: %s" % (("missing field %s" % e) if isinstance(e, KeyError) else e))
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
