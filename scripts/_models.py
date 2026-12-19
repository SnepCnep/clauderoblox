"""Model library for rbx_mesh.py: detailed props, nature and small structures as specs.

Every model here is an ordinary spec (the same JSON a user or Claude writes), so each one is also a worked
example: `rbx_mesh.py spec <name>` prints it. Sizes are in studs with the ground at y = 0.
"""
import math
import random

DETAIL = {"low": 0.6, "medium": 1.0, "high": 1.5}
SIZES = {
    "house": 4.0, "tower": 4.0, "well": 2.6, "fence": 2.6, "lamp_post": 2.2, "signpost": 2.5, "shop_stand": 2.6, "portal": 2.6, "pedestal": 1.8,
    "pine_tree": 3.6, "oak_tree": 3.6, "palm_tree": 3.2, "rock": 2.6, "bush": 2.2, "mushroom": 1.3, "cactus": 2.0, "crystal_cluster": 2.2, "flower": 1.2,
    "cloud": 4.0, "sword": 1.0, "shield": 1.4, "axe": 1.1, "pickaxe": 1.2, "potion": 1.0, "chest": 2.0, "barrel": 2.0, "crate": 2.0, "lantern": 1.1,
    "campfire": 2.2, "coin": 1.6, "gem": 1.6, "crown": 1.1, "key": 1.0, "bomb": 1.3, "trophy": 1.6, "gift_box": 1.6, "apple": 1.0, "bench": 2.0,
    "gears": 1.6, "machine": 2.6, "treadmill": 2.0, "fish": 1.0, "sofa": 2.0, "egg": 2.0, "egg_striped": 2.0, "ore": 2.2, "slime": 1.6,
    "snowman": 1.6, "duck": 1.1, "rocket": 4.0, "ufo": 3.4, "sports_car": 3.4, "police_car": 3.4, "pickup_truck": 3.2, "monster_truck": 3.2,
    "bus": 3.2, "formula_racer": 3.2, "tank": 3.4, "tractor": 3.0, "steam_train": 3.6, "helicopter": 3.6, "airplane": 4.0, "speedboat": 3.2,
    "pirate_ship": 4.0,
}
KEYS = ("at", "rotate", "scale", "color2", "axis", "power", "mods", "radial", "repeat", "mirror", "shade", "jitter",
        "flat", "crease", "material")


def P(name, shape, color, **kw):
    part = {"name": name, "shape": shape, "color": color}
    for k in KEYS:
        if k in kw:
            part[k] = kw.pop(k)
    part["args"] = kw
    return part


def G(name, parts, **kw):
    g = {"group": name, "parts": parts}
    g.update(kw)
    return g


