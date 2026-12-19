"""Tiny antialiased 2D rasteriser and PNG writer (standard library only).

Shapes are signed distance functions, so edges are antialiased without supersampling. Coordinates in a
spec are normalised: (0,0) is the top-left corner and (1,1) the bottom-right, whatever the pixel size.

Used by rbx_emoji.py (emoji and icons) and rbx_vfx.py (particle textures).
"""
import math
import struct
import zlib


def colour(value, default=(0, 0, 0, 1)):
    """'#RRGGBB' or '#RRGGBBAA' -> (r, g, b, a) floats 0..1."""
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        v = [float(x) for x in value]
        return tuple(v + [1.0])[:4] if len(v) == 3 else tuple(v[:4])
    s = str(value).lstrip("#")
    if len(s) not in (6, 8):
        raise ValueError("colour must be #RRGGBB or #RRGGBBAA, got %r" % (value,))
    try:
        n = [int(s[i:i + 2], 16) / 255.0 for i in range(0, len(s), 2)]
    except ValueError:
        raise ValueError("colour must be #RRGGBB or #RRGGBBAA, got %r" % (value,))
    return tuple(n + [1.0])[:4]


# ------------------------------------------------------------------ distance functions (pixels)
def sd_circle(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def sd_ellipse(cx, cy, rx, ry):
    rx, ry = max(rx, 1e-6), max(ry, 1e-6)

    def f(x, y):
        px, py = x - cx, y - cy
        k1 = math.hypot(px / rx, py / ry)
        k2 = math.hypot(px / (rx * rx), py / (ry * ry))
        return (k1 - 1.0) * k1 / k2 if k2 > 1e-9 else -min(rx, ry)
    return f


def sd_box(cx, cy, hw, hh, radius=0.0):
    radius = min(radius, hw, hh)

    def f(x, y):
        qx, qy = abs(x - cx) - (hw - radius), abs(y - cy) - (hh - radius)
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - radius
    return f


def sd_polygon(points):
    pts = list(points)
    n = len(pts)

    def f(x, y):
        d = (x - pts[0][0]) ** 2 + (y - pts[0][1]) ** 2
        sign = 1.0
        j = n - 1
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[j]
            ex, ey = bx - ax, by - ay
            wx, wy = x - ax, y - ay
            den = ex * ex + ey * ey
            t = max(0.0, min(1.0, (wx * ex + wy * ey) / den)) if den > 1e-12 else 0.0
            dx, dy = wx - ex * t, wy - ey * t
            d = min(d, dx * dx + dy * dy)
            c1, c2, c3 = y >= ay, y < by, ex * wy > ey * wx
            if (c1 and c2 and c3) or (not c1 and not c2 and not c3):
                sign = -sign
            j = i
        return sign * math.sqrt(d)
    return f


def sd_polyline(points, width):
    pts = list(points)
    half = width / 2.0

    def f(x, y):
        best = 1e18
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            ex, ey = bx - ax, by - ay
            den = ex * ex + ey * ey
            t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / den)) if den > 1e-12 else 0.0
            dx, dy = x - ax - ex * t, y - ay - ey * t
            best = min(best, dx * dx + dy * dy)
        return math.sqrt(best) - half
    return f


def arc_points(cx, cy, rx, ry, start_deg, end_deg, steps=24):
    """Points along an ellipse arc; angles in degrees, 0 = right, 90 = down (screen coordinates)."""
    out = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        out.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return out


def rotate_points(points, cx, cy, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in points]


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, width, height=None):
        self.w, self.h = int(width), int(height or width)
        self.px = [[0.0, 0.0, 0.0, 0.0] for _ in range(self.w * self.h)]

    def fill(self, sdf, bbox, rgba, rgba2=None, soft=0.0):
        """Paint a shape. bbox = (x0, y0, x1, y1) in pixels. rgba2 gives a vertical gradient (top rgba, bottom
        rgba2). soft > 0 fades the edge over that many pixels (for glows and particle textures)."""
        x0, y0 = max(0, int(math.floor(bbox[0])) - 1), max(0, int(math.floor(bbox[1])) - 1)
        x1, y1 = min(self.w, int(math.ceil(bbox[2])) + 1), min(self.h, int(math.ceil(bbox[3])) + 1)
        span = max(1e-6, bbox[3] - bbox[1])
        for y in range(y0, y1):
            row = y * self.w
            if rgba2 is not None:
                t = max(0.0, min(1.0, (y + 0.5 - bbox[1]) / span))
                r, g, b, a = [rgba[i] + (rgba2[i] - rgba[i]) * t for i in range(4)]
            else:
                r, g, b, a = rgba
            for x in range(x0, x1):
                d = sdf(x + 0.5, y + 0.5)
                if soft > 0:
                    cov = max(0.0, min(1.0, -d / soft))
                    cov = cov * cov * (3 - 2 * cov)
                else:
                    cov = max(0.0, min(1.0, 0.5 - d))
                if cov <= 0.0:
                    continue
                sa = a * cov
                p = self.px[row + x]
                da = p[3]
                oa = sa + da * (1 - sa)
                if oa <= 0:
                    continue
                p[0] = (r * sa + p[0] * da * (1 - sa)) / oa
                p[1] = (g * sa + p[1] * da * (1 - sa)) / oa
                p[2] = (b * sa + p[2] * da * (1 - sa)) / oa
                p[3] = oa

    def bleed(self, passes=4):
        """Give fully transparent pixels the colour of their nearest painted neighbours. Without this an engine
        that filters the texture mixes in black from the invisible pixels and draws a dark fringe."""
        w, h, px = self.w, self.h, self.px
        done = [p[3] > 0 for p in px]
        for _ in range(passes):
            new = []
            for y in range(h):
                for x in range(w):
                    i = y * w + x
                    if done[i]:
                        continue
                    acc, n = [0.0, 0.0, 0.0], 0
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < w and 0 <= yy < h and done[yy * w + xx]:
                            q = px[yy * w + xx]
                            acc[0] += q[0]; acc[1] += q[1]; acc[2] += q[2]; n += 1
                    if n:
                        new.append((i, acc[0] / n, acc[1] / n, acc[2] / n))
            if not new:
                break
            for i, r, g, b in new:
                px[i][0], px[i][1], px[i][2] = r, g, b
                done[i] = True

    def paste(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                if 0 <= ox + x < self.w and 0 <= oy + y < self.h:
                    self.px[(oy + y) * self.w + ox + x] = list(other.px[y * other.w + x])

    def coverage(self):
        """Share of pixels that are not fully transparent (0..1)."""
        return sum(1 for p in self.px if p[3] > 0.01) / float(len(self.px))

    def png(self):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            for p in self.px[y * self.w:(y + 1) * self.w]:
                raw += bytes(max(0, min(255, int(round(c * 255)))) for c in p)

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.png())