def library(detail="medium", seed=1):
    k = DETAIL[detail]
    rng = random.Random(seed)

    def s(n, least=3):
        return max(least, int(round(n * k)))

    def res(n):
        return max(14, int(round(n * (0.75 if detail == "low" else 1.0 if detail == "medium" else 1.3))))

    def on_dome(count, radius, height, lo=0.25, hi=0.85):
        """Points spread over a dome (for spots, studs, gems): [(x, y, z, tilt_z, yaw)]."""
        out = []
        for i in range(count):
            a = 2 * math.pi * (i * 0.618034 + rng.random() * 0.15)
            t = lo + (hi - lo) * ((i + 0.5) / count)
            r = radius * math.sin(t * math.pi / 2)
            out.append((r * math.cos(a), height * math.cos(t * math.pi / 2), r * math.sin(a), math.degrees(t * math.pi / 2), a))
        return out

    L = {}

    # ---------------------------------------------------------------- nature
    tiers = []
    for i in range(5):
        r = 2.0 - i * 0.34
        h = 1.7 - i * 0.12
        tiers.append(P("needles_%d" % (i + 1), "lathe", "#1F5134", color2="#3F9B63", axis="radial",
                       at=(0, 1.5 + i * 0.95, 0), rotate=(0, i * 37, 0), jitter=0.07, crease=0, shade=0.5,
                       mods=[{"noise": {"amount": 0.16, "scale": 1.6, "seed": seed + i}}],
                       profile=[(0, 0.1), (r * 0.6, 0.02), (r, -0.12), (r * 0.9, 0.12), (r * 0.42, h * 0.55), (0.05, h)],
                       sides=s(13, 7)))
    L["pine_tree"] = {"parts": [
        P("trunk", "tube", "#5A3A22", color2="#7B5231", path=[(0, 0, 0), (0.04, 1.4, 0.02), (0, 3.2, 0)],
          radius=[0.5, 0.32, 0.18], sides=s(9, 6), cap="flat", mods=[{"noise": {"amount": 0.04, "scale": 3, "seed": seed}}]),
        P("root", "tube", "#553620", path=[(0.25, 0.35, 0), (0.6, 0.1, 0), (0.95, -0.05, 0)], radius=[0.2, 0.14, 0.05],
          sides=s(7, 5), radial={"count": 5, "vary": {"scale": 0.25, "angle": 20, "seed": seed}}),
    ] + tiers}

    canopy = [{"type": "sphere", "at": (0, 5.2, 0), "r": 1.7}]
    for i in range(7):
        a = 2 * math.pi * i / 7 + rng.uniform(-0.2, 0.2)
        canopy.append({"type": "sphere", "at": (1.7 * math.cos(a), 4.6 + rng.uniform(-0.3, 0.7), 1.7 * math.sin(a)),
                       "r": 1.15 + rng.uniform(-0.15, 0.25)})
    L["oak_tree"] = {"parts": [
        P("trunk", "tube", "#4E3524", color2="#6E4B31", path=[(0, 0, 0), (0.12, 1.2, 0.05), (-0.08, 2.4, 0), (0, 3.6, 0)],
          radius=[0.75, 0.46, 0.4, 0.34], sides=s(10, 6), cap="flat",
          mods=[{"noise": {"amount": 0.06, "scale": 2.2, "seed": seed}}]),
        P("root", "tube", "#4A3222", path=[(0.4, 0.5, 0), (0.9, 0.15, 0.1), (1.45, -0.05, 0.25)], radius=[0.3, 0.2, 0.06],
          sides=s(7, 5), radial={"count": 6, "vary": {"scale": 0.3, "angle": 18, "seed": seed}}),
        P("branch", "tube", "#553A27", path=[(0, 3.0, 0), (0.7, 3.8, 0.1), (1.5, 4.4, 0.2)], radius=[0.26, 0.18, 0.1],
          sides=s(7, 5), radial={"count": 4, "start": 30, "vary": {"scale": 0.2, "angle": 25, "seed": seed + 3}}),
        P("canopy", "blob", "#2C6B3A", color2="#6BBF59", items=canopy, blend=0.7, resolution=res(26), jitter=0.05, shade=0.6,
          mods=[{"smooth": 2}, {"noise": {"amount": 0.2, "scale": 1.3, "seed": seed}}]),
    ]}

    top = (1.35, 5.4, 0)
    L["palm_tree"] = {"parts": [
        P("trunk", "tube", "#8A6A47", color2="#A9875E", path=[(0, 0, 0), (0.2, 1.8, 0), (0.7, 3.7, 0), top],
          radius=[0.42, 0.3, 0.25, 0.22], sides=s(10, 6), cap="flat", crease=20,
          mods=[{"noise": {"amount": 0.05, "scale": 4, "seed": seed}}]),
        G("crown", at=top, parts=[
            P("frond", "extrude", "#2E7D4F", color2="#7BC96F", depth=0.07, bevel=0.02, shade=0.2,
              points=[(-0.1, 0), (0.1, 0), (0.34, 0.7), (0.4, 1.5), (0.28, 2.4), (0, 3.3), (-0.28, 2.4), (-0.4, 1.5), (-0.34, 0.7)],
              mods=[{"subdivide": 2}, {"bend": 115}], rotate=(0, 0, -18),
              radial={"count": 9, "vary": {"scale": 0.2, "angle": 12, "tilt": 14, "seed": seed}}),
            P("coconut", "sphere", "#5B3D26", r=0.24, detail=s(2, 1), at=(0.3, -0.25, 0), radial={"count": 3}),
        ]),
    ]}

    L["rock"] = {"parts": [
        P("boulder", "sphere", "#6F7783", color2="#A3ACB8", r=1.0, detail=3 if detail != "low" else 2, at=(0, 0.75, 0),
          scale=(1.45, 0.95, 1.15), crease=0, jitter=0.07, shade=0.7,
          mods=[{"noise": {"amount": 0.36, "scale": 0.95, "seed": seed, "octaves": 4}}]),
        P("stone_a", "sphere", "#7C8591", color2="#AAB3BE", r=0.5, detail=2, at=(1.55, 0.3, 0.55), scale=(1.2, 0.75, 1.0),
          crease=0, jitter=0.07, shade=0.6, mods=[{"noise": {"amount": 0.2, "scale": 1.7, "seed": seed + 5}}]),
        P("stone_b", "sphere", "#656D78", color2="#99A2AE", r=0.36, detail=2, at=(-1.35, 0.22, 0.85), scale=(1.1, 0.8, 1.2),
          crease=0, jitter=0.07, shade=0.6, mods=[{"noise": {"amount": 0.15, "scale": 2.2, "seed": seed + 9}}]),
    ]}

    bush = [{"type": "sphere", "at": (0, 0.9, 0), "r": 0.95}]
    for i in range(6):
        a = 2 * math.pi * i / 6
        bush.append({"type": "sphere", "at": (0.95 * math.cos(a), 0.6 + rng.uniform(0, 0.45), 0.95 * math.sin(a)),
                     "r": 0.6 + rng.uniform(0, 0.2)})
    berries = [P("berry_%d" % i, "sphere", "#D7263D", r=0.09, detail=1, at=(x * 1.02, 0.55 + y, z * 1.02))
               for i, (x, y, z, _, _) in enumerate(on_dome(9, 1.45, 1.25, 0.3, 0.9))]
    L["bush"] = {"parts": [
        P("leaves", "blob", "#2F7A45", color2="#74C365", items=bush, blend=0.45, resolution=res(26), jitter=0.06, shade=0.6,
          mods=[{"smooth": 2}, {"noise": {"amount": 0.13, "scale": 2.0, "seed": seed}}]),
        G("berries", berries),
    ]}

    spots = []
    for i, (x, y, z, tilt, yaw) in enumerate(on_dome(8, 1.22, 0.92, 0.2, 0.8)):
        spots.append(P("spot_%d" % i, "sphere", "#FFF4E0", r=0.17 + 0.07 * ((i * 7) % 3) / 2.0, detail=s(2, 1),
                       scale=(1, 0.3, 1), rotate=(0, 0, -tilt), at=(0, 0, 0)))
        spots[-1] = G("spot_%d" % i, [spots[-1]], rotate=(0, -math.degrees(yaw), 0), at=(x, 1.75 + y, z))
    L["mushroom"] = {"parts": [
        P("stem", "lathe", "#EFE3CF", color2="#FFF8EA", smooth=3, sides=s(16, 8),
          profile=[(0.5, 0), (0.42, 0.25), (0.3, 0.8), (0.27, 1.4), (0.34, 1.75)]),
        P("skirt", "lathe", "#E2D2B8", at=(0, 1.2, 0), smooth=2, sides=s(16, 8),
          profile=[(0.3, 0.12), (0.5, -0.12), (0.52, -0.08), (0.3, 0.2)]),
        P("gills", "lathe", "#D9C3A5", at=(0, 1.62, 0), sides=s(20, 10), profile=[(0.3, 0), (1.2, 0.12), (1.18, 0.2), (0.3, 0.2)]),
        P("cap", "lathe", "#B3202C", color2="#E84855", at=(0, 1.75, 0), smooth=3, sides=s(22, 10),
          profile=[(1.28, 0), (1.34, 0.12), (1.18, 0.5), (0.75, 0.82), (0, 0.95)]),
        G("spots", spots),
    ]}

    L["cactus"] = {"parts": [
        P("pot", "lathe", "#B5562E", color2="#D97B4F", sides=s(16, 8),
          profile=[(0.55, 0), (0.75, 0.8), (0.82, 0.8), (0.82, 0.98), (0.62, 0.98), (0.62, 0.85)]),
        P("soil", "cylinder", "#4A3423", r=0.62, h=0.1, sides=s(16, 8), at=(0, 0.86, 0)),
        P("body", "capsule", "#2F8F5B", color2="#5FBF7F", r=0.42, h=2.4, sides=s(14, 8), rings=s(4, 2), at=(0, 2.0, 0), crease=50),
        P("arm_left", "tube", "#2F8F5B", color2="#5FBF7F", axis="y", path=[(-0.3, 1.9, 0), (-0.95, 1.95, 0), (-1.0, 2.9, 0)],
          radius=0.24, sides=s(10, 6)),
        P("arm_right", "tube", "#2F8F5B", color2="#5FBF7F", path=[(0.3, 2.3, 0), (0.85, 2.35, 0), (0.9, 3.0, 0)], radius=0.2,
          sides=s(10, 6)),
        P("flower", "sphere", "#FF6FA8", color2="#FFD1E3", r=0.2, detail=1, at=(0, 3.3, 0), scale=(1, 0.6, 1)),
        P("petal", "sphere", "#FF8FBE", r=0.13, detail=1, scale=(1.5, 0.35, 0.8), at=(0.2, 3.26, 0), radial={"count": 6}),
    ]}

    shards = []
    for i in range(8):
        a = 2 * math.pi * i / 7.0
        d = 0.0 if i == 0 else 0.55 + rng.uniform(0, 0.25)
        h = 2.6 if i == 0 else 1.1 + rng.uniform(0, 1.0)
        r = 0.42 if i == 0 else 0.2 + rng.uniform(0, 0.12)
        shards.append(P("shard_%d" % i, "lathe", "#5B3FD6", color2="#C9B6FF", crease=0, jitter=0.08, shade=0.2, sides=6,
                        profile=[(r * 0.75, 0), (r, h * 0.72), (0, h)], at=(d * math.cos(a), 0.2, d * math.sin(a)),
                        rotate=(0 if i == 0 else rng.uniform(14, 30), -math.degrees(a) + 90, 0)))
    L["crystal_cluster"] = {"parts": [
        P("base", "sphere", "#5F6672", color2="#8D96A3", r=1.0, detail=2, at=(0, 0.15, 0), scale=(1.25, 0.35, 1.25), crease=0,
          jitter=0.07, mods=[{"noise": {"amount": 0.2, "scale": 1.6, "seed": seed}}]),
        G("crystals", shards),
    ]}

    L["flower"] = {"parts": [
        P("stem", "tube", "#3C8D4B", path=[(0, 0, 0), (0.12, 0.9, 0), (-0.05, 1.8, 0), (0, 2.5, 0)], radius=0.07, sides=s(8, 5)),
        P("leaf", "extrude", "#3F9B52", color2="#7CCB6B", depth=0.04, bevel=0.012, smooth=2,
          points=[(0, 0), (0.22, 0.35), (0.16, 0.8), (0, 1.1), (-0.16, 0.8), (-0.22, 0.35)],
          mods=[{"subdivide": 2}, {"bend": 60}], at=(0.05, 0.6, 0), rotate=(0, 0, -30), radial={"count": 2, "start": 20}),
        G("head", at=(0, 2.5, 0), rotate=(18, 0, 0), parts=[
            P("petal", "sphere", "#FFB703", color2="#FFE08A", axis="x", r=0.42, detail=s(2, 1), scale=(1.35, 0.16, 0.62),
              at=(0.5, 0, 0), rotate=(0, 0, 14), radial={"count": 10}),
            P("petal_back", "sphere", "#FB8500", r=0.4, detail=s(2, 1), scale=(1.3, 0.14, 0.6), at=(0.44, -0.05, 0),
              rotate=(0, 0, 4), radial={"count": 10, "start": 18}),
            P("centre", "sphere", "#6B3E1D", color2="#A0612F", r=0.3, detail=s(2, 1), scale=(1, 0.55, 1), at=(0, 0.06, 0),
              mods=[{"noise": {"amount": 0.02, "scale": 12}}]),
        ]),
    ]}

    # ---------------------------------------------------------------- props
    L["sword"] = {"parts": [
        P("blade", "extrude", "#C9D2DC", color2="#F4F7FA", depth=0.16, bevel=0.075, crease=20, shade=0.15,
          points=[(-0.2, 0), (0.2, 0), (0.22, 0.4), (0.19, 2.9), (0, 3.55), (-0.19, 2.9), (-0.22, 0.4)], at=(0, 0.2, 0)),
        P("fuller", "rounded_box", "#9AA7B5", w=0.07, h=2.3, d=0.18, radius=0.03, segments=2, at=(0, 1.55, 0)),
        P("guard", "tube", "#C9962B", color2="#F2C94C", path=[(-0.75, 0.32, 0), (-0.4, 0.14, 0), (0, 0.1, 0), (0.4, 0.14, 0), (0.75, 0.32, 0)],
          radius=[0.07, 0.11, 0.14, 0.11, 0.07], sides=s(10, 6), squash=1.3),
        P("guard_tip", "sphere", "#F2C94C", r=0.12, detail=s(2, 1), at=(0.8, 0.36, 0), mirror="x"),
        P("grip", "cylinder", "#4A2E1F", r=0.085, h=0.85, sides=s(10, 6), at=(0, -0.4, 0)),
        P("wrap", "torus", "#2E1B12", r=0.09, tube=0.028, sides=s(12, 6), tube_sides=s(6, 4), at=(0, -0.76, 0),
          repeat={"count": 6, "offset": (0, 0.145, 0)}),
        P("pommel", "lathe", "#C9962B", color2="#F2C94C", smooth=2, sides=s(12, 6), at=(0, -1.15, 0),
          profile=[(0.0, 0), (0.15, 0.06), (0.19, 0.17), (0.12, 0.3), (0.09, 0.34)]),
        P("gem", "sphere", "#E63946", color2="#FF8FA3", r=0.085, detail=1, crease=0, at=(0, 0.1, 0.13), scale=(1, 1, 0.6), mirror="z"),
    ]}

    L["shield"] = {"parts": [
        P("rim", "extrude", "#8D99A6", color2="#C3CCD6", depth=0.2, bevel=0.06, smooth=3,
          points=[(-1.0, 1.1), (0, 1.25), (1.0, 1.1), (1.0, 0.1), (0.6, -0.85), (0, -1.35), (-0.6, -0.85), (-1.0, 0.1)]),
        P("face", "extrude", "#1D4E89", color2="#3A86C8", depth=0.26, bevel=0.06, smooth=3,
          points=[(-0.86, 0.97), (0, 1.1), (0.86, 0.97), (0.86, 0.1), (0.52, -0.74), (0, -1.17), (-0.52, -0.74), (-0.86, 0.1)]),
        P("stripe", "rounded_box", "#F2C94C", w=0.2, h=2.0, d=0.3, radius=0.03, segments=1, at=(0, -0.02, 0)),
        P("bar", "rounded_box", "#F2C94C", w=1.55, h=0.2, d=0.3, radius=0.03, segments=1, at=(0, 0.35, 0)),
        P("boss", "sphere", "#C3CCD6", color2="#F1F4F7", r=0.3, detail=s(2, 1), scale=(1, 1, 0.55), at=(0, 0.35, 0.14)),
        P("rivet", "sphere", "#D7DEE6", r=0.06, detail=1, at=(0.93, 0.6, 0.1), mirror="x", repeat={"count": 3, "offset": (0, -0.5, 0)}),
    ]}

    L["axe"] = {"parts": [
        P("handle", "tube", "#6B4226", color2="#8C5A36", path=[(0, 0, 0), (0.06, 1.2, 0), (-0.04, 2.4, 0), (0, 3.4, 0)],
          radius=[0.11, 0.09, 0.09, 0.1], sides=s(9, 6), squash=1.3),
        P("head", "extrude", "#AEB8C3", color2="#E8EDF2", axis="x", depth=0.3, bevel=0.13, crease=25, at=(0, 2.9, 0),
          points=[(-0.3, 0.28), (0.25, 0.25), (0.75, 0.6), (1.15, 0.75), (1.3, 0.0), (1.15, -0.75), (0.75, -0.6), (0.25, -0.25), (-0.3, -0.28)]),
        P("collar", "rounded_box", "#5F6B78", w=0.36, h=0.62, d=0.34, radius=0.05, segments=2, at=(0, 2.9, 0)),
        P("wrap", "torus", "#3B2416", r=0.1, tube=0.03, sides=s(12, 6), tube_sides=s(6, 4), at=(0.02, 0.25, 0),
          repeat={"count": 5, "offset": (0.004, 0.14, 0)}),
        P("knob", "sphere", "#5A3620", r=0.14, detail=s(2, 1), at=(0, -0.02, 0), scale=(1, 0.8, 1.2)),
    ]}

    L["potion"] = {"parts": [
        P("bottle", "lathe", "#7B2CBF", color2="#E0AAFF", smooth=4, sides=s(22, 10), shade=0.2,
          profile=[(0.3, 0), (0.62, 0.08), (0.74, 0.5), (0.62, 0.95), (0.26, 1.2), (0.21, 1.55), (0.3, 1.6)]),
        P("shine", "sphere", "#F3E5FF", r=0.13, detail=s(2, 1), scale=(0.5, 1.6, 0.25), at=(-0.36, 0.66, 0.57), rotate=(0, -32, 14)),
        P("collar", "torus", "#C9962B", r=0.25, tube=0.06, sides=s(16, 8), tube_sides=s(8, 4), at=(0, 1.32, 0)),
        P("cork", "cylinder", "#B08968", color2="#D4B08C", r=0.2, h=0.36, sides=s(12, 6), bevel=0.04, at=(0, 1.72, 0),
          mods=[{"noise": {"amount": 0.012, "scale": 9}}]),
        P("string", "torus", "#8C6239", r=0.24, tube=0.025, sides=s(14, 6), tube_sides=4, at=(0, 1.45, 0), rotate=(8, 0, 6)),
        P("tag", "rounded_box", "#F4E3C1", w=0.26, h=0.36, d=0.03, radius=0.012, segments=1, at=(0.33, 1.2, 0.12), rotate=(0, -20, 14)),
    ]}

    half = [(0.75 * math.cos(math.pi * i / 10.0), 0.75 * math.sin(math.pi * i / 10.0)) for i in range(11)]
    band = [(0.8 * math.cos(math.pi * i / 10.0), 0.8 * math.sin(math.pi * i / 10.0)) for i in range(11)]
    L["chest"] = {"parts": [
        P("base", "rounded_box", "#7A4A28", color2="#9C6238", w=2.4, h=1.1, d=1.5, radius=0.07, segments=2, at=(0, 0.6, 0), jitter=0.03),
        G("lid", at=(0, 1.15, 0), rotate=(0, 90, 0), parts=[
            P("lid_wood", "extrude", "#84522D", color2="#A86B3E", points=half, depth=2.4, bevel=0.05, jitter=0.03),
            P("lid_band", "extrude", "#3D4650", color2="#6C7884", points=band, depth=0.2, at=(0, 0, 0.8), mirror="z"),
            P("lid_band_mid", "extrude", "#3D4650", color2="#6C7884", points=band, depth=0.2),
        ]),
        P("band", "rounded_box", "#3D4650", color2="#6C7884", w=0.2, h=1.16, d=1.6, radius=0.03, segments=1, at=(0.8, 0.6, 0), mirror="x"),
        P("band_mid", "rounded_box", "#3D4650", color2="#6C7884", w=0.2, h=1.16, d=1.6, radius=0.03, segments=1, at=(0, 0.6, 0)),
        P("trim", "rounded_box", "#3D4650", w=2.5, h=0.14, d=1.6, radius=0.03, segments=1, at=(0, 1.12, 0)),
        P("foot", "rounded_box", "#3D4650", w=0.3, h=0.18, d=0.3, radius=0.04, segments=1, at=(1.08, 0.09, 0.62), mirror="x"),
        P("foot_back", "rounded_box", "#3D4650", w=0.3, h=0.18, d=0.3, radius=0.04, segments=1, at=(1.08, 0.09, -0.62), mirror="x"),
        P("lock", "rounded_box", "#C9962B", color2="#F2C94C", w=0.36, h=0.46, d=0.14, radius=0.05, segments=2, at=(0, 1.0, 0.8)),
        P("keyhole", "cylinder", "#2B2118", r=0.05, h=0.05, sides=s(10, 6), rotate=(90, 0, 0), at=(0, 1.0, 0.87)),
        P("stud", "sphere", "#9AA5B1", r=0.045, detail=1, at=(0.8, 0.25, 0.82), mirror="x", repeat={"count": 3, "offset": (0, 0.3, 0)}),
    ]}

    L["barrel"] = {"parts": [
        P("staves", "lathe", "#7D4E2A", color2="#A66C3E", smooth=3, sides=s(16, 9), crease=18, jitter=0.05,
          profile=[(0.62, 0), (0.78, 0.5), (0.82, 1.0), (0.78, 1.5), (0.62, 2.0)]),
        P("lid", "cylinder", "#8E5B33", r=0.56, h=0.06, sides=s(16, 9), at=(0, 1.97, 0)),
        P("rim", "torus", "#6A4124", r=0.6, tube=0.05, sides=s(16, 9), tube_sides=s(6, 4), at=(0, 2.0, 0)),
        P("hoop_low", "torus", "#40474F", color2="#707A85", r=0.725, tube=0.05, sides=s(16, 9), tube_sides=s(6, 4), at=(0, 0.3, 0), scale=(1, 1.9, 1)),
        P("hoop_mid", "torus", "#40474F", color2="#707A85", r=0.825, tube=0.05, sides=s(16, 9), tube_sides=s(6, 4), at=(0, 1.0, 0), scale=(1, 1.9, 1)),
        P("hoop_high", "torus", "#40474F", color2="#707A85", r=0.725, tube=0.05, sides=s(16, 9), tube_sides=s(6, 4), at=(0, 1.7, 0), scale=(1, 1.9, 1)),
        P("bung", "cylinder", "#5C3A20", r=0.07, h=0.08, sides=s(8, 5), rotate=(90, 0, 0), at=(0, 1.0, 0.82)),
    ]}

    L["crate"] = {"parts": [
        P("panels", "box", "#A8783F", color2="#C4944F", w=1.84, h=1.84, d=1.84, at=(0, 1.0, 0), jitter=0.04),
        P("beam_x", "rounded_box", "#7A5226", color2="#96683A", w=2.0, h=0.2, d=0.2, radius=0.03, segments=1, at=(0, 0.1, 0.9),
          mirror="z", repeat={"count": 2, "offset": (0, 1.8, 0)}),
        P("beam_z", "rounded_box", "#7A5226", color2="#96683A", w=0.2, h=0.2, d=2.0, radius=0.03, segments=1, at=(0.9, 0.1, 0),
          mirror="x", repeat={"count": 2, "offset": (0, 1.8, 0)}),
        P("post", "rounded_box", "#7A5226", color2="#96683A", w=0.2, h=2.0, d=0.2, radius=0.03, segments=1, at=(0.9, 1.0, 0.9),
          radial={"count": 4}),
        P("brace", "rounded_box", "#8A5E2E", w=2.3, h=0.18, d=0.1, radius=0.02, segments=1, at=(0, 1.0, 0.93), rotate=(0, 0, 45),
          radial={"count": 4}),
        P("nail", "sphere", "#3B3F45", r=0.035, detail=1, at=(0.9, 0.1, 1.0), mirror="x", radial={"count": 4}),
    ]}

    L["lantern"] = {"parts": [
        P("base", "lathe", "#3A3F47", color2="#6B7480", sides=s(14, 8), profile=[(0.55, 0), (0.55, 0.1), (0.42, 0.2), (0.42, 0.3)]),
        P("glass", "lathe", "#FFC94D", color2="#FFF1B8", smooth=2, sides=s(14, 8), at=(0, 0.3, 0), material="Neon", shade=0,
          profile=[(0.36, 0), (0.4, 0.4), (0.36, 0.9)]),
        P("bar", "tube", "#3A3F47", path=[(0.42, 0.3, 0), (0.47, 0.75, 0), (0.42, 1.2, 0)], radius=0.035, sides=s(6, 4), cap="flat",
          radial={"count": 6}),
        P("cap", "lathe", "#3A3F47", color2="#6B7480", sides=s(14, 8), at=(0, 1.2, 0),
          profile=[(0.5, 0), (0.52, 0.06), (0.2, 0.36), (0.12, 0.4), (0.12, 0.5)]),
        P("handle", "torus", "#2B2F35", r=0.32, tube=0.03, sides=s(18, 8), tube_sides=s(6, 4), rotate=(90, 0, 0), at=(0, 1.9, 0)),
    ]}

    flame = [{"type": "ellipsoid", "at": (0, 0.55, 0), "r": (0.42, 0.55, 0.42)}, {"type": "capsule", "a": (0, 0.7, 0), "b": (0.08, 1.7, 0.05), "r": 0.3, "r2": 0.03},
             {"type": "capsule", "a": (-0.25, 0.5, 0.1), "b": (-0.4, 1.15, 0.2), "r": 0.2, "r2": 0.03},
             {"type": "capsule", "a": (0.25, 0.5, -0.12), "b": (0.45, 1.0, -0.25), "r": 0.18, "r2": 0.03}]
    L["campfire"] = {"parts": [
        P("stone", "sphere", "#737B86", color2="#A7AFBA", r=0.3, detail=2, scale=(1.2, 0.8, 1.0), at=(1.2, 0.18, 0), crease=0, jitter=0.07,
          mods=[{"noise": {"amount": 0.1, "scale": 2.5, "seed": seed}}], radial={"count": 9, "vary": {"scale": 0.25, "angle": 8, "seed": seed}}),
        P("log", "cylinder", "#5A3A22", color2="#7B5231", r=0.16, h=1.7, sides=s(8, 6), bevel=0.02, at=(0.55, 0.55, 0), rotate=(0, 0, 52),
          mods=[{"noise": {"amount": 0.02, "scale": 5}}], radial={"count": 5, "vary": {"angle": 10, "seed": seed}}),
        P("ash", "cylinder", "#2E2A27", r=0.9, h=0.08, sides=s(14, 8), at=(0, 0.04, 0)),
        P("flame", "blob", "#E63900", color2="#FFE14D", items=flame, blend=0.25, resolution=res(26), at=(0, 0.15, 0), material="Neon",
          shade=0, mods=[{"smooth": 2}, {"twist": 40}]),
        P("flame_core", "blob", "#FFB300", color2="#FFF7C2", items=flame, blend=0.25, resolution=res(20), at=(0, 0.2, 0.0),
          scale=0.6, material="Neon", shade=0, mods=[{"smooth": 2}, {"twist": -30}]),
    ]}

    L["coin"] = {"parts": [
        G("coin", at=(0, 0.6, 0), rotate=(90, 0, 0), parts=[
            P("disc", "cylinder", "#D9A521", color2="#FFD84D", r=0.56, h=0.1, sides=s(28, 12), bevel=0.02),
            P("rim", "torus", "#F2C94C", r=0.53, tube=0.055, sides=s(28, 12), tube_sides=s(8, 4)),
            P("star", "star", "#FFE680", r=0.3, r_inner=0.13, depth=0.05, bevel=0.02, rotate=(90, 0, 0), at=(0, 0.06, 0)),
            P("star_back", "star", "#FFE680", r=0.3, r_inner=0.13, depth=0.05, bevel=0.02, rotate=(90, 0, 0), at=(0, -0.06, 0)),
        ]),
    ]}

    L["gem"] = {"parts": [
        P("gem", "lathe", "#1C7ED6", color2="#A5D8FF", sides=8, crease=0, jitter=0.1, shade=0, at=(0, 0.7, 0),
          profile=[(0, -0.7), (0.56, 0.1), (0.4, 0.32), (0, 0.32)]),
    ]}

    L["crown"] = {"parts": [
        P("band", "lathe", "#C9962B", color2="#F7D560", sides=s(24, 12), profile=[(0.95, 0), (1.0, 0.06), (1.0, 0.5), (0.95, 0.56), (0.9, 0.56), (0.9, 0.3)]),
        P("trim_low", "torus", "#F7D560", r=1.0, tube=0.05, sides=s(24, 12), tube_sides=s(8, 4), at=(0, 0.06, 0)),
        P("trim_high", "torus", "#F7D560", r=1.0, tube=0.05, sides=s(24, 12), tube_sides=s(8, 4), at=(0, 0.5, 0)),
        P("velvet", "lathe", "#8E1B2F", color2="#C7354F", smooth=3, sides=s(20, 10), at=(0, 0.3, 0), profile=[(0.9, 0), (0.86, 0.5), (0.5, 0.85), (0, 0.95)]),
        P("point", "extrude", "#D9A521", color2="#FFE680", depth=0.09, bevel=0.03, points=[(-0.22, 0), (0.22, 0), (0.05, 0.6), (-0.05, 0.6)],
          at=(0, 0.52, 0.94), radial={"count": 8}),
        P("pearl", "sphere", "#FFF8E7", r=0.08, detail=s(2, 1), at=(0, 1.16, 0.94), radial={"count": 8}),
        P("jewel", "sphere", "#D7263D", color2="#FF8FA3", r=0.1, detail=1, crease=0, scale=(1, 1.2, 0.6), at=(0, 0.28, 1.0),
          radial={"count": 4}),
        P("jewel_blue", "sphere", "#1C7ED6", color2="#A5D8FF", r=0.085, detail=1, crease=0, scale=(1, 1.2, 0.6), at=(0, 0.28, 1.0),
          radial={"count": 4, "start": 45}),
        P("orb", "sphere", "#F7D560", r=0.12, detail=s(2, 1), at=(0, 1.3, 0)),
    ]}

    L["key"] = {"parts": [
        G("key", at=(0, 0.75, 0), parts=[
            P("bow", "torus", "#C9962B", color2="#F7D560", r=0.36, tube=0.09, sides=s(20, 10), tube_sides=s(8, 4), rotate=(90, 0, 0), at=(0, 1.0, 0)),
            P("collar", "lathe", "#F7D560", sides=s(12, 6), at=(0, 0.42, 0), profile=[(0.08, 0), (0.14, 0.05), (0.14, 0.14), (0.08, 0.2)]),
            P("shaft", "cylinder", "#C9962B", color2="#E8BD45", r=0.075, h=1.3, sides=s(12, 6), bevel=0.02, at=(0, -0.15, 0)),
            P("bit", "rounded_box", "#D9A521", w=0.34, h=0.14, d=0.09, radius=0.02, segments=1, at=(0.2, -0.7, 0)),
            P("bit_2", "rounded_box", "#D9A521", w=0.24, h=0.12, d=0.09, radius=0.02, segments=1, at=(0.15, -0.48, 0)),
        ]),
    ]}

    L["bomb"] = {"parts": [
        P("body", "sphere", "#22262B", color2="#4A525C", r=0.9, detail=s(3, 2), at=(0, 0.9, 0)),
        P("shine", "sphere", "#8D99A6", r=0.22, detail=s(2, 1), scale=(1.3, 0.8, 0.3), at=(-0.38, 1.3, 0.62), rotate=(-25, -30, 20)),
        P("neck", "cylinder", "#3A4149", color2="#6B7480", r=0.26, h=0.26, sides=s(12, 6), bevel=0.03, at=(0, 1.85, 0)),
        P("fuse", "tube", "#B08968", path=[(0, 1.95, 0), (0.05, 2.25, 0), (0.3, 2.45, 0.05), (0.5, 2.4, 0.1)], radius=0.045, sides=s(7, 5), cap="flat"),
        P("spark", "star", "#FFD84D", points=6, r=0.24, r_inner=0.09, depth=0.08, bevel=0.03, at=(0.56, 2.42, 0.1), rotate=(0, 20, 15), material="Neon", shade=0),
    ]}

    L["trophy"] = {"parts": [
        P("base", "rounded_box", "#3B2A1E", color2="#5C4130", w=1.3, h=0.4, d=1.3, radius=0.06, segments=2, at=(0, 0.2, 0)),
        P("plaque", "rounded_box", "#F7D560", w=0.7, h=0.2, d=0.04, radius=0.02, segments=1, at=(0, 0.2, 0.66)),
        P("stem", "lathe", "#C9962B", color2="#F7D560", smooth=3, sides=s(16, 8), at=(0, 0.4, 0),
          profile=[(0.45, 0), (0.4, 0.1), (0.14, 0.25), (0.1, 0.6), (0.2, 0.8)]),
        P("cup", "lathe", "#D9A521", color2="#FFE680", smooth=3, sides=s(22, 10), at=(0, 1.2, 0),
          profile=[(0.2, 0), (0.55, 0.2), (0.75, 0.75), (0.82, 1.3), (0.76, 1.3), (0.68, 0.8), (0.48, 0.38), (0, 0.26)]),
        P("handle", "tube", "#D9A521", path=[(0.72, 2.25, 0), (1.15, 2.3, 0), (1.25, 1.9, 0), (0.95, 1.55, 0), (0.6, 1.5, 0)], radius=0.065,
          sides=s(8, 5), mirror="x"),
        P("star", "star", "#FFF3B0", r=0.26, r_inner=0.11, depth=0.06, bevel=0.02, at=(0, 1.85, 0.78), rotate=(-8, 0, 0)),
    ]}

    # ---------------------------------------------------------------- structures
    roof = [(-2.3, 0), (2.3, 0), (0, 1.9)]
    window = G("window", [
        P("frame", "rounded_box", "#5B3D26", w=0.95, h=1.05, d=0.14, radius=0.03, segments=1),
        P("pane", "box", "#9BD4F5", color2="#D6F0FF", w=0.75, h=0.85, d=0.16),
        P("bar_v", "box", "#5B3D26", w=0.07, h=0.9, d=0.18),
        P("bar_h", "box", "#5B3D26", w=0.8, h=0.07, d=0.18),
        P("sill", "rounded_box", "#6B4A30", w=1.15, h=0.1, d=0.26, radius=0.02, segments=1, at=(0, -0.56, 0.04)),
    ])
    L["house"] = {"components": {"window": window}, "parts": [
        P("foundation", "rounded_box", "#7E8791", color2="#A6AFB9", w=4.2, h=0.5, d=3.4, radius=0.06, segments=1, at=(0, 0.25, 0), jitter=0.05),
        P("walls", "box", "#E9DCC3", color2="#F6EEDD", w=3.8, h=2.5, d=3.0, at=(0, 1.75, 0)),
        P("corner_beam", "rounded_box", "#5B3D26", w=0.22, h=2.5, d=0.22, radius=0.03, segments=1, at=(1.9, 1.75, 1.5), mirror="x"),
        P("corner_beam_back", "rounded_box", "#5B3D26", w=0.22, h=2.5, d=0.22, radius=0.03, segments=1, at=(1.9, 1.75, -1.5), mirror="x"),
        P("top_beam", "rounded_box", "#5B3D26", w=4.0, h=0.2, d=0.2, radius=0.03, segments=1, at=(0, 2.95, 1.5), mirror="z"),
        P("gable", "extrude", "#E9DCC3", color2="#F6EEDD", points=[(-1.9, 0), (1.9, 0), (0, 1.55)], depth=3.0, at=(0, 3.0, 0)),
        P("roof", "extrude", "#9C3B2B", color2="#C8553D", points=roof, depth=3.7, at=(0, 2.95, 0), jitter=0.05, crease=20),
        P("ridge", "cylinder", "#7A2C20", r=0.1, h=3.8, sides=s(8, 5), rotate=(90, 0, 0), at=(0, 4.86, 0)),
        P("chimney", "box", "#8B5E4A", color2="#A9745C", w=0.6, h=1.6, d=0.6, at=(1.1, 4.2, -0.6), jitter=0.05),
        P("chimney_cap", "rounded_box", "#6B4638", w=0.78, h=0.16, d=0.78, radius=0.03, segments=1, at=(1.1, 5.05, -0.6)),
        P("door", "rounded_box", "#7A4A28", color2="#9C6238", w=0.95, h=1.8, d=0.14, radius=0.04, segments=1, at=(0, 1.4, 1.52)),
        P("door_frame", "arch", "#5B3D26", w=1.25, h=2.0, thickness=0.14, depth=0.2, segments=s(10, 6), at=(0, 0.5, 1.52)),
        P("knob", "sphere", "#F2C94C", r=0.07, detail=1, at=(0.3, 1.35, 1.62)),
        P("step", "rounded_box", "#8D96A0", w=1.5, h=0.2, d=0.6, radius=0.04, segments=1, at=(0, 0.1, 1.95)),
        {"use": "window", "at": (1.25, 1.9, 1.52)},
        {"use": "window", "at": (-1.25, 1.9, 1.52)},
        {"use": "window", "at": (1.92, 1.9, 0), "rotate": (0, 90, 0)},
        {"use": "window", "at": (-1.92, 1.9, 0), "rotate": (0, -90, 0)},
    ]}

    L["tower"] = {"parts": [
        P("plinth", "lathe", "#6F7782", color2="#98A1AC", sides=s(16, 10), crease=20, jitter=0.05, profile=[(1.7, 0), (1.7, 0.4), (1.5, 0.6)]),
        P("shaft", "lathe", "#868F9A", color2="#B6BEC8", sides=s(16, 10), crease=20, jitter=0.06, at=(0, 0.6, 0),
          profile=[(1.5, 0), (1.35, 4.4)], mods=[{"subdivide": 1}, {"noise": {"amount": 0.03, "scale": 2.5, "seed": seed}}]),
        P("corbel", "lathe", "#6F7782", color2="#98A1AC", sides=s(16, 10), crease=20, at=(0, 5.0, 0),
          profile=[(1.35, 0), (1.7, 0.35), (1.7, 0.75), (1.45, 0.75), (1.45, 0.5)]),
        P("merlon", "rounded_box", "#868F9A", color2="#B6BEC8", w=0.42, h=0.5, d=0.26, radius=0.03, segments=1, at=(0, 6.0, 1.57),
          radial={"count": 10}, jitter=0.05),
        P("roof", "lathe", "#7A2C3A", color2="#B5475A", sides=s(16, 10), crease=20, jitter=0.05, at=(0, 5.5, 0),
          profile=[(1.3, 0), (1.34, 0.1), (0.5, 1.7), (0.06, 2.6)]),
        P("pole", "cylinder", "#3A3F47", r=0.03, h=0.9, sides=6, at=(0, 8.5, 0)),
        P("flag", "extrude", "#F2C94C", points=[(0, 0), (0.7, -0.17), (0, -0.36)], depth=0.03, at=(0.02, 8.92, 0)),
        P("window", "arch", "#2B2F35", w=0.5, h=0.9, thickness=0.2, depth=0.2, segments=s(8, 5), at=(0, 3.2, 1.36), radial={"count": 4, "start": 45}),
        P("door", "rounded_box", "#6B4226", color2="#8C5A36", w=0.9, h=1.5, d=0.2, radius=0.06, segments=2, at=(0, 0.95, 1.52)),
        P("door_arch", "arch", "#5F6772", w=1.2, h=1.75, thickness=0.16, depth=0.3, segments=s(10, 6), at=(0, 0.2, 1.5)),
    ]}

    L["well"] = {"parts": [
        P("ring", "lathe", "#7C8591", color2="#AAB3BE", sides=s(14, 9), crease=0, jitter=0.08,
          profile=[(1.25, 0), (1.3, 0.5), (1.25, 1.0), (0.95, 1.0), (0.95, 0.55)],
          mods=[{"subdivide": 1}, {"noise": {"amount": 0.05, "scale": 2.2, "seed": seed}}]),
        P("water", "cylinder", "#2D7DD2", color2="#7CC6FE", axis="radial", r=0.96, h=0.06, sides=s(14, 9), at=(0, 0.6, 0)),
        P("post", "rounded_box", "#6B4226", color2="#8C5A36", w=0.2, h=2.3, d=0.2, radius=0.03, segments=1, at=(1.1, 2.1, 0), mirror="x"),
        P("roof", "extrude", "#8E3B2B", color2="#C8553D", points=[(-1.7, 0), (1.7, 0), (0, 1.0)], depth=1.8, at=(0, 3.15, 0),
          jitter=0.05),
        P("axle", "cylinder", "#4A2E1F", r=0.07, h=2.5, sides=s(8, 5), rotate=(0, 0, 90), at=(0, 2.6, 0)),
        P("crank", "tube", "#3A3F47", path=[(1.25, 2.6, 0), (1.5, 2.6, 0), (1.5, 2.25, 0), (1.75, 2.25, 0)], radius=0.035, sides=6, smooth=0, cap="flat"),
        P("rope", "tube", "#C9A66B", path=[(0, 2.6, 0), (0, 1.55, 0)], radius=0.03, sides=6, cap="flat"),
        P("bucket", "lathe", "#7A4A28", color2="#9C6238", sides=s(12, 7), at=(0, 1.1, 0), profile=[(0.2, 0), (0.28, 0.45), (0.23, 0.45), (0.17, 0.08)]),
        P("bucket_band", "torus", "#40474F", r=0.26, tube=0.02, sides=s(12, 7), tube_sides=4, at=(0, 1.4, 0)),
    ]}

    L["fence"] = {"parts": [
        P("post", "lathe", "#7A5226", color2="#9C6E3C", sides=4, crease=0, rotate=(0, 45, 0), at=(-2.4, 0, 0),
          profile=[(0.17, 0), (0.17, 1.5), (0.02, 1.8)], repeat={"count": 4, "offset": (1.6, 0, 0)}, jitter=0.04),
        P("rail", "rounded_box", "#8A5E2E", color2="#A9773F", w=5.2, h=0.16, d=0.09, radius=0.02, segments=1, at=(0, 0.55, 0.12),
          repeat={"count": 2, "offset": (0, 0.6, 0)}),
        P("picket", "extrude", "#B98B4E", color2="#D4A866", points=[(-0.1, 0), (0.1, 0), (0.1, 1.2), (0, 1.38), (-0.1, 1.2)], depth=0.05,
          at=(-2.0, 0.08, 0.2), repeat={"count": 11, "offset": (0.4, 0, 0)}, jitter=0.04),
    ]}

    L["lamp_post"] = {"parts": [
        P("base", "lathe", "#2F343B", color2="#59626D", smooth=2, sides=s(14, 8),
          profile=[(0.55, 0), (0.55, 0.2), (0.3, 0.45), (0.22, 0.9), (0.26, 1.0), (0.16, 1.15)]),
        P("pole", "lathe", "#2F343B", color2="#59626D", sides=s(12, 7), at=(0, 1.15, 0), profile=[(0.14, 0), (0.1, 5.0), (0.16, 5.1), (0.1, 5.25)]),
        P("arm", "tube", "#2F343B", path=[(0, 6.1, 0), (0.25, 6.9, 0), (0.9, 7.2, 0), (1.5, 6.95, 0), (1.55, 6.55, 0)], radius=0.06, sides=s(8, 5)),
        P("curl", "tube", "#2F343B", path=[(0.05, 6.0, 0), (0.45, 6.2, 0), (0.6, 6.6, 0), (0.4, 6.75, 0), (0.3, 6.55, 0)], radius=0.035, sides=6),
        G("head", at=(1.55, 5.6, 0), parts=[
            P("cap", "lathe", "#2F343B", color2="#59626D", sides=s(12, 6), at=(0, 0.6, 0), profile=[(0.42, 0), (0.44, 0.06), (0.12, 0.34), (0.06, 0.45)]),
            P("glass", "lathe", "#FFD166", color2="#FFF3C4", sides=s(12, 6), material="Neon", shade=0, profile=[(0.2, 0), (0.36, 0.6)]),
            P("rib", "tube", "#2F343B", path=[(0.21, 0, 0), (0.38, 0.6, 0)], radius=0.025, sides=5, cap="flat", radial={"count": 6}),
            P("foot", "cylinder", "#2F343B", r=0.22, h=0.06, sides=s(12, 6), at=(0, -0.02, 0)),
        ]),
    ]}

    arrow = [(-0.9, -0.22), (0.55, -0.22), (0.95, 0), (0.55, 0.22), (-0.9, 0.22)]
    L["signpost"] = {"parts": [
        P("post", "cylinder", "#6B4226", color2="#8C5A36", r=0.11, h=3.2, sides=s(9, 6), bevel=0.02, at=(0, 1.6, 0),
          mods=[{"noise": {"amount": 0.012, "scale": 6}}]),
        P("cap", "sphere", "#5A3620", r=0.14, detail=s(2, 1), at=(0, 3.2, 0)),
        P("board_a", "extrude", "#C4944F", color2="#DDB06A", axis="x", points=arrow, depth=0.08, bevel=0.02, at=(0.25, 2.65, 0.13), rotate=(0, -12, 3)),
        P("board_b", "extrude", "#B98B4E", color2="#D4A866", axis="x", points=arrow, depth=0.08, bevel=0.02, at=(-0.2, 2.05, 0.13), rotate=(0, 190, -4)),
        P("nail", "sphere", "#3B3F45", r=0.035, detail=1, at=(0, 2.65, 0.2), repeat={"count": 2, "offset": (0, -0.6, 0)}),
        P("grass", "extrude", "#3F9B52", color2="#8ED081", points=[(-0.05, 0), (0.05, 0), (0, 0.5)], depth=0.02, at=(0.22, 0, 0),
          rotate=(0, 0, -14), radial={"count": 7, "vary": {"scale": 0.35, "angle": 25, "seed": seed}}),
    ]}

    # ---------------------------------------------------------------- fun
    L["rocket"] = {"parts": [
        P("body", "lathe", "#E9EEF3", color2="#FFFFFF", smooth=3, sides=s(22, 10), at=(0, 1.0, 0),
          profile=[(0.55, 0), (0.8, 0.5), (0.85, 1.6), (0.7, 2.6), (0.4, 3.3), (0, 3.7)]),
        P("nose", "lathe", "#D7263D", color2="#FF6B6B", smooth=3, sides=s(22, 10), at=(0, 3.62, 0), profile=[(0.705, 0), (0.42, 0.7), (0, 1.12)]),
        P("stripe", "torus", "#D7263D", r=0.83, tube=0.06, sides=s(22, 10), tube_sides=s(6, 4), at=(0, 1.9, 0), scale=(1, 2.2, 1)),
        P("fin", "extrude", "#D7263D", color2="#FF6B6B", depth=0.1, bevel=0.035, points=[(0, 0), (0.95, -0.9), (1.0, -0.1), (0.35, 1.2), (0, 1.3)],
          at=(0.68, 1.1, 0), radial={"count": 4}),
        P("window_ring", "torus", "#3A86C8", r=0.3, tube=0.07, sides=s(18, 8), tube_sides=s(8, 4), rotate=(90, 0, 0), at=(0, 2.85, 0.83)),
        P("window", "sphere", "#9BD4F5", color2="#E3F4FF", r=0.28, detail=s(2, 1), scale=(1, 1, 0.35), at=(0, 2.85, 0.8)),
        P("nozzle", "lathe", "#4A525C", color2="#8D99A6", sides=s(16, 8), at=(0, 0.55, 0), profile=[(0.6, 0), (0.42, 0.45), (0.3, 0.45), (0.45, 0.02)]),
        P("flame", "lathe", "#FF7B00", color2="#FFE14D", axis="y", power=1.0, smooth=3, sides=s(14, 8), at=(0, 0.6, 0), rotate=(180, 0, 0),
          material="Neon", shade=0, profile=[(0.0, 0), (0.42, 0.1), (0.38, 0.6), (0.16, 1.2), (0, 1.6)], mods=[{"twist": 60}]),
    ]}

    cloud = [{"type": "sphere", "at": (0, 0.9, 0), "r": 0.95}, {"type": "sphere", "at": (1.1, 0.75, 0.1), "r": 0.75},
             {"type": "sphere", "at": (-1.15, 0.7, 0.05), "r": 0.7}, {"type": "sphere", "at": (0.5, 1.35, -0.1), "r": 0.7},
             {"type": "sphere", "at": (-0.5, 1.25, 0.2), "r": 0.6}, {"type": "sphere", "at": (1.9, 0.6, 0), "r": 0.5},
             {"type": "sphere", "at": (-1.9, 0.55, 0), "r": 0.45}, {"type": "box", "at": (0, 0.05, 0), "size": (5, 0.6, 3), "subtract": True}]
    L["cloud"] = {"ground_shade": 0.2, "parts": [
        P("cloud", "blob", "#C9D6E8", color2="#FFFFFF", items=cloud, blend=0.35, resolution=res(34), shade=0.35, mods=[{"smooth": 3}]),
    ]}

    slime = [{"type": "ellipsoid", "at": (0, 0.75, 0), "r": (1.25, 0.95, 1.15)}, {"type": "ellipsoid", "at": (0, 0.2, 0), "r": (1.45, 0.4, 1.35)},
             {"type": "capsule", "a": (0.2, 1.5, 0), "b": (0.35, 1.95, 0.05), "r": 0.3, "r2": 0.1},
             {"type": "box", "at": (0, -0.3, 0), "size": (4, 0.6, 4), "subtract": True}]
    eye = G("eye", [
        P("white", "sphere", "#FFFFFF", r=0.26, detail=s(2, 1), scale=(1, 1.15, 0.6)),
        P("pupil", "sphere", "#16302B", r=0.14, detail=s(2, 1), scale=(1, 1.15, 0.6), at=(0.02, -0.02, 0.1)),
        P("glint", "sphere", "#FFFFFF", r=0.05, detail=1, at=(0.07, 0.07, 0.17)),
    ])
    L["slime"] = {"components": {"eye": eye}, "parts": [
        P("body", "blob", "#2FA84F", color2="#9BE89F", items=slime, blend=0.4, resolution=res(34), shade=0.3, mods=[{"smooth": 3}]),
        P("shine", "sphere", "#E6FFE8", r=0.16, detail=s(2, 1), scale=(1.5, 0.7, 0.3), at=(-0.52, 1.28, 0.6), rotate=(-40, -30, 20)),
        {"use": "eye", "at": (0.42, 0.85, 1.03), "rotate": (-6, 14, 0)},
        {"use": "eye", "at": (-0.42, 0.85, 1.03), "rotate": (-6, -14, 0)},
        P("mouth", "tube", "#16302B", path=[(-0.25, 0.5, 1.14), (0, 0.4, 1.2), (0.25, 0.5, 1.14)], radius=0.04, sides=6),
    ]}

    L["snowman"] = {"parts": [
        P("bottom", "sphere", "#E3ECF5", color2="#FFFFFF", r=1.1, detail=s(3, 2), at=(0, 1.0, 0), scale=(1, 0.92, 1),
          mods=[{"noise": {"amount": 0.03, "scale": 3, "seed": seed}}]),
        P("middle", "sphere", "#E3ECF5", color2="#FFFFFF", r=0.8, detail=s(3, 2), at=(0, 2.35, 0), mods=[{"noise": {"amount": 0.025, "scale": 3, "seed": seed + 1}}]),
        P("head", "sphere", "#E9F0F7", color2="#FFFFFF", r=0.58, detail=s(3, 2), at=(0, 3.4, 0)),
        P("carrot", "cone", "#F77F00", color2="#FFB347", r=0.1, h=0.6, sides=s(10, 6), rotate=(90, 0, 0), at=(0, 3.4, 0.82)),
        P("eye", "sphere", "#1E2126", r=0.07, detail=1, at=(0.2, 3.58, 0.5), mirror="x"),
        P("smile", "tube", "#1E2126", path=[(-0.2, 3.26, 0.52), (-0.1, 3.19, 0.56), (0, 3.17, 0.57), (0.1, 3.19, 0.56), (0.2, 3.26, 0.52)], radius=0.03, sides=6),
        P("button", "sphere", "#1E2126", r=0.08, detail=1, at=(0, 2.1, 0.78), repeat={"count": 3, "offset": (0, 0.28, 0.0)}),
        P("scarf", "torus", "#D7263D", color2="#FF6B6B", r=0.52, tube=0.15, sides=s(18, 9), tube_sides=s(8, 5), at=(0, 2.98, 0), scale=(1, 0.8, 1)),
        P("scarf_tail", "rounded_box", "#D7263D", color2="#B71C2C", w=0.3, h=0.9, d=0.1, radius=0.04, segments=1, at=(0.35, 2.55, 0.55), rotate=(8, 0, -10)),
        P("arm", "tube", "#5A3A22", path=[(0.7, 2.5, 0), (1.3, 2.9, 0.05), (1.9, 3.1, 0.1)], radius=[0.06, 0.05, 0.025], sides=6, mirror="x"),
        P("twig", "tube", "#5A3A22", path=[(1.45, 2.97, 0.06), (1.7, 3.3, 0.2)], radius=[0.035, 0.015], sides=5, mirror="x"),
        P("hat_brim", "cylinder", "#22262B", r=0.62, h=0.07, sides=s(18, 9), bevel=0.02, at=(0, 3.9, 0), rotate=(-6, 0, 4)),
        P("hat", "cylinder", "#22262B", color2="#3A4149", r=0.4, h=0.7, sides=s(18, 9), bevel=0.03, at=(0.02, 4.25, -0.03), rotate=(-6, 0, 4)),
        P("hat_band", "torus", "#D7263D", r=0.41, tube=0.04, sides=s(18, 9), tube_sides=4, at=(0.01, 4.0, -0.01), rotate=(-6, 0, 4), scale=(1, 2.2, 1)),
    ]}

    duck = [{"type": "ellipsoid", "at": (0, 0.75, 0), "r": (0.95, 0.72, 1.2)}, {"type": "sphere", "at": (0, 1.75, 0.6), "r": 0.6},
            {"type": "capsule", "a": (0, 0.95, -1.0), "b": (0, 1.45, -1.45), "r": 0.3, "r2": 0.08},
            {"type": "ellipsoid", "at": (0.85, 0.8, -0.1), "r": (0.22, 0.42, 0.7)}, {"type": "ellipsoid", "at": (-0.85, 0.8, -0.1), "r": (0.22, 0.42, 0.7)},
            {"type": "box", "at": (0, -0.25, 0), "size": (4, 0.6, 4), "subtract": True}]
    L["duck"] = {"parts": [
        P("body", "blob", "#F5B700", color2="#FFE66D", items=duck, blend=0.3, resolution=res(36), shade=0.3, mods=[{"smooth": 3}]),
        P("beak", "sphere", "#F77F00", color2="#FFA94D", r=0.3, detail=s(2, 1), scale=(1.0, 0.42, 1.2), at=(0, 1.66, 1.2)),
        P("eye", "sphere", "#1E2126", r=0.08, detail=s(2, 1), at=(0.3, 1.93, 1.03), mirror="x"),
        P("glint", "sphere", "#FFFFFF", r=0.028, detail=1, at=(0.32, 1.96, 1.1), mirror="x"),
    ]}


    # ---------------------------------------------------------------- vehicles (front is +Z; wheels are their own top-level parts)
    def wheel(name, x, z, r, w=0.42, rim="#C9D2DC"):
        return G(name, at=(x, r, z), parts=[
            P("tyre", "cylinder", "#1B1D21", color2="#2E3238", r=r, h=w, sides=s(18, 10), bevel=min(0.09, r * 0.25), rotate=(0, 0, 90)),
            P("rim", "cylinder", rim, r=r * 0.62, h=w + 0.04, sides=s(14, 8), bevel=0.02, rotate=(0, 0, 90)),
            P("hub", "sphere", "#8D99A6", r=r * 0.2, detail=1, scale=(1, 1, 1), at=(0.5 * w * (1 if x > 0 else -1), 0, 0)),
            P("spoke", "rounded_box", "#6B7480", w=0.04, h=r * 1.1, d=0.1, radius=0.015, segments=1,
              at=(0.5 * w * (1 if x > 0 else -1), 0, 0), radial={"count": 5, "axis": "x"}),
        ])

    def side(points, width, color, color2=None, bevel=0.2, smooth=2, **kw):
        """A car-body slice: a side outline [(z, y), ...] given width across X."""
        return dict(P(kw.pop("name", "body"), "extrude", color, color2=color2, points=[(-z, y) for z, y in points], depth=width,
                      bevel=bevel, smooth=smooth, rotate=(0, 90, 0)), **kw)

    def car(color, color2, length, width, wheel_r, body, cabin, glass="#1C2B3A", extra=None, wheel_w=0.42, track=None, axle=None):
        half = length / 2.0
        track = track if track is not None else width / 2.0 - wheel_w * 0.3
        axle = axle if axle is not None else half * 0.62
        zmin, zmax = min(z for z, _ in body), max(z for z, _ in body)
        parts = [
            side(body, width, color, color2, name="body"),
            side(cabin, width * 0.86, glass, "#3E5F7D", bevel=0.14, name="glass", shade=0.1),
            side([(z, y + 0.03) for z, y in cabin[1:-1]] + [(cabin[-2][0], cabin[-2][1] - 0.02), (cabin[1][0], cabin[1][1] - 0.02)],
                 width * 0.9, color, color2, bevel=0.06, smooth=0, name="roof"),
            P("pillar", "rounded_box", color, w=0.08, h=max(y for _, y in cabin) - cabin[0][1], d=0.12, radius=0.03, segments=1,
              at=(width * 0.43, (max(y for _, y in cabin) + cabin[0][1]) / 2.0, (cabin[1][0] + cabin[2][0]) / 2.0), mirror="x"),
            P("bumper_front", "rounded_box", "#2B2F35", color2="#4A525C", w=width * 0.96, h=0.2, d=0.28, radius=0.07, segments=2,
              at=(0, wheel_r * 0.95, zmax - 0.02)),
            P("bumper_rear", "rounded_box", "#2B2F35", color2="#4A525C", w=width * 0.96, h=0.2, d=0.28, radius=0.07, segments=2,
              at=(0, wheel_r * 0.95, zmin + 0.02)),
            P("headlight", "sphere", "#FFF3C4", r=0.17, detail=s(2, 1), scale=(1.3, 0.75, 0.5), at=(width * 0.32, wheel_r * 1.55, zmax - 0.1),
              mirror="x", material="Neon", shade=0),
            P("taillight", "rounded_box", "#E0252F", w=0.34, h=0.14, d=0.1, radius=0.04, segments=1, at=(width * 0.32, wheel_r * 1.75, zmin + 0.04),
              mirror="x", material="Neon", shade=0),
            P("grille", "rounded_box", "#1B1D21", w=width * 0.42, h=0.16, d=0.08, radius=0.04, segments=1, at=(0, wheel_r * 1.5, zmax - 0.02)),
            P("mirror", "sphere", color, r=0.11, detail=1, scale=(1.3, 0.8, 0.8), at=(width * 0.52, cabin[0][1] + 0.12, cabin[-1][0] - 0.25), mirror="x"),
            P("handle", "rounded_box", "#C9D2DC", w=0.03, h=0.05, d=0.2, radius=0.01, segments=1,
              at=(width * 0.505, cabin[0][1] - 0.12, (cabin[1][0] + cabin[2][0]) / 2.0), mirror="x"),
            P("arch", "torus", "#1B1D21", r=wheel_r * 1.12, tube=0.06, sides=s(16, 8), tube_sides=4, rotate=(0, 0, 90),
              at=(width * 0.47, wheel_r, axle), mirror="x"),
            P("arch_rear", "torus", "#1B1D21", r=wheel_r * 1.12, tube=0.06, sides=s(16, 8), tube_sides=4, rotate=(0, 0, 90),
              at=(width * 0.47, wheel_r, -axle), mirror="x"),
            wheel("wheel_front_left", -track, axle, wheel_r, wheel_w), wheel("wheel_front_right", track, axle, wheel_r, wheel_w),
            wheel("wheel_rear_left", -track, -axle, wheel_r, wheel_w), wheel("wheel_rear_right", track, -axle, wheel_r, wheel_w),
        ]
        return {"parts": parts + (extra or [])}

    L["sports_car"] = car("#C1121F", "#F0434F", 4.8, 2.2, 0.48,
                          body=[(-2.3, 0.32), (-2.4, 0.7), (-2.25, 1.0), (-1.4, 1.08), (0.5, 1.0), (1.7, 0.82), (2.35, 0.62), (2.4, 0.35), (1.6, 0.28), (-1.6, 0.28)],
                          cabin=[(-1.5, 1.02), (-0.95, 1.52), (-0.05, 1.54), (0.85, 1.0)],
                          extra=[P("spoiler", "rounded_box", "#1B1D21", w=2.1, h=0.06, d=0.42, radius=0.02, segments=1, at=(0, 1.42, -2.15), rotate=(-8, 0, 0)),
                                 P("spoiler_leg", "rounded_box", "#1B1D21", w=0.08, h=0.36, d=0.2, radius=0.02, segments=1, at=(0.7, 1.22, -2.1), mirror="x"),
                                 P("stripe", "rounded_box", "#FFFFFF", w=0.3, h=0.02, d=1.6, radius=0.008, segments=1, at=(0, 1.0, 1.25), rotate=(6.5, 0, 0)),
                                 P("exhaust", "cylinder", "#8D99A6", r=0.07, h=0.2, sides=8, rotate=(90, 0, 0), at=(0.45, 0.4, -2.38), mirror="x")])
    L["police_car"] = car("#F4F6F8", "#FFFFFF", 4.9, 2.2, 0.46,
                          body=[(-2.35, 0.34), (-2.45, 0.8), (-2.3, 1.12), (-1.5, 1.16), (1.0, 1.12), (2.2, 1.0), (2.45, 0.7), (2.4, 0.36), (1.6, 0.3), (-1.6, 0.3)],
                          cabin=[(-1.6, 1.12), (-1.15, 1.72), (0.35, 1.72), (1.0, 1.1)],
                          extra=[P("door_band", "rounded_box", "#1B2A49", w=2.24, h=0.5, d=1.9, radius=0.03, segments=1, at=(0, 0.82, -0.3)),
                                 P("lightbar", "rounded_box", "#2B2F35", w=1.3, h=0.1, d=0.36, radius=0.03, segments=1, at=(0, 1.82, -0.4)),
                                 P("light_red", "rounded_box", "#E0252F", w=0.55, h=0.17, d=0.3, radius=0.05, segments=2, at=(-0.33, 1.93, -0.4), material="Neon", shade=0),
                                 P("light_blue", "rounded_box", "#1C7ED6", w=0.55, h=0.17, d=0.3, radius=0.05, segments=2, at=(0.33, 1.93, -0.4), material="Neon", shade=0),
                                 P("antenna", "cylinder", "#1B1D21", r=0.015, h=0.7, sides=5, at=(0.6, 2.05, -1.2), rotate=(-12, 0, 0))])
    L["pickup_truck"] = car("#1D6FB8", "#4C9BE0", 5.6, 2.4, 0.58, wheel_w=0.5,
                            body=[(-2.75, 0.5), (-2.8, 1.5), (-0.5, 1.5), (-0.4, 1.55), (1.5, 1.5), (2.6, 1.35), (2.8, 1.0), (2.75, 0.5), (1.9, 0.44), (-1.9, 0.44)],
                            cabin=[(-0.5, 1.5), (-0.3, 2.2), (0.9, 2.2), (1.45, 1.5)],
                            extra=[P("bed", "rounded_box", "#12283D", w=2.0, h=0.5, d=2.0, radius=0.04, segments=1, at=(0, 1.32, -1.65)),
                                   P("bed_rail", "rounded_box", "#1D6FB8", w=0.16, h=0.16, d=2.2, radius=0.04, segments=1, at=(1.12, 1.6, -1.65), mirror="x"),
                                   P("tailgate", "rounded_box", "#1D6FB8", w=2.4, h=0.2, d=0.14, radius=0.04, segments=1, at=(0, 1.58, -2.76)),
                                   P("roll_bar", "tube", "#2B2F35", path=[(-1.0, 1.5, -0.75), (-0.95, 2.25, -0.75), (0.95, 2.25, -0.75), (1.0, 1.5, -0.75)], radius=0.06, sides=8, smooth=3),
                                   P("crate", "rounded_box", "#A8783F", color2="#C4944F", w=0.8, h=0.6, d=0.8, radius=0.04, segments=1, at=(-0.4, 1.86, -1.8), rotate=(0, 12, 0)),
                                   P("step", "rounded_box", "#2B2F35", w=0.2, h=0.07, d=1.5, radius=0.02, segments=1, at=(1.2, 0.5, 0.2), mirror="x")])
    L["monster_truck"] = car("#6A1B9A", "#AB47BC", 5.0, 2.6, 1.05, wheel_w=0.95, track=1.55, axle=1.75,
                             body=[(-2.4, 1.75), (-2.45, 2.55), (-0.4, 2.55), (1.4, 2.5), (2.3, 2.35), (2.45, 2.0), (2.4, 1.75), (1.4, 1.65), (-1.4, 1.65)],
                             cabin=[(-0.5, 2.52), (-0.3, 3.15), (0.8, 3.15), (1.35, 2.5)],
                             extra=[P("axle", "cylinder", "#2B2F35", r=0.1, h=3.1, sides=8, rotate=(0, 0, 90), at=(0, 1.05, 1.75), repeat={"count": 2, "offset": (0, 0, -3.5)}),
                                    P("spring", "torus", "#F2C94C", r=0.16, tube=0.04, sides=10, tube_sides=4, at=(0.85, 1.2, 1.75), mirror="x", repeat={"count": 4, "offset": (0, 0.13, 0)}),
                                    P("spring_rear", "torus", "#F2C94C", r=0.16, tube=0.04, sides=10, tube_sides=4, at=(0.85, 1.2, -1.75), mirror="x", repeat={"count": 4, "offset": (0, 0.13, 0)}),
                                    P("flame", "extrude", "#FFB300", points=[(0, 0), (0.9, 0.12), (0.4, 0.2), (1.2, 0.42), (0.3, 0.42), (0.6, 0.6), (0, 0.5)], depth=0.03,
                                      rotate=(0, 90, 0), at=(1.31, 1.95, 1.9), mirror="x")])

    L["bus"] = {"parts": [
        P("body", "rounded_box", "#F2B705", color2="#FFD84D", w=2.6, h=2.5, d=8.0, radius=0.3, segments=3, at=(0, 1.95, 0)),
        P("window_band", "rounded_box", "#1C2B3A", color2="#3E5F7D", w=2.64, h=0.85, d=7.0, radius=0.06, segments=1, at=(0, 2.35, -0.2), shade=0.1),
        P("window_post", "rounded_box", "#F2B705", w=2.68, h=0.9, d=0.14, radius=0.03, segments=1, at=(0, 2.35, -3.0), repeat={"count": 7, "offset": (0, 0, 1.0)}),
        P("windshield", "rounded_box", "#1C2B3A", color2="#3E5F7D", w=2.3, h=1.0, d=0.1, radius=0.08, segments=2, at=(0, 2.3, 3.98)),
        P("stripe", "rounded_box", "#1B1D21", w=2.66, h=0.14, d=7.8, radius=0.03, segments=1, at=(0, 1.45, 0)),
        P("bumper", "rounded_box", "#2B2F35", w=2.7, h=0.3, d=0.3, radius=0.08, segments=2, at=(0, 0.75, 4.0), mirror="z"),
        P("headlight", "sphere", "#FFF3C4", r=0.2, detail=s(2, 1), scale=(1, 1, 0.4), at=(0.9, 1.15, 4.0), mirror="x", material="Neon", shade=0),
        P("taillight", "rounded_box", "#E0252F", w=0.3, h=0.3, d=0.08, radius=0.05, segments=1, at=(0.95, 1.2, -4.0), mirror="x", material="Neon", shade=0),
        P("door", "rounded_box", "#C99A04", w=0.06, h=1.9, d=0.95, radius=0.03, segments=1, at=(1.3, 1.7, 2.7)),
        P("sign", "rounded_box", "#1B1D21", w=1.5, h=0.3, d=0.1, radius=0.04, segments=1, at=(0, 2.98, 3.96)),
        P("vent", "rounded_box", "#C99A04", w=0.9, h=0.12, d=0.9, radius=0.04, segments=1, at=(0, 3.24, -1.5), repeat={"count": 2, "offset": (0, 0, 2.5)}),
        P("mirror", "tube", "#2B2F35", path=[(1.3, 2.6, 3.7), (1.65, 2.6, 3.9), (1.65, 2.3, 3.9)], radius=0.035, sides=6, mirror="x"),
        wheel("wheel_front_left", -1.2, 2.6, 0.55, 0.45), wheel("wheel_front_right", 1.2, 2.6, 0.55, 0.45),
        wheel("wheel_rear_left", -1.2, -2.5, 0.55, 0.45), wheel("wheel_rear_right", 1.2, -2.5, 0.55, 0.45),
    ]}

    L["formula_racer"] = {"parts": [
        P("tub", "lathe", "#C1121F", color2="#F0434F", smooth=3, sides=s(14, 8), rotate=(90, 0, 0), at=(0, 0.55, -2.0), scale=(1.0, 0.72, 1.0),
          profile=[(0.3, 0), (0.62, 0.5), (0.66, 2.0), (0.42, 3.4), (0.16, 4.6), (0.0, 4.9)]),
        P("sidepod", "rounded_box", "#A50E1A", color2="#D7263D", w=0.6, h=0.42, d=1.9, radius=0.14, segments=2, at=(0.8, 0.5, -0.6), mirror="x"),
        P("cockpit", "sphere", "#1B1D21", r=0.34, detail=s(2, 1), scale=(1, 0.6, 1.7), at=(0, 0.92, -0.1)),
        P("helmet", "sphere", "#F2C94C", r=0.2, detail=s(2, 1), at=(0, 1.08, -0.25)),
        P("halo", "tube", "#1B1D21", path=[(-0.36, 0.95, -0.7), (-0.34, 1.25, 0.0), (0, 1.25, 0.55), (0.34, 1.25, 0.0), (0.36, 0.95, -0.7)], radius=0.04, sides=6),
        P("airbox", "lathe", "#1B1D21", sides=s(10, 6), smooth=2, at=(0, 0.95, -0.85), profile=[(0.24, 0), (0.2, 0.3), (0.1, 0.5)]),
        P("front_wing", "rounded_box", "#1B1D21", w=2.5, h=0.06, d=0.5, radius=0.02, segments=1, at=(0, 0.2, 2.75)),
        P("front_plate", "rounded_box", "#C1121F", w=0.05, h=0.3, d=0.6, radius=0.02, segments=1, at=(1.25, 0.3, 2.75), mirror="x"),
        P("rear_wing", "rounded_box", "#1B1D21", w=1.7, h=0.07, d=0.5, radius=0.02, segments=1, at=(0, 1.25, -2.3), rotate=(-10, 0, 0)),
        P("rear_wing_low", "rounded_box", "#1B1D21", w=1.7, h=0.05, d=0.35, radius=0.02, segments=1, at=(0, 0.95, -2.3)),
        P("rear_plate", "rounded_box", "#C1121F", w=0.05, h=0.7, d=0.6, radius=0.02, segments=1, at=(0.86, 1.05, -2.3), mirror="x"),
        P("arm_front", "tube", "#2B2F35", path=[(0.3, 0.5, 1.7), (1.05, 0.48, 1.7)], radius=0.03, sides=5, cap="flat", mirror="x", repeat={"count": 2, "offset": (0, 0.12, 0.2)}),
        P("arm_rear", "tube", "#2B2F35", path=[(0.5, 0.5, -1.7), (1.05, 0.5, -1.7)], radius=0.035, sides=5, cap="flat", mirror="x", repeat={"count": 2, "offset": (0, 0.12, 0.2)}),
        wheel("wheel_front_left", -1.2, 1.75, 0.5, 0.5, rim="#F2C94C"), wheel("wheel_front_right", 1.2, 1.75, 0.5, 0.5, rim="#F2C94C"),
        wheel("wheel_rear_left", -1.2, -1.7, 0.55, 0.62, rim="#F2C94C"), wheel("wheel_rear_right", 1.2, -1.7, 0.55, 0.62, rim="#F2C94C"),
    ]}

    L["tank"] = {"parts": [
        P("hull", "extrude", "#4B5D3A", color2="#6E8554", points=[(-3.0, 0.7), (-2.6, 1.45), (2.2, 1.45), (3.1, 1.0), (2.6, 0.55), (-2.6, 0.55)], depth=2.6, bevel=0.12,
          rotate=(0, -90, 0)),
        P("track", "extrude", "#22262B", color2="#3A4149", points=[(-3.1, 0.35), (-3.3, 0.75), (-2.9, 1.1), (2.9, 1.1), (3.3, 0.75), (3.1, 0.35), (2.6, 0.0), (-2.6, 0.0)],
          depth=0.7, bevel=0.08, smooth=2, rotate=(0, -90, 0), at=(1.55, 0, 0), mirror="x"),
        P("road_wheel", "cylinder", "#3A4149", color2="#59626D", r=0.36, h=0.74, sides=s(12, 8), bevel=0.04, rotate=(0, 0, 90), at=(1.55, 0.42, -2.2), mirror="x",
          repeat={"count": 5, "offset": (0, 0, 1.1)}),
        P("fender", "rounded_box", "#4B5D3A", w=0.85, h=0.08, d=6.0, radius=0.03, segments=1, at=(1.55, 1.18, 0), mirror="x"),
        P("turret", "lathe", "#55693F", color2="#7C9460", smooth=2, sides=s(16, 9), at=(0, 1.45, -0.2), profile=[(1.3, 0), (1.25, 0.45), (0.95, 0.8), (0, 0.85)]),
        P("mantlet", "rounded_box", "#3F4F30", w=0.8, h=0.6, d=0.5, radius=0.12, segments=2, at=(0, 1.85, 1.0)),
        P("barrel", "cylinder", "#3F4F30", color2="#55693F", r=0.13, h=3.4, sides=s(12, 7), rotate=(90, 0, 0), at=(0, 1.85, 2.8)),
        P("muzzle", "cylinder", "#2E3A23", r=0.19, h=0.45, sides=s(12, 7), bevel=0.04, rotate=(90, 0, 0), at=(0, 1.85, 4.4)),
        P("hatch", "cylinder", "#3F4F30", r=0.38, h=0.12, sides=s(12, 7), bevel=0.03, at=(0.35, 2.33, -0.5)),
        P("antenna", "cylinder", "#1B1D21", r=0.02, h=1.6, sides=5, at=(-0.8, 3.0, -0.9)),
        P("fuel", "cylinder", "#3F4F30", r=0.22, h=1.0, sides=s(10, 6), bevel=0.04, rotate=(0, 0, 90), at=(0.6, 1.62, -2.75), mirror="x"),
        P("star", "star", "#F4F6F8", r=0.3, r_inner=0.12, depth=0.04, rotate=(0, 90, 0), at=(1.3, 1.0, 0.2), mirror="x"),
    ]}

    heli = [{"type": "ellipsoid", "at": (0, 1.9, 0.4), "r": (1.15, 1.2, 1.9)}, {"type": "capsule", "a": (0, 2.1, -0.8), "b": (0, 2.45, -4.6), "r": 0.6, "r2": 0.16}]
    L["helicopter"] = {"parts": [
        P("body", "blob", "#D7263D", color2="#FF6B6B", items=heli, blend=0.5, resolution=res(34), mods=[{"smooth": 3}]),
        P("canopy", "sphere", "#1C2B3A", color2="#4C7AA3", r=1.0, detail=s(3, 2), scale=(1.0, 0.95, 1.2), at=(0, 1.95, 1.25), shade=0.1),
        P("stripe", "torus", "#F4F6F8", r=1.12, tube=0.06, sides=s(20, 10), tube_sides=4, rotate=(90, 0, 0), at=(0, 1.9, -0.2), scale=(1, 1, 1)),
        P("mast", "cylinder", "#2B2F35", r=0.1, h=0.6, sides=8, at=(0, 3.3, 0.2)),
        P("rotor_hub", "sphere", "#3A4149", r=0.2, detail=1, at=(0, 3.62, 0.2)),
        G("rotor", at=(0, 3.62, 0.2), parts=[P("blade", "rounded_box", "#22262B", color2="#59626D", axis="z", w=0.34, h=0.05, d=3.9, radius=0.02, segments=1,
                                               at=(0, 0, 2.1), rotate=(0, 0, 6), radial={"count": 4})]),
        P("tail_fin", "extrude", "#B71C2C", points=[(0, 0), (0.9, 0), (0.5, 1.3), (0.1, 1.3)], depth=0.1, bevel=0.03, rotate=(0, 90, 0), at=(0, 2.4, -4.2)),
        P("tail_wing", "rounded_box", "#B71C2C", w=1.5, h=0.06, d=0.45, radius=0.02, segments=1, at=(0, 2.5, -4.0)),
        G("tail_rotor", at=(0.22, 3.2, -4.55), parts=[P("tail_blade", "rounded_box", "#22262B", w=0.04, h=0.9, d=0.16, radius=0.015, segments=1, at=(0, 0.45, 0),
                                                        radial={"count": 3, "axis": "x"})]),
        P("skid", "tube", "#2B2F35", path=[(0.95, 0.25, 2.0), (0.95, 0.08, 1.5), (0.95, 0.08, -1.2), (0.95, 0.2, -1.6)], radius=0.07, sides=7, mirror="x"),
        P("skid_leg", "tube", "#2B2F35", path=[(0.55, 1.0, 1.0), (0.95, 0.1, 1.0)], radius=0.05, sides=6, cap="flat", mirror="x", repeat={"count": 2, "offset": (0, 0, -1.6)}),
        P("light", "sphere", "#FFF3C4", r=0.14, detail=1, at=(0, 0.95, 2.05), material="Neon", shade=0),
    ]}

    L["airplane"] = {"parts": [
        P("fuselage", "lathe", "#F4F6F8", color2="#FFFFFF", smooth=3, sides=s(18, 10), rotate=(90, 0, 0), at=(0, 1.8, -3.6),
          profile=[(0.0, 0), (0.25, 0.5), (0.62, 2.2), (0.85, 4.4), (0.8, 6.0), (0.5, 7.0), (0.0, 7.4)]),
        P("stripe", "lathe", "#1D6FB8", smooth=3, sides=s(18, 10), rotate=(90, 0, 0), at=(0, 1.72, -3.55), scale=(1.03, 0.4, 1.0),
          profile=[(0.0, 0), (0.25, 0.5), (0.62, 2.2), (0.85, 4.4), (0.8, 6.0), (0.5, 7.0), (0.0, 7.3)]),
        P("cockpit", "sphere", "#1C2B3A", color2="#4C7AA3", r=0.62, detail=s(2, 1), scale=(0.95, 0.75, 1.5), at=(0, 2.35, 1.5), shade=0.1),
        P("wing", "extrude", "#E3E8EE", color2="#FFFFFF", axis="x", points=[(0, -0.9), (4.6, -0.35), (4.75, 0.2), (4.4, 0.5), (0, 0.9)], depth=0.16, bevel=0.06,
          rotate=(90, 0, 0), at=(0.5, 1.55, 0.5), mirror="x"),
        P("wing_tip", "rounded_box", "#1D6FB8", w=0.12, h=0.4, d=0.8, radius=0.04, segments=1, at=(5.15, 1.7, 0.4), mirror="x"),
        P("tail_wing", "extrude", "#E3E8EE", points=[(0, -0.45), (1.7, -0.2), (1.75, 0.15), (0, 0.5)], depth=0.1, bevel=0.035, rotate=(90, 0, 0), at=(0.15, 2.0, -3.1), mirror="x"),
        P("tail_fin", "extrude", "#1D6FB8", color2="#4C9BE0", points=[(0, 0), (1.5, 0), (0.55, 1.6), (0.15, 1.6)], depth=0.12, bevel=0.04, rotate=(0, 90, 0), at=(0, 2.0, -2.6)),
        P("engine", "lathe", "#C9D2DC", color2="#F4F6F8", smooth=2, sides=s(12, 7), rotate=(90, 0, 0), at=(2.0, 1.25, -0.1), mirror="x",
          profile=[(0.16, 0), (0.3, 0.3), (0.32, 1.1), (0.24, 1.3), (0.2, 1.1)]),
        G("propeller", at=(0, 1.8, 3.85), parts=[
            P("spinner", "cone", "#D7263D", r=0.22, h=0.4, sides=s(10, 6), rotate=(90, 0, 0)),
            P("prop_blade", "rounded_box", "#22262B", w=0.2, h=1.5, d=0.05, radius=0.02, segments=1, at=(0, 0.75, 0), rotate=(0, 14, 0), radial={"count": 3, "axis": "z"})]),
        P("window", "rounded_box", "#1C2B3A", w=1.72, h=0.26, d=0.32, radius=0.08, segments=2, at=(0, 2.02, -1.9), repeat={"count": 5, "offset": (0, 0, 0.55)}),
        P("gear_leg", "cylinder", "#2B2F35", r=0.05, h=0.9, sides=6, at=(1.3, 0.85, 0.3), mirror="x"),
        P("gear_wheel", "cylinder", "#1B1D21", r=0.3, h=0.2, sides=s(12, 8), bevel=0.05, rotate=(0, 0, 90), at=(1.3, 0.3, 0.3), mirror="x"),
        P("nose_leg", "cylinder", "#2B2F35", r=0.05, h=0.9, sides=6, at=(0, 0.75, 2.6)),
        P("nose_wheel", "cylinder", "#1B1D21", r=0.24, h=0.18, sides=s(12, 8), bevel=0.05, rotate=(0, 0, 90), at=(0, 0.24, 2.6)),
    ]}

    boat = [{"type": "ellipsoid", "at": (0, 0.7, 0.3), "r": (1.35, 1.0, 3.2)}, {"type": "capsule", "a": (0, 0.9, 2.2), "b": (0, 1.3, 3.9), "r": 0.6, "r2": 0.12},
            {"type": "box", "at": (0, 2.55, 0), "size": (5, 2.5, 10), "subtract": True}, {"type": "box", "at": (0, 1.15, -0.9), "size": (1.3, 0.9, 2.3), "round": 0.2, "subtract": True}]
    L["speedboat"] = {"parts": [
        P("hull", "blob", "#F4F6F8", color2="#FFFFFF", items=boat, blend=0.3, resolution=res(40), mods=[{"smooth": 2}]),
        P("stripe", "tube", "#D7263D", path=[(1.2, 1.12, -2.6), (1.3, 1.1, 0), (0.95, 1.18, 2.4), (0.12, 1.3, 3.75)], radius=0.08, sides=6, mirror="x"),
        P("floor", "rounded_box", "#8C5A36", color2="#A9744A", w=1.25, h=0.1, d=2.25, radius=0.04, segments=1, at=(0, 0.74, -0.9)),
        P("seat", "rounded_box", "#D7263D", color2="#FF6B6B", w=0.5, h=0.4, d=0.5, radius=0.12, segments=2, at=(0.32, 0.98, -0.5), mirror="x"),
        P("seat_back", "rounded_box", "#D7263D", color2="#FF6B6B", w=0.5, h=0.65, d=0.16, radius=0.07, segments=2, at=(0.32, 1.3, -0.8), mirror="x"),
        P("bench", "rounded_box", "#D7263D", w=1.15, h=0.4, d=0.45, radius=0.12, segments=2, at=(0, 0.98, -1.75)),
        P("windshield", "extrude", "#1C2B3A", color2="#4C7AA3", points=[(-0.95, 0), (0.95, 0), (0.75, 0.6), (-0.75, 0.6)], depth=0.06, bevel=0.02, rotate=(-28, 0, 0), at=(0, 1.2, 0.55), shade=0.1),
        P("wheel", "torus", "#1B1D21", r=0.17, tube=0.035, sides=12, tube_sides=5, rotate=(60, 0, 0), at=(0.4, 1.2, 0.25)),
        P("motor", "rounded_box", "#22262B", color2="#4A525C", w=0.5, h=0.75, d=0.5, radius=0.12, segments=2, at=(0, 1.2, -3.05)),
        P("motor_leg", "rounded_box", "#3A4149", w=0.16, h=1.1, d=0.2, radius=0.04, segments=1, at=(0, 0.35, -3.15)),
        P("rail", "tube", "#C9D2DC", path=[(0.9, 1.25, 1.0), (0.85, 1.5, 1.6), (0.55, 1.55, 2.6), (0, 1.6, 3.2)], radius=0.035, sides=6, mirror="x"),
        P("light", "sphere", "#FFF3C4", r=0.09, detail=1, at=(0, 1.45, 3.75), material="Neon", shade=0),
    ]}

    L["steam_train"] = {"parts": [
        P("frame", "rounded_box", "#22262B", w=1.9, h=0.3, d=6.2, radius=0.06, segments=1, at=(0, 0.95, 0)),
        P("boiler", "cylinder", "#1E6B3A", color2="#3FA463", r=0.85, h=3.6, sides=s(18, 10), bevel=0.06, rotate=(90, 0, 0), at=(0, 1.95, 1.0)),
        P("band", "torus", "#F2C94C", r=0.86, tube=0.04, sides=s(18, 10), tube_sides=4, rotate=(90, 0, 0), at=(0, 1.95, 0.0), repeat={"count": 3, "offset": (0, 0, 1.0)}),
        P("smokebox", "cylinder", "#22262B", color2="#3A4149", r=0.88, h=0.5, sides=s(18, 10), bevel=0.06, rotate=(90, 0, 0), at=(0, 1.95, 2.95)),
        P("lamp", "sphere", "#FFF3C4", r=0.2, detail=s(2, 1), at=(0, 1.95, 3.2), scale=(1, 1, 0.6), material="Neon", shade=0),
        P("chimney", "lathe", "#22262B", color2="#3A4149", sides=s(12, 7), at=(0, 2.7, 2.6), profile=[(0.22, 0), (0.2, 0.6), (0.36, 0.95), (0.3, 0.95), (0.16, 0.6)]),
        P("dome", "lathe", "#F2C94C", color2="#FFE680", smooth=2, sides=s(12, 7), at=(0, 2.75, 1.2), profile=[(0.3, 0), (0.3, 0.2), (0.2, 0.42), (0, 0.48)]),
        P("cab", "rounded_box", "#1E6B3A", color2="#3FA463", w=1.9, h=1.9, d=1.5, radius=0.08, segments=2, at=(0, 2.05, -1.9)),
        P("cab_window", "rounded_box", "#1C2B3A", w=1.94, h=0.6, d=0.7, radius=0.06, segments=1, at=(0, 2.45, -1.9)),
        P("cab_roof", "rounded_box", "#22262B", w=2.2, h=0.16, d=1.9, radius=0.07, segments=2, at=(0, 3.08, -1.9)),
        P("tender", "rounded_box", "#1E6B3A", w=1.8, h=0.9, d=1.0, radius=0.06, segments=1, at=(0, 1.55, -2.95)),
        P("coal", "sphere", "#1B1D21", r=0.5, detail=2, scale=(1.5, 0.5, 0.85), at=(0, 2.0, -2.95), crease=0, mods=[{"noise": {"amount": 0.12, "scale": 3}}]),
        P("cowcatcher", "wedge", "#D7263D", w=1.8, h=0.6, d=0.9, at=(0, 0.75, 3.5), rotate=(0, 0, 0)),
        P("drive_wheel", "cylinder", "#D7263D", color2="#FF6B6B", r=0.6, h=0.2, sides=s(16, 10), bevel=0.04, rotate=(0, 0, 90), at=(1.0, 0.6, -1.6), mirror="x",
          repeat={"count": 3, "offset": (0, 0, 1.3)}),
        P("small_wheel", "cylinder", "#D7263D", r=0.36, h=0.2, sides=s(12, 8), bevel=0.04, rotate=(0, 0, 90), at=(1.0, 0.36, 2.3), mirror="x"),
        P("rod", "rounded_box", "#C9D2DC", w=0.06, h=0.1, d=2.8, radius=0.02, segments=1, at=(1.14, 0.5, -0.3), mirror="x"),
        P("piston", "cylinder", "#3A4149", r=0.2, h=0.8, sides=s(10, 6), bevel=0.03, rotate=(90, 0, 0), at=(1.05, 0.75, 2.2), mirror="x"),
        P("buffer", "cylinder", "#C9D2DC", r=0.14, h=0.25, sides=8, rotate=(90, 0, 0), at=(0.6, 1.0, -3.55), mirror="x"),
    ]}

    L["tractor"] = {"parts": [
        P("hood", "rounded_box", "#2E8B3A", color2="#5CB85C", w=1.2, h=1.0, d=2.2, radius=0.14, segments=2, at=(0, 1.7, 1.3)),
        P("grille", "rounded_box", "#1B1D21", w=0.9, h=0.7, d=0.08, radius=0.04, segments=1, at=(0, 1.7, 2.4)),
        P("chassis", "rounded_box", "#22262B", w=1.0, h=0.5, d=4.0, radius=0.08, segments=1, at=(0, 1.0, 0.4)),
        P("seat_base", "rounded_box", "#2E8B3A", w=1.6, h=0.7, d=1.5, radius=0.1, segments=2, at=(0, 1.55, -0.9)),
        P("seat", "rounded_box", "#1B1D21", w=0.7, h=0.2, d=0.7, radius=0.08, segments=2, at=(0, 2.0, -0.9)),
        P("seat_back", "rounded_box", "#1B1D21", w=0.7, h=0.7, d=0.16, radius=0.07, segments=2, at=(0, 2.35, -1.25)),
        P("cab_frame", "tube", "#22262B", path=[(0.75, 1.9, 0.1), (0.75, 3.3, 0.0), (0.75, 3.3, -1.6), (0.75, 1.9, -1.6)], radius=0.06, sides=6, smooth=0, mirror="x"),
        P("cab_roof", "rounded_box", "#2E8B3A", color2="#5CB85C", w=1.9, h=0.14, d=2.0, radius=0.06, segments=2, at=(0, 3.38, -0.8)),
        P("steering", "torus", "#1B1D21", r=0.24, tube=0.04, sides=12, tube_sides=5, rotate=(55, 0, 0), at=(0, 2.35, -0.1)),
        P("column", "cylinder", "#22262B", r=0.04, h=0.7, sides=6, rotate=(-35, 0, 0), at=(0, 2.1, 0.08)),
        P("exhaust", "lathe", "#3A4149", sides=8, at=(0.4, 2.2, 1.6), profile=[(0.07, 0), (0.07, 1.1), (0.11, 1.15), (0.11, 1.35), (0.07, 1.35)]),
        P("headlight", "sphere", "#FFF3C4", r=0.14, detail=1, at=(0.45, 2.05, 2.42), mirror="x", material="Neon", shade=0),
        P("fender", "extrude", "#2E8B3A", points=[(-1.2, 0), (-1.05, 0.7), (-0.4, 1.15), (0.4, 1.15), (1.05, 0.7), (1.2, 0), (0.95, 0), (0.8, 0.6), (0.3, 0.92), (-0.3, 0.92), (-0.8, 0.6), (-0.95, 0)],
          depth=0.5, bevel=0.04, rotate=(0, 90, 0), at=(1.15, 1.2, -0.9), mirror="x"),
        wheel("wheel_front_left", -0.85, 1.9, 0.55, 0.4, rim="#F2C94C"), wheel("wheel_front_right", 0.85, 1.9, 0.55, 0.4, rim="#F2C94C"),
        wheel("wheel_rear_left", -1.15, -0.9, 1.1, 0.6, rim="#F2C94C"), wheel("wheel_rear_right", 1.15, -0.9, 1.1, 0.6, rim="#F2C94C"),
    ]}

    L["ufo"] = {"parts": [
        P("saucer", "lathe", "#8D99A6", color2="#D7DEE6", smooth=3, sides=s(28, 14), at=(0, 1.6, 0),
          profile=[(0.6, -0.45), (1.6, -0.3), (2.9, 0.0), (1.7, 0.35), (0.9, 0.5)]),
        P("rim", "torus", "#59626D", r=2.85, tube=0.09, sides=s(28, 14), tube_sides=6, at=(0, 1.6, 0)),
        P("dome", "sphere", "#4CC9F0", color2="#CFF4FF", r=1.0, detail=s(3, 2), scale=(1, 0.8, 1), at=(0, 2.05, 0), material="Glass", shade=0.1),
        P("light", "sphere", "#B5FF6B", r=0.16, detail=1, at=(2.2, 1.45, 0), radial={"count": 10}, material="Neon", shade=0),
        P("beam_ring", "torus", "#B5FF6B", r=0.55, tube=0.07, sides=s(16, 8), tube_sides=5, at=(0, 1.12, 0), material="Neon", shade=0),
        P("leg", "tube", "#59626D", path=[(1.2, 1.3, 0), (1.7, 0.5, 0), (1.9, 0.06, 0)], radius=[0.07, 0.06, 0.05], sides=6, radial={"count": 3}),
        P("foot", "cylinder", "#3A4149", r=0.2, h=0.08, sides=8, at=(1.9, 0.04, 0), radial={"count": 3}),
        P("antenna", "cylinder", "#59626D", r=0.025, h=0.6, sides=5, at=(0, 3.1, 0)),
        P("antenna_tip", "sphere", "#FF5D8F", r=0.09, detail=1, at=(0, 3.42, 0), material="Neon", shade=0),
    ]}

    # ---------------------------------------------------------------- simulator props (eggs, ores, stands, machines)
    def egg_profile(R, H, n=14):
        out = []
        for i in range(n + 1):
            t = math.pi * i / n
            out.append((R * math.sin(t) * (1.0 + 0.22 * math.cos(t)), H / 2.0 - math.cos(t) * H / 2.0))
        return out

    egg_pts = egg_profile(1.0, 2.6)

    def egg_radius(y):
        for (r0, y0), (r1, y1) in zip(egg_pts, egg_pts[1:]):
            if y0 <= y <= y1:
                return r0 + (r1 - r0) * (y - y0) / ((y1 - y0) or 1.0)
        return 0.0
    dots = []
    for i in range(14):
        a = 2 * math.pi * (i * 0.618034)
        y = 0.35 + 1.9 * ((i * 0.37) % 1.0)
        rr = egg_radius(y) * 0.86
        dots.append(P("spot_%d" % i, "sphere", "#FF8FBE", r=0.2 + 0.08 * ((i * 5) % 3) / 2.0, detail=s(2, 1), at=(rr * math.cos(a), y, rr * math.sin(a))))
    L["egg"] = {"parts": [
        P("shell", "lathe", "#FFE9A8", color2="#FFF8E7", sides=s(24, 12), profile=egg_pts, shade=0.15),
        G("spots", dots),
        P("nest", "torus", "#8C5A36", color2="#B98B4E", r=0.75, tube=0.22, sides=s(18, 9), tube_sides=s(8, 5), at=(0, 0.12, 0), crease=0, jitter=0.08,
          mods=[{"noise": {"amount": 0.06, "scale": 6}}]),
    ]}
    cuts = [0.0, 0.55, 0.85, 1.3, 1.6, 2.05, 2.6]
    bands = []
    for i in range(len(cuts) - 1):
        ys = [cuts[i] + (cuts[i + 1] - cuts[i]) * k / 4.0 for k in range(5)]
        bands.append(P("band_%d" % i, "lathe", ("#4CC9F0", "#F72585", "#4CC9F0", "#FFD60A", "#4CC9F0", "#7209B7")[i], sides=s(24, 12), shade=0.1,
                       profile=[(egg_radius(y) + (0.03 if i % 2 else 0.0), y) for y in ys]))
    L["egg_striped"] = {"parts": bands + [
        P("star", "star", "#FFFFFF", r=0.2, r_inner=0.09, depth=0.06, at=(0, 1.45, egg_radius(1.45) + 0.02)),
        P("base", "cylinder", "#3A4149", color2="#59626D", r=0.7, h=0.14, sides=s(16, 8), bevel=0.03, at=(0, 0.02, 0)),
    ]}

    chunks = []
    for i in range(9):
        a = 2 * math.pi * i / 9.0 + rng.uniform(-0.2, 0.2)
        t = rng.uniform(0.25, 0.9)
        rr = 1.05 * math.cos(t * 1.2)
        chunks.append(P("crystal_%d" % i, "lathe", "#00B4D8", color2="#CAF0F8", crease=0, jitter=0.1, shade=0.1, sides=5,
                        profile=[(0.14, 0), (0.2, 0.3), (0, 0.55)], scale=0.8 + rng.uniform(0, 0.7),
                        at=(rr * math.cos(a), 0.3 + t * 1.0, rr * math.sin(a)), rotate=(rng.uniform(20, 55), -math.degrees(a) + 90, 0)))
    L["ore"] = {"parts": [
        P("rock", "sphere", "#5F6672", color2="#8D96A3", r=1.1, detail=3 if detail != "low" else 2, at=(0, 0.8, 0), scale=(1.15, 0.85, 1.05), crease=0, jitter=0.08,
          shade=0.7, mods=[{"noise": {"amount": 0.3, "scale": 1.1, "seed": seed, "octaves": 4}}]),
        G("crystals", chunks),
    ]}

    awning = [P("awning_%d" % i, "rounded_box", "#E63946" if i % 2 == 0 else "#F8F9FA", w=0.5, h=0.1, d=1.9, radius=0.03, segments=1,
                at=(-1.5 + i * 0.5, 3.25, 0.5), rotate=(18, 0, 0)) for i in range(7)]
    flaps = [P("flap_%d" % i, "cylinder", "#E63946" if i % 2 == 0 else "#F8F9FA", r=0.25, h=0.08, sides=s(10, 6), rotate=(90, 0, 0),
               at=(-1.5 + i * 0.5, 2.92, 1.42)) for i in range(7)]
    L["shop_stand"] = {"parts": [
        P("counter", "rounded_box", "#A8783F", color2="#C4944F", w=3.4, h=1.2, d=1.2, radius=0.06, segments=2, at=(0, 0.6, 0.3), jitter=0.03),
        P("counter_top", "rounded_box", "#7A5226", w=3.7, h=0.14, d=1.5, radius=0.05, segments=2, at=(0, 1.27, 0.3)),
        P("plank", "rounded_box", "#8A5E2E", w=3.42, h=0.06, d=0.04, radius=0.01, segments=1, at=(0, 0.4, 0.91), repeat={"count": 3, "offset": (0, 0.3, 0)}),
        P("post", "rounded_box", "#7A5226", color2="#96683A", w=0.18, h=3.4, d=0.18, radius=0.03, segments=1, at=(1.65, 1.7, -0.25), mirror="x"),
        P("post_front", "rounded_box", "#7A5226", color2="#96683A", w=0.14, h=1.7, d=0.14, radius=0.03, segments=1, at=(1.65, 2.15, 0.85), mirror="x"),
        P("beam", "rounded_box", "#7A5226", w=3.6, h=0.14, d=0.14, radius=0.03, segments=1, at=(0, 3.35, -0.25)),
        G("awning", awning + flaps),
        P("sign", "rounded_box", "#FFD60A", color2="#FFE680", w=1.6, h=0.5, d=0.08, radius=0.08, segments=2, at=(0, 3.75, -0.2)),
        P("coin_sign", "cylinder", "#D9A521", r=0.16, h=0.06, sides=s(12, 8), rotate=(90, 0, 0), at=(0, 3.75, -0.14)),
        P("bottle", "lathe", "#F72585", color2="#FF8FBE", smooth=2, sides=s(10, 6), at=(-1.1, 1.34, 0.4), profile=[(0.14, 0), (0.17, 0.25), (0.07, 0.42), (0.07, 0.55)],
          repeat={"count": 3, "offset": (0.4, 0, 0)}),
        P("crate", "rounded_box", "#C4944F", w=0.7, h=0.3, d=0.5, radius=0.03, segments=1, at=(0.85, 1.49, 0.35)),
        P("fruit", "sphere", "#FB8500", color2="#FFB703", r=0.14, detail=1, at=(0.65, 1.72, 0.35), repeat={"count": 3, "offset": (0.2, 0, 0)}),
    ]}

    L["gift_box"] = {"parts": [
        P("box", "rounded_box", "#E63946", color2="#FF6B6B", w=1.8, h=1.3, d=1.8, radius=0.08, segments=2, at=(0, 0.65, 0)),
        P("lid", "rounded_box", "#C1121F", color2="#E63946", w=2.0, h=0.4, d=2.0, radius=0.08, segments=2, at=(0, 1.45, 0)),
        P("ribbon_x", "rounded_box", "#FFD60A", w=0.34, h=1.72, d=2.04, radius=0.03, segments=1, at=(0, 0.84, 0)),
        P("ribbon_z", "rounded_box", "#FFD60A", w=2.04, h=1.72, d=0.34, radius=0.03, segments=1, at=(0, 0.84, 0)),
        P("bow", "torus", "#FFD60A", color2="#FFE680", r=0.34, tube=0.12, sides=s(14, 8), tube_sides=s(8, 5), rotate=(90, 0, 25), at=(0.36, 1.95, 0), scale=(1.2, 1, 0.9), mirror="x"),
        P("knot", "sphere", "#F2B705", r=0.17, detail=s(2, 1), at=(0, 1.78, 0)),
        P("tail", "rounded_box", "#FFD60A", w=0.2, h=0.6, d=0.05, radius=0.02, segments=1, at=(0.2, 1.72, 0.35), rotate=(50, 20, -20), mirror="x"),
    ]}

    L["apple"] = {"parts": [
        P("fruit", "lathe", "#C1121F", color2="#FF4D4D", smooth=3, sides=s(22, 10), shade=0.2,
          profile=[(0.0, 0.12), (0.45, 0.0), (0.95, 0.5), (1.0, 1.1), (0.7, 1.6), (0.25, 1.62), (0.0, 1.45)]),
        P("shine", "sphere", "#FFD1D1", r=0.16, detail=s(2, 1), scale=(0.6, 1.5, 0.3), at=(-0.5, 1.15, 0.72), rotate=(0, -35, 18)),
        P("stem", "tube", "#5A3A22", path=[(0, 1.45, 0), (0.05, 1.8, 0), (0.18, 2.05, 0)], radius=[0.06, 0.045, 0.05], sides=7),
        P("leaf", "extrude", "#3F9B52", color2="#8ED081", axis="x", points=[(0, 0), (0.3, 0.2), (0.75, 0.1), (0.9, -0.05), (0.6, -0.22), (0.25, -0.18)], depth=0.05, bevel=0.015,
          smooth=2, at=(0.12, 1.85, 0), rotate=(20, 0, 25)),
    ]}

    L["bench"] = {"parts": [
        P("slat", "rounded_box", "#A8783F", color2="#C4944F", w=3.6, h=0.1, d=0.3, radius=0.03, segments=1, at=(0, 1.0, -0.4), repeat={"count": 3, "offset": (0, 0, 0.36)}, jitter=0.04),
        P("back_slat", "rounded_box", "#A8783F", color2="#C4944F", w=3.6, h=0.28, d=0.09, radius=0.03, segments=1, at=(0, 1.45, -0.62), rotate=(-10, 0, 0),
          repeat={"count": 2, "offset": (0, 0.38, -0.07)}, jitter=0.04),
        P("leg", "tube", "#2B2F35", path=[(1.5, 0, 0.45), (1.5, 0.95, 0.4), (1.5, 0.95, -0.55), (1.5, 2.15, -0.8)], radius=0.07, sides=7, smooth=0, mirror="x"),
        P("back_leg", "tube", "#2B2F35", path=[(1.5, 0, -0.75), (1.5, 0.95, -0.55)], radius=0.07, sides=7, cap="flat", mirror="x"),
        P("arm", "tube", "#2B2F35", path=[(1.5, 0.95, 0.4), (1.5, 1.45, 0.35), (1.5, 1.5, -0.6)], radius=0.06, sides=7, mirror="x"),
        P("bolt", "sphere", "#C9D2DC", r=0.04, detail=1, at=(1.5, 1.06, -0.4), mirror="x", repeat={"count": 3, "offset": (0, 0, 0.36)}),
    ]}

    L["pickaxe"] = {"parts": [
        P("handle", "tube", "#6B4226", color2="#8C5A36", path=[(0, 0, 0), (0.05, 1.3, 0), (-0.03, 2.5, 0), (0, 3.3, 0)], radius=[0.12, 0.1, 0.1, 0.11], sides=s(9, 6), squash=1.25),
        P("head", "tube", "#8D99A6", color2="#D7DEE6", axis="x", path=[(-1.7, 2.75, 0), (-1.0, 3.12, 0), (0, 3.25, 0), (1.0, 3.12, 0), (1.7, 2.75, 0)],
          radius=[0.0, 0.14, 0.2, 0.14, 0.0], sides=4, smooth=4, crease=30),
        P("collar", "rounded_box", "#59626D", w=0.42, h=0.44, d=0.4, radius=0.06, segments=2, at=(0, 3.22, 0)),
        P("wrap", "torus", "#3B2416", r=0.115, tube=0.03, sides=s(12, 6), tube_sides=4, at=(0.01, 0.3, 0), repeat={"count": 5, "offset": (0.004, 0.14, 0)}),
        P("gem", "sphere", "#00B4D8", color2="#CAF0F8", r=0.11, detail=1, crease=0, scale=(1, 1, 0.6), at=(0, 3.22, 0.2), mirror="z"),
    ]}

    L["gears"] = {"parts": [
        P("plate", "rounded_box", "#3A4149", color2="#59626D", w=4.6, h=3.2, d=0.2, radius=0.1, segments=2, at=(0, 1.7, -0.2)),
        G("gear_big", at=(-0.9, 1.6, 0.05), parts=[
            P("teeth", "gear", "#C9962B", color2="#F2C94C", axis="radial", teeth=14, r=1.25, tooth=0.22, depth=0.3, bevel=0.04),
            P("hub", "cylinder", "#8A6A1E", r=0.4, h=0.4, sides=s(12, 8), bevel=0.04, rotate=(90, 0, 0)),
            P("hole", "cylinder", "#8A6A1E", r=0.2, h=0.32, sides=8, rotate=(90, 0, 0), at=(0.72, 0, 0), radial={"count": 5, "axis": "z"}),
            P("axle", "cylinder", "#2B2F35", r=0.13, h=0.6, sides=8, rotate=(90, 0, 0))]),
        G("gear_small", at=(0.93, 2.22, 0.05), rotate=(0, 0, 13), parts=[
            P("teeth", "gear", "#8D99A6", color2="#D7DEE6", axis="radial", teeth=8, r=0.78, tooth=0.22, depth=0.3, bevel=0.04),
            P("hub", "cylinder", "#59626D", r=0.3, h=0.4, sides=s(12, 8), bevel=0.04, rotate=(90, 0, 0)),
            P("axle", "cylinder", "#2B2F35", r=0.11, h=0.6, sides=8, rotate=(90, 0, 0))]),
        G("gear_tiny", at=(1.55, 0.95, 0.05), rotate=(0, 0, 4), parts=[
            P("teeth", "gear", "#B5562E", color2="#D97B4F", axis="radial", teeth=6, r=0.6, tooth=0.2, depth=0.3, bevel=0.04),
            P("hub", "cylinder", "#7A3A1E", r=0.22, h=0.4, sides=s(10, 6), bevel=0.04, rotate=(90, 0, 0)),
            P("axle", "cylinder", "#2B2F35", r=0.1, h=0.6, sides=8, rotate=(90, 0, 0))]),
        P("bolt", "sphere", "#C9D2DC", r=0.08, detail=1, at=(2.05, 3.05, -0.08), mirror="x", repeat={"count": 2, "offset": (0, -2.7, 0)}),
    ]}

    L["machine"] = {"parts": [
        P("base", "rounded_box", "#3A4149", color2="#59626D", w=4.2, h=0.5, d=2.8, radius=0.08, segments=2, at=(0, 0.25, 0)),
        P("body", "rounded_box", "#1D6FB8", color2="#4C9BE0", w=2.6, h=2.2, d=2.0, radius=0.16, segments=3, at=(-0.5, 1.6, 0)),
        P("panel", "rounded_box", "#22262B", w=1.5, h=0.9, d=0.08, radius=0.06, segments=2, at=(-0.7, 1.9, 1.02)),
        P("screen", "rounded_box", "#52F2A0", color2="#B5FFD9", w=0.8, h=0.5, d=0.06, radius=0.05, segments=2, at=(-0.95, 1.95, 1.06), material="Neon", shade=0),
        P("button", "cylinder", "#E63946", r=0.1, h=0.08, sides=s(10, 6), bevel=0.02, rotate=(90, 0, 0), at=(-0.3, 2.12, 1.08), material="Neon", shade=0),
        P("button_2", "cylinder", "#FFD60A", r=0.1, h=0.08, sides=s(10, 6), bevel=0.02, rotate=(90, 0, 0), at=(-0.3, 1.78, 1.08), material="Neon", shade=0),
        P("lever_base", "rounded_box", "#22262B", w=0.3, h=0.2, d=0.3, radius=0.05, segments=1, at=(0.45, 2.8, 0.5)),
        P("lever", "tube", "#C9D2DC", path=[(0.45, 2.85, 0.5), (0.6, 3.4, 0.7)], radius=0.045, sides=6, cap="flat"),
        P("lever_knob", "sphere", "#E63946", r=0.13, detail=s(2, 1), at=(0.62, 3.45, 0.72)),
        P("tank", "capsule", "#C9D2DC", color2="#F4F6F8", r=0.55, h=2.3, sides=s(14, 8), rings=s(4, 2), at=(1.45, 1.65, -0.5)),
        P("tank_band", "torus", "#59626D", r=0.56, tube=0.04, sides=s(14, 8), tube_sides=4, at=(1.45, 1.2, -0.5), repeat={"count": 2, "offset": (0, 0.9, 0)}),
        P("gauge", "cylinder", "#F4F6F8", r=0.2, h=0.08, sides=s(12, 8), bevel=0.02, rotate=(90, 0, 0), at=(1.45, 1.9, 0.08)),
        P("gauge_ring", "torus", "#22262B", r=0.2, tube=0.03, sides=s(12, 8), tube_sides=4, rotate=(90, 0, 0), at=(1.45, 1.9, 0.1)),
        P("needle", "rounded_box", "#E63946", w=0.03, h=0.16, d=0.02, radius=0.008, segments=1, at=(1.49, 1.95, 0.13), rotate=(0, 0, -35)),
        P("pipe", "tube", "#B5562E", color2="#D97B4F", path=[(0.2, 2.7, -0.4), (0.2, 3.3, -0.4), (1.45, 3.3, -0.5), (1.45, 2.8, -0.5)], radius=0.11, sides=s(8, 6), smooth=3),
        P("pipe_low", "tube", "#B5562E", path=[(0.8, 0.9, 0.6), (1.2, 0.9, 0.9), (1.45, 0.9, 0.1)], radius=0.09, sides=s(8, 6)),
        P("flange", "torus", "#7A3A1E", r=0.12, tube=0.045, sides=10, tube_sides=4, at=(0.2, 2.74, -0.4)),
        P("chimney", "lathe", "#22262B", color2="#3A4149", sides=s(10, 6), at=(-1.3, 2.7, -0.5), profile=[(0.2, 0), (0.18, 0.8), (0.28, 1.0), (0.22, 1.0), (0.14, 0.8)]),
        G("gear", at=(-1.84, 1.5, 0.2), rotate=(0, 90, 0), parts=[
            P("teeth", "gear", "#C9962B", color2="#F2C94C", axis="radial", teeth=10, r=0.7, tooth=0.17, depth=0.18, bevel=0.03),
            P("hub", "cylinder", "#8A6A1E", r=0.2, h=0.3, sides=8, rotate=(90, 0, 0))]),
        G("gear_2", at=(-1.84, 2.42, -0.5), rotate=(0, 90, 12), parts=[
            P("teeth", "gear", "#8D99A6", color2="#D7DEE6", axis="radial", teeth=7, r=0.48, tooth=0.15, depth=0.18, bevel=0.03),
            P("hub", "cylinder", "#59626D", r=0.15, h=0.3, sides=8, rotate=(90, 0, 0))]),
        P("foot", "cylinder", "#22262B", r=0.2, h=0.1, sides=8, at=(1.8, -0.03, 1.1), mirror="x", repeat={"count": 2, "offset": (0, 0, -2.2)}),
        P("vent", "rounded_box", "#12283D", w=0.9, h=0.06, d=0.06, radius=0.02, segments=1, at=(-0.95, 1.1, 1.02), repeat={"count": 4, "offset": (0, 0.1, 0)}),
    ]}

    belt = [P("belt_%d" % i, "box", "#1B1D21" if i % 2 == 0 else "#3D4350", w=0.5, h=0.12, d=4.0, at=(-1.0 + i * 0.5, 0.56, -0.25)) for i in range(5)]
    L["treadmill"] = {"parts": [
        P("deck", "rounded_box", "#00B4D8", color2="#48CAE4", w=3.5, h=0.5, d=5.0, radius=0.06, segments=1, at=(0, 0.25, 0)),
        G("belt", belt),
        P("side_rail", "rounded_box", "#00B4D8", color2="#48CAE4", w=0.5, h=0.25, d=5.0, radius=0.05, segments=1, at=(1.5, 0.62, 0), mirror="x"),
        P("upright", "rounded_box", "#00B4D8", color2="#48CAE4", w=0.5, h=2.5, d=0.5, radius=0.05, segments=1, at=(1.5, 1.75, 2.25), mirror="x"),
        P("arm", "rounded_box", "#FFD60A", w=0.5, h=0.5, d=1.5, radius=0.06, segments=1, at=(1.5, 2.75, 1.75), mirror="x"),
        P("console", "rounded_box", "#00B4D8", color2="#48CAE4", w=3.5, h=1.5, d=0.5, radius=0.06, segments=1, at=(0, 3.25, 2.25)),
        P("screen", "rounded_box", "#1B1D21", w=2.0, h=1.0, d=0.5, radius=0.04, segments=1, at=(0, 3.25, 2.02)),
        P("face_eye", "box", "#52F2A0", w=0.3, h=0.3, d=0.52, at=(0.45, 3.4, 2.0), mirror="x", material="Neon", shade=0),
        P("face_mouth", "box", "#52F2A0", w=1.0, h=0.16, d=0.52, at=(0, 3.0, 2.0), material="Neon", shade=0),
        P("roller", "cylinder", "#C9D2DC", r=0.28, h=3.0, sides=s(10, 6), rotate=(0, 0, 90), at=(0, 0.42, -2.35)),
    ]}

    L["portal"] = {"parts": [
        P("frame", "arch", "#59626D", color2="#A7AFBA", w=4.2, h=5.2, thickness=0.6, depth=0.8, segments=s(14, 8), jitter=0.06, crease=20),
        P("swirl", "extrude", "#7209B7", color2="#F72585", axis="y", points=[(-1.5, 0)] + [(-1.5 * math.cos(math.pi * i / 12.0), 3.1 + 1.5 * math.sin(math.pi * i / 12.0)) for i in range(13)] + [(1.5, 0)],
          depth=0.12, material="Neon", shade=0),
        P("rune", "rounded_box", "#4CC9F0", w=0.16, h=0.3, d=0.84, radius=0.03, segments=1, at=(1.8, 0.8, 0), mirror="x", repeat={"count": 3, "offset": (0, 0.9, 0)}, material="Neon", shade=0),
        P("keystone", "rounded_box", "#3A4149", w=0.7, h=0.8, d=0.95, radius=0.08, segments=2, at=(0, 5.0, 0)),
        P("gem", "sphere", "#F72585", r=0.2, detail=1, crease=0, at=(0, 5.0, 0.5), mirror="z", material="Neon", shade=0),
        P("step", "rounded_box", "#737B86", color2="#A7AFBA", w=5.2, h=0.25, d=2.2, radius=0.06, segments=1, at=(0, 0.02, 0), jitter=0.05),
        P("pillar_base", "rounded_box", "#3A4149", w=0.9, h=0.4, d=1.1, radius=0.06, segments=1, at=(1.8, 0.3, 0), mirror="x"),
    ]}

    L["pedestal"] = {"parts": [
        P("base", "lathe", "#A7AFBA", color2="#E3E8EE", sides=s(8, 8), crease=20, profile=[(1.3, 0), (1.3, 0.25), (1.05, 0.4), (0.8, 0.5)]),
        P("column", "lathe", "#C3CCD6", color2="#F1F4F7", sides=s(8, 8), crease=20, at=(0, 0.5, 0), profile=[(0.75, 0), (0.62, 0.3), (0.62, 1.3), (0.78, 1.55)]),
        P("top", "lathe", "#A7AFBA", color2="#E3E8EE", sides=s(8, 8), crease=20, at=(0, 2.05, 0), profile=[(0.8, 0), (1.15, 0.15), (1.15, 0.4), (0.95, 0.4), (0.95, 0.3)]),
        P("ring", "torus", "#FFD60A", r=0.66, tube=0.05, sides=s(16, 8), tube_sides=5, at=(0, 1.3, 0), material="Neon", shade=0),
        P("glow", "cylinder", "#FFD60A", color2="#FFF3B0", r=0.9, h=0.06, sides=s(16, 8), at=(0, 2.37, 0), material="Neon", shade=0),
    ]}

    fish = [{"type": "ellipsoid", "at": (0, 1.0, 0), "r": (0.45, 0.75, 1.3)}, {"type": "capsule", "a": (0, 1.0, -1.0), "b": (0, 1.0, -1.7), "r": 0.35, "r2": 0.12}]
    L["fish"] = {"parts": [
        P("body", "blob", "#F77F00", color2="#FFD166", items=fish, blend=0.35, resolution=res(30), mods=[{"smooth": 3}], shade=0.2),
        P("tail", "extrude", "#E85D04", color2="#FFBA08", axis="x", points=[(0, 0), (0.9, 0.85), (0.65, 0), (0.9, -0.85)], depth=0.08, bevel=0.03, rotate=(0, 90, 0), at=(0, 1.0, -1.55)),
        P("fin_top", "extrude", "#E85D04", points=[(-0.6, 0), (0.5, 0), (-0.1, 0.55), (-0.55, 0.4)], depth=0.07, bevel=0.025, rotate=(0, -90, 0), at=(0, 1.65, -0.1)),
        P("fin_side", "extrude", "#E85D04", points=[(0, 0), (0.6, -0.2), (0.45, 0.25)], depth=0.05, bevel=0.02, rotate=(0, 120, -20), at=(0.4, 0.85, 0.2), mirror="x"),
        P("eye", "sphere", "#FFFFFF", r=0.15, detail=s(2, 1), scale=(0.5, 1, 1), at=(0.36, 1.2, 0.8), mirror="x"),
        P("pupil", "sphere", "#16202B", r=0.08, detail=1, scale=(0.5, 1, 1), at=(0.42, 1.2, 0.83), mirror="x"),
        P("stripe", "torus", "#FFFFFF", r=0.62, tube=0.06, sides=s(16, 8), tube_sides=4, rotate=(90, 0, 0), at=(0, 1.0, 0.25), scale=(0.74, 1.12, 1)),
        P("stand", "cylinder", "#3A4149", r=0.06, h=0.5, sides=6, at=(0, 0.25, 0)),
        P("stand_base", "cylinder", "#3A4149", color2="#59626D", r=0.5, h=0.1, sides=s(12, 8), bevel=0.03, at=(0, 0.05, 0)),
    ]}

    L["sofa"] = {"parts": [
        P("base", "rounded_box", "#2A6F97", color2="#468FAF", w=4.0, h=0.7, d=1.9, radius=0.18, segments=3, at=(0, 0.6, 0)),
        P("cushion", "rounded_box", "#61A5C2", color2="#A9D6E5", w=1.7, h=0.4, d=1.5, radius=0.16, segments=3, at=(0.9, 1.1, 0.15), mirror="x", mods=[{"bulge": {"amount": 0.08, "axis": "y"}}]),
        P("back", "rounded_box", "#2A6F97", color2="#468FAF", w=4.0, h=1.5, d=0.55, radius=0.2, segments=3, at=(0, 1.45, -0.75)),
        P("back_cushion", "rounded_box", "#61A5C2", color2="#A9D6E5", w=1.7, h=1.0, d=0.4, radius=0.16, segments=3, at=(0.9, 1.75, -0.45), rotate=(-8, 0, 0), mirror="x"),
        P("arm", "rounded_box", "#2A6F97", color2="#468FAF", w=0.55, h=1.3, d=1.95, radius=0.22, segments=3, at=(2.15, 0.95, 0), mirror="x"),
        P("leg", "lathe", "#5A3A22", sides=8, at=(1.9, 0, 0.75), profile=[(0.07, 0), (0.12, 0.28)], mirror="x", repeat={"count": 2, "offset": (0, 0, -1.5)}),
        P("pillow", "rounded_box", "#FFD166", color2="#FFE8A3", w=0.75, h=0.75, d=0.25, radius=0.11, segments=3, at=(-1.45, 1.6, 0.1), rotate=(-14, 20, 8),
          mods=[{"bulge": {"amount": 0.1, "axis": "z"}}]),
    ]}

    L["pirate_ship"] = PIRATE_SHIP
    # Character scale: a Roblox character is 5 studs tall, a door 7-10, a storey 11-15. Models above are drawn small
    # for convenience and get their real size here ("scale" is applied last; scenes that use lib: models get the raw size).
    for name, factor in SIZES.items():
        L[name] = dict(L[name], scale=factor)
    return L


PIRATE_SHIP = {'parts': [{'name': 'hull',
            'shape': 'blob',
            'args': {'items': [{'type': 'ellipsoid', 'at': [0, 1.2, 0], 'r': [1.7, 1.5, 4.6]},
                               {'type': 'capsule', 'a': [0, 1.9, 3.6], 'b': [0, 2.9, 5.6], 'r': 0.9, 'r2': 0.25},
                               {'type': 'ellipsoid', 'at': [0, 2.2, -3.6], 'r': [1.6, 1.5, 1.5]},
                               {'type': 'box', 'at': [0, 4.1, 0], 'size': [6, 3.4, 14], 'subtract': True},
                               {'type': 'box', 'at': [0, 3.2, -3.6], 'size': [6, 0.01, 3], 'subtract': False}],
                     'blend': 0.35,
                     'resolution': 40},
            'mods': [{'smooth': 2}],
            'color': '#4A2E1F',
            'color2': '#8C5A36',
            'shade': 0.5},
           {'name': 'deck',
            'shape': 'extrude',
            'args': {'points': [[-1.45, -3.2], [-1.6, 0], [-1.2, 3.0], [0, 4.6], [1.2, 3.0], [1.6, 0], [1.45, -3.2]], 'depth': 0.12, 'smooth': 2},
            'rotate': [90, 0, 0],
            'at': [0, 2.36, 0],
            'color': '#C4944F',
            'color2': '#DDB06A',
            'jitter': 0.05,
            'axis': 'z'},
           {'name': 'rail_post',
            'shape': 'cylinder',
            'args': {'r': 0.06, 'h': 0.6, 'sides': 6},
            'at': [1.5, 2.7, -2.8],
            'color': '#5B3D26',
            'mirror': 'x',
            'repeat': {'count': 8, 'offset': [0, 0, 0.75]}},
           {'name': 'rail',
            'shape': 'tube',
            'args': {'path': [[1.5, 3.0, -2.9], [1.6, 3.0, 0], [1.3, 3.0, 2.6]], 'radius': 0.07, 'sides': 6},
            'color': '#6B4226',
            'mirror': 'x'},
           {'name': 'cabin',
            'shape': 'rounded_box',
            'args': {'w': 2.6, 'h': 1.3, 'd': 2.0, 'radius': 0.08, 'segments': 2},
            'at': [0, 3.0, -3.2],
            'color': '#7A4A28',
            'color2': '#9C6238'},
           {'name': 'cabin_roof',
            'shape': 'rounded_box',
            'args': {'w': 2.9, 'h': 0.16, 'd': 2.3, 'radius': 0.05, 'segments': 1},
            'at': [0, 3.72, -3.2],
            'color': '#3B2A1E'},
           {'name': 'cabin_window',
            'shape': 'rounded_box',
            'args': {'w': 0.45, 'h': 0.5, 'd': 0.08, 'radius': 0.06, 'segments': 2},
            'at': [0.6, 3.05, -2.18],
            'color': '#FFD166',
            'material': 'Neon',
            'shade': 0,
            'mirror': 'x'},
           {'name': 'stripe',
            'shape': 'tube',
            'args': {'path': [[1.63, 2.0, -3.6], [1.78, 1.85, 0], [1.3, 2.0, 3.2], [0.1, 2.5, 5.0]], 'radius': 0.09, 'sides': 6},
            'color': '#F2C94C',
            'mirror': 'x'},
           {'name': 'mast_main',
            'shape': 'lathe',
            'args': {'profile': [[0.16, 0], [0.11, 7.2], [0.14, 7.3], [0.05, 7.6]], 'sides': 10},
            'at': [0, 2.4, 0.2],
            'color': '#5B3D26',
            'color2': '#7B5231'},
           {'name': 'mast_fore',
            'shape': 'lathe',
            'args': {'profile': [[0.13, 0], [0.09, 5.2], [0.04, 5.4]], 'sides': 10},
            'at': [0, 2.4, 2.8],
            'color': '#5B3D26',
            'color2': '#7B5231'},
           {'name': 'yard',
            'shape': 'cylinder',
            'args': {'r': 0.07, 'h': 4.4, 'sides': 8},
            'rotate': [0, 0, 90],
            'at': [0, 8.2, 0.2],
            'color': '#4A2E1F',
            'repeat': {'count': 2, 'offset': [0, -3.0, 0]}},
           {'name': 'yard_fore',
            'shape': 'cylinder',
            'args': {'r': 0.06, 'h': 3.3, 'sides': 8},
            'rotate': [0, 0, 90],
            'at': [0, 7.3, 2.8],
            'color': '#4A2E1F'},
           {'name': 'crows_nest',
            'shape': 'lathe',
            'args': {'profile': [[0.3, 0], [0.45, 0.45], [0.4, 0.45], [0.26, 0.08]], 'sides': 10},
            'at': [0, 8.6, 0.2],
            'color': '#6B4226'},
           {'name': 'flag',
            'shape': 'extrude',
            'args': {'points': [[0, 0], [1.1, -0.1], [0.9, -0.35], [1.15, -0.6], [0, -0.7]], 'depth': 0.04},
            'at': [0.03, 10.0, 0.2],
            'rotate': [0, 90, 0],
            'color': '#1E2126'},
           {'name': 'bowsprit',
            'shape': 'tube',
            'args': {'path': [[0, 2.9, 4.6], [0, 3.6, 7.4]], 'radius': [0.12, 0.05], 'sides': 8},
            'color': '#5B3D26'},
           {'name': 'cannon',
            'shape': 'lathe',
            'args': {'profile': [[0.12, 0], [0.17, 0.1], [0.13, 0.75], [0.16, 0.8], [0.1, 0.8], [0.08, 0.4]], 'sides': 10},
            'rotate': [0, 0, -90],
            'at': [1.45, 1.9, -1.5],
            'color': '#2B2F35',
            'color2': '#59626D',
            'mirror': 'x',
            'repeat': {'count': 3, 'offset': [0, 0, 1.5]}},
           {'name': 'lantern',
            'shape': 'sphere',
            'args': {'r': 0.16, 'detail': 2},
            'at': [1.1, 4.1, -4.1],
            'color': '#FFE08A',
            'material': 'Neon',
            'shade': 0,
            'mirror': 'x'},
           {'name': 'rudder',
            'shape': 'extrude',
            'args': {'points': [[0, 0], [0.9, 0.1], [0.9, 1.6], [0, 2.0]], 'depth': 0.12, 'bevel': 0.03},
            'rotate': [0, 90, 0],
            'at': [0, 0.4, -4.4],
            'color': '#3B2A1E'},
           {'name': 'sail_main',
            'shape': 'rounded_box',
            'args': {'w': 4.1, 'h': 2.8, 'd': 0.07, 'radius': 0.03, 'segments': 1},
            'mods': [{'subdivide': 2}, {'bulge': {'amount': 0.9, 'axis': 'z'}}],
            'at': [0, 6.7, 0.4],
            'color': '#D9CBA8',
            'color2': '#FFF8E7',
            'shade': 0.25,
            'crease': 80},
           {'name': 'sail_fore',
            'shape': 'rounded_box',
            'args': {'w': 3.0, 'h': 2.2, 'd': 0.07, 'radius': 0.03, 'segments': 1},
            'mods': [{'subdivide': 2}, {'bulge': {'amount': 0.7, 'axis': 'z'}}],
            'at': [0, 6.15, 2.95],
            'color': '#D9CBA8',
            'color2': '#FFF8E7',
            'shade': 0.25,
            'crease': 80},
           {'name': 'sail_stripe',
            'shape': 'rounded_box',
            'args': {'w': 4.14, 'h': 0.5, 'd': 0.09, 'radius': 0.03, 'segments': 1},
            'mods': [{'subdivide': 2}, {'bulge': {'amount': 0.9, 'axis': 'z'}}],
            'at': [0, 6.7, 0.4],
            'scale': [1, 1, 1],
            'color': '#B3202C',
            'shade': 0.1,
            'crease': 80},
           {'name': 'rope',
            'shape': 'tube',
            'args': {'path': [[0, 9.6, 0.2], [0, 6.0, 3.9], [0, 3.5, 7.1]], 'radius': 0.025, 'sides': 5, 'smooth': 0, 'cap': 'flat'},
            'color': '#C9A66B'},
           {'name': 'rope_back',
            'shape': 'tube',
            'args': {'path': [[0, 9.6, 0.2], [0, 3.9, -4.2]], 'radius': 0.025, 'sides': 5, 'cap': 'flat'},
            'color': '#C9A66B'},
           {'name': 'shroud',
            'shape': 'tube',
            'args': {'path': [[1.55, 3.0, -0.4], [0.1, 8.5, 0.2]], 'radius': 0.025, 'sides': 5, 'cap': 'flat'},
            'color': '#C9A66B',
            'mirror': 'x',
            'repeat': {'count': 2, 'offset': [0, 0, 0.9]}}]}