# ------------------------------------------------------------------ spec -> canvas
def _bbox_of(points, pad):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def draw_shape(cv, sh):
    """Draw one shape dict. Normalised coordinates; see docs/makers.md for the fields."""
    S = float(min(cv.w, cv.h))
    kind = sh.get("type")
    rot = float(sh.get("rotate", 0))
    if kind == "circle":
        cx, cy, r = sh["cx"] * S, sh["cy"] * S, sh["r"] * S
        sdf, bbox = sd_circle(cx, cy, r), (cx - r, cy - r, cx + r, cy + r)
    elif kind == "ellipse":
        cx, cy, rx, ry = sh["cx"] * S, sh["cy"] * S, sh["rx"] * S, sh["ry"] * S
        if rot:
            base, m = sd_ellipse(0, 0, rx, ry), max(rx, ry)
            c, s = math.cos(math.radians(-rot)), math.sin(math.radians(-rot))
            sdf = lambda x, y: base((x - cx) * c - (y - cy) * s, (x - cx) * s + (y - cy) * c)
            bbox = (cx - m, cy - m, cx + m, cy + m)
        else:
            sdf, bbox = sd_ellipse(cx, cy, rx, ry), (cx - rx, cy - ry, cx + rx, cy + ry)
    elif kind == "rect":
        cx, cy, hw, hh = sh["cx"] * S, sh["cy"] * S, sh["w"] * S / 2, sh["h"] * S / 2
        rad = sh.get("radius", 0) * S
        if rot:
            base, m = sd_box(0, 0, hw, hh, rad), math.hypot(hw, hh)
            c, s = math.cos(math.radians(-rot)), math.sin(math.radians(-rot))
            sdf = lambda x, y: base((x - cx) * c - (y - cy) * s, (x - cx) * s + (y - cy) * c)
            bbox = (cx - m, cy - m, cx + m, cy + m)
        else:
            sdf, bbox = sd_box(cx, cy, hw, hh, rad), (cx - hw, cy - hh, cx + hw, cy + hh)
    elif kind == "polygon":
        pts = [(x * S, y * S) for x, y in sh["points"]]
        if len(pts) < 3:
            raise ValueError("a polygon needs at least 3 points")
        if rot:
            bx = _bbox_of(pts, 0)
            pts = rotate_points(pts, (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, rot)
        sdf, bbox = sd_polygon(pts), _bbox_of(pts, 0)
    elif kind in ("line", "arc"):
        width = sh.get("width", 0.04) * S
        if kind == "line":
            pts = [(x * S, y * S) for x, y in sh["points"]]
        else:
            pts = arc_points(sh["cx"] * S, sh["cy"] * S, sh.get("rx", sh.get("r", 0.1)) * S,
                             sh.get("ry", sh.get("r", 0.1)) * S, sh.get("start", 0), sh.get("end", 180))
        if len(pts) < 2:
            raise ValueError("a line needs at least 2 points")
        sdf, bbox = sd_polyline(pts, width), _bbox_of(pts, width / 2)
        sh = dict(sh, fill=sh.get("fill", sh.get("stroke", "#000000")))
    else:
        raise ValueError("unknown shape type %r (use circle, ellipse, rect, polygon, line, arc)" % (kind,))
    soft = sh.get("soft", 0) * S
    ow = sh.get("outline_width", 0) * S
    if sh.get("outline") and ow > 0:
        cv.fill(lambda x, y: sdf(x, y) - ow, (bbox[0] - ow, bbox[1] - ow, bbox[2] + ow, bbox[3] + ow), colour(sh["outline"]))
    if sh.get("fill"):
        cv.fill(sdf, bbox, colour(sh["fill"]), colour(sh["fill2"]) if sh.get("fill2") else None, soft)


def render(spec, size=None):
    size = int(size or spec.get("size", 128))
    cv = Canvas(size)
    for sh in spec.get("shapes", []):
        draw_shape(cv, sh)
    cv.bleed()
    return cv