CAMPSITE = {
    "name": "campsite",
    "scale": 3.4,
    "parts": [
        {"name": "ground", "shape": "lathe", "args": {"profile": [[5.6, -0.25], [6.0, 0.0], [5.2, 0.12], [0, 0.16]], "sides": 28, "smooth": 2},
         "color": "#4E7A3A", "color2": "#7DB35A", "axis": "radial", "jitter": 0.04,
         "mods": [{"subdivide": 1}, {"noise": {"amount": 0.09, "scale": 0.8, "seed": 4}}]},
        {"name": "path", "shape": "sphere", "args": {"r": 0.6, "detail": 2}, "scale": [1.3, 0.12, 1.0], "at": [0.4, 0.16, 2.6],
         "color": "#B9A27A", "flat": True, "jitter": 0.06, "repeat": {"count": 4, "offset": [0.35, 0, 0.75], "rotate": [0, 35, 0]}},
        {"use": "lib:campfire", "at": [0, 0.14, 0.3]},
        {"group": "tent", "at": [-2.6, 0.14, -1.2], "rotate": [0, 35, 0], "parts": [
            {"name": "canvas", "shape": "extrude", "args": {"points": [[-1.5, 0], [1.5, 0], [0.06, 2.1], [-0.06, 2.1]], "depth": 3.2, "bevel": 0.04},
             "color": "#C8553D", "color2": "#E9896B", "jitter": 0.03},
            {"name": "door", "shape": "extrude", "args": {"points": [[-0.7, 0], [0.7, 0], [0, 1.35]], "depth": 0.06}, "at": [0, 0, 1.6], "color": "#3B2A1E"},
            {"name": "flap", "shape": "extrude", "args": {"points": [[0, 0], [0.75, 0], [0.05, 1.4]], "depth": 0.05}, "at": [0.02, 0, 1.64],
             "rotate": [0, -28, 0], "color": "#E9896B", "mirror": "x"},
            {"name": "pole", "shape": "cylinder", "args": {"r": 0.05, "h": 2.5, "sides": 8}, "at": [0, 1.25, 1.62], "color": "#6B4226"},
            {"name": "peg_rope", "shape": "tube", "args": {"path": [[1.45, 0.3, 1.2], [2.1, 0.0, 1.5]], "radius": 0.02, "sides": 5, "cap": "flat"},
             "color": "#D8C7A0", "mirror": "x"},
        ]},
        {"use": "lib:pine_tree", "at": [-3.6, 0.1, 2.4], "scale": 0.8},
        {"use": "lib:pine_tree", "seed": 5, "at": [3.4, 0.1, -3.0], "rotate": [0, 70, 0]},
        {"use": "lib:pine_tree", "seed": 9, "at": [-0.6, 0.1, -4.2], "scale": 0.65, "rotate": [0, 140, 0]},
        {"use": "lib:rock", "at": [3.6, 0.05, 1.6], "scale": 0.7, "rotate": [0, 40, 0]},
        {"use": "lib:rock", "seed": 6, "at": [-4.3, 0.05, -2.9], "scale": 0.45},
        {"group": "seat", "at": [1.9, 0.42, 0.9], "rotate": [0, 62, 0], "parts": [
            {"name": "log", "shape": "cylinder", "args": {"r": 0.3, "h": 1.9, "sides": 12, "bevel": 0.04}, "rotate": [0, 0, 90],
             "color": "#6B4A30", "color2": "#8C6644", "mods": [{"subdivide": 1}, {"noise": {"amount": 0.025, "scale": 4}}]},
            {"name": "log_end", "shape": "cylinder", "args": {"r": 0.24, "h": 0.03, "sides": 12}, "rotate": [0, 0, 90], "at": [0.95, 0, 0],
             "color": "#D9B88F", "mirror": "x"},
        ]},
        {"use": "lib:signpost", "at": [1.3, 0.12, 4.3], "rotate": [0, -30, 0], "scale": 0.8},
        {"use": "lib:crate", "at": [-1.2, 0.14, -1.9], "scale": 0.45, "rotate": [0, 18, 0]},
        {"use": "lib:lantern", "at": [-1.2, 1.05, -1.9], "scale": 0.6},
        {"use": "lib:bush", "at": [4.4, 0.08, -0.6], "scale": 0.6},
        {"use": "lib:mushroom", "at": [2.7, 0.1, 3.3], "scale": 0.22},
        {"use": "lib:mushroom", "at": [3.05, 0.1, 3.0], "scale": 0.15},
        {"use": "lib:flower", "at": [-2.2, 0.12, 3.6], "scale": 0.4},
        {"use": "lib:flower", "at": [-2.8, 0.12, 3.9], "scale": 0.32, "rotate": [0, 80, 0]},
    ],
}


EXAMPLE = {
    "name": "lamp_table",
    "ground_shade": 0.12,
    "parts": [
        {"name": "top", "shape": "rounded_box", "args": {"w": 3, "h": 0.22, "d": 2, "radius": 0.08, "segments": 3},
         "at": [0, 2.0, 0], "color": "#8C5A36", "color2": "#A9744A"},
        {"name": "leg", "shape": "lathe", "args": {"profile": [[0.16, 0], [0.1, 0.5], [0.16, 1.4], [0.12, 1.9]], "sides": 12, "smooth": 3},
         "at": [1.25, 0, 0.75], "color": "#6B4226", "mirror": "x"},
        {"name": "leg_back", "shape": "lathe", "args": {"profile": [[0.16, 0], [0.1, 0.5], [0.16, 1.4], [0.12, 1.9]], "sides": 12, "smooth": 3},
         "at": [1.25, 0, -0.75], "color": "#6B4226", "mirror": "x"},
        {"group": "lamp", "at": [0.8, 2.11, 0], "parts": [
            {"name": "foot", "shape": "cylinder", "args": {"r": 0.3, "h": 0.08, "sides": 16, "bevel": 0.02}, "at": [0, 0.04, 0], "color": "#3A3F47"},
            {"name": "neck", "shape": "tube", "args": {"path": [[0, 0.05, 0], [0, 0.6, 0], [0.25, 1.0, 0]], "radius": 0.04, "sides": 8}, "color": "#3A3F47"},
            {"name": "shade", "shape": "lathe", "args": {"profile": [[0.4, 0], [0.18, 0.45]], "sides": 16}, "at": [0.25, 0.75, 0],
             "color": "#F2C94C", "color2": "#FFE9A8"},
            {"name": "bulb", "shape": "sphere", "args": {"r": 0.13, "detail": 2}, "at": [0.25, 0.85, 0], "color": "#FFF3C4", "material": "Neon", "shade": 0},
        ]},
        {"name": "book", "shape": "rounded_box", "args": {"w": 0.7, "h": 0.12, "d": 0.5, "radius": 0.02, "segments": 1},
         "at": [-0.7, 2.17, 0.1], "rotate": [0, 20, 0], "color": "#1D4E89",
         "repeat": {"count": 3, "offset": [0.02, 0.12, 0.01], "rotate": [0, 9, 0]}},
    ],
}
