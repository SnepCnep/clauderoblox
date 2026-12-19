#!/usr/bin/env python3
"""Make particle effects for Roblox: a Luau effects module plus matching particle textures. Stdlib only.

    rbx_vfx.py list
    rbx_vfx.py make explosion hit sparkle --out src/client/Effects.luau
    rbx_vfx.py make --all --out src/client/Effects.luau
    rbx_vfx.py make --spec my_effects.json --out src/client/Effects.luau
    rbx_vfx.py textures --out assets/vfx            # soft.png, spark.png, ring.png, puff.png, square.png
    rbx_vfx.py example-spec

The module is client-side: require it from a LocalScript. `Effects.play(name, position)` plays a one-shot
effect and cleans it up; `Effects.attach(name, partOrAttachment)` starts a looping effect and returns a
function that stops it. The server only tells clients that something happened (see the rbx-vfx skill).

Textures are white on transparent so the emitter's Color tints them. Upload them and put the asset ids in
the TEXTURES table at the top of the module; until then the engine's default particle is used.

An effect is {"life": seconds, "emitters": [{"burst": n | "rate": n, "texture": key, "props": {...}}]}.
Prop values: a number, true/false, ["range", min, max], ["seq", [[time, value], ...]],
["colors", [[time, "#RRGGBB"], ...]], ["v2", x, y], ["v3", x, y, z], ["enum", "Enum.X.Y"].
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _raster as R

# ParticleEmitter properties this tool may set (each one checked against the Roblox API dump).
PROPS = {
    "Lifetime": "range", "Speed": "range", "Rotation": "range", "RotSpeed": "range",
    "Size": "seq", "Transparency": "seq", "Squash": "seq", "Color": "colors",
    "SpreadAngle": "v2", "Acceleration": "v3",
    "Drag": "number", "LightEmission": "number", "LightInfluence": "number", "ZOffset": "number",
    "Brightness": "number", "TimeScale": "number", "VelocityInheritance": "number",
    "LockedToPart": "bool",
    "EmissionDirection": "enum", "Orientation": "enum", "Shape": "enum", "ShapeStyle": "enum", "ShapeInOut": "enum",
}
TEXTURE_KEYS = ("soft", "spark", "ring", "puff", "square")
FADE = ["seq", [[0, 0], [0.7, 0.2], [1, 1]]]


def E(texture, props, burst=None, rate=None):
    out = {"texture": texture, "props": props}
    if burst is not None:
        out["burst"] = burst
    if rate is not None:
        out["rate"] = rate
    return out


PRESETS = {
    "explosion": {"life": 2.2, "emitters": [
        E("soft", {"Lifetime": ["range", 0.12, 0.18], "Speed": ["range", 0, 0], "Size": ["seq", [[0, 3], [1, 9]]],
                   "Transparency": ["seq", [[0, 0.1], [1, 1]]], "Color": ["colors", [[0, "#FFF3B0"], [1, "#FF9F1C"]]],
                   "LightEmission": 1, "LightInfluence": 0, "ZOffset": 1}, burst=1),
        E("puff", {"Lifetime": ["range", 0.35, 0.7], "Speed": ["range", 8, 18], "SpreadAngle": ["v2", 180, 180],
                   "Size": ["seq", [[0, 1.5], [0.3, 3.5], [1, 4.5]]], "Transparency": ["seq", [[0, 0], [0.5, 0.3], [1, 1]]],
                   "Color": ["colors", [[0, "#FFE66D"], [0.4, "#FF7B00"], [1, "#6A040F"]]], "Drag": 4,
                   "Rotation": ["range", 0, 360], "RotSpeed": ["range", -90, 90], "LightEmission": 0.8, "LightInfluence": 0},
          burst=18),
        E("puff", {"Lifetime": ["range", 1.0, 1.8], "Speed": ["range", 3, 8], "SpreadAngle": ["v2", 180, 180],
                   "Size": ["seq", [[0, 2], [1, 6]]], "Transparency": ["seq", [[0, 0.5], [1, 1]]],
                   "Color": ["colors", [[0, "#495057"], [1, "#212529"]]], "Drag": 3, "Acceleration": ["v3", 0, 4, 0],
                   "Rotation": ["range", 0, 360], "RotSpeed": ["range", -40, 40], "LightInfluence": 1}, burst=10),
        E("spark", {"Lifetime": ["range", 0.4, 0.9], "Speed": ["range", 25, 45], "SpreadAngle": ["v2", 180, 180],
                    "Size": ["seq", [[0, 0.6], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0.4]]],
                    "Color": ["colors", [[0, "#FFF3B0"], [1, "#FF7B00"]]], "Drag": 3, "Acceleration": ["v3", 0, -40, 0],
                    "LightEmission": 1, "LightInfluence": 0, "Orientation": ["enum", "Enum.ParticleOrientation.VelocityParallel"]},
          burst=24),
    ]},
    "hit": {"life": 0.8, "emitters": [
        E("soft", {"Lifetime": ["range", 0.08, 0.12], "Speed": ["range", 0, 0], "Size": ["seq", [[0, 1.5], [1, 3]]],
                   "Transparency": ["seq", [[0, 0.2], [1, 1]]], "Color": ["colors", [[0, "#FFFFFF"], [1, "#FFE66D"]]],
                   "LightEmission": 1, "LightInfluence": 0, "ZOffset": 1}, burst=1),
        E("spark", {"Lifetime": ["range", 0.2, 0.4], "Speed": ["range", 14, 26], "SpreadAngle": ["v2", 180, 180],
                    "Size": ["seq", [[0, 0.5], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0.5]]],
                    "Color": ["colors", [[0, "#FFFFFF"], [1, "#FFD23F"]]], "Drag": 5, "LightEmission": 1, "LightInfluence": 0,
                    "Orientation": ["enum", "Enum.ParticleOrientation.VelocityParallel"]}, burst=10),
    ]},
    "dust": {"life": 1.2, "emitters": [
        E("puff", {"Lifetime": ["range", 0.5, 0.9], "Speed": ["range", 3, 7], "SpreadAngle": ["v2", 80, 80],
                   "Size": ["seq", [[0, 0.6], [1, 2.2]]], "Transparency": ["seq", [[0, 0.4], [1, 1]]],
                   "Color": ["colors", [[0, "#D4C5A9"], [1, "#B8A888"]]], "Drag": 4, "Acceleration": ["v3", 0, 1.5, 0],
                   "Rotation": ["range", 0, 360], "RotSpeed": ["range", -30, 30], "LightInfluence": 1,
                   "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, burst=8),
    ]},
    "pickup": {"life": 1.0, "emitters": [
        E("spark", {"Lifetime": ["range", 0.3, 0.6], "Speed": ["range", 5, 11], "SpreadAngle": ["v2", 180, 180],
                    "Size": ["seq", [[0, 0], [0.2, 0.7], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0.3]]],
                    "Color": ["colors", [[0, "#FFF3B0"], [1, "#FFD23F"]]], "Drag": 4, "Rotation": ["range", 0, 360],
                    "RotSpeed": ["range", -180, 180], "LightEmission": 1, "LightInfluence": 0}, burst=12),
    ]},
    "levelup": {"life": 2.0, "emitters": [
        E("ring", {"Lifetime": ["range", 0.5, 0.5], "Speed": ["range", 0, 0], "Size": ["seq", [[0, 1], [1, 9]]],
                   "Transparency": ["seq", [[0, 0], [1, 1]]], "Color": ["colors", [[0, "#FFF3B0"], [1, "#FFD23F"]]],
                   "LightEmission": 1, "LightInfluence": 0, "Orientation": ["enum", "Enum.ParticleOrientation.VelocityPerpendicular"],
                   "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, burst=1),
        E("spark", {"Lifetime": ["range", 0.8, 1.4], "Speed": ["range", 6, 12], "SpreadAngle": ["v2", 25, 25],
                    "Size": ["seq", [[0, 0], [0.2, 0.8], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0.2]]],
                    "Color": ["colors", [[0, "#FFFFFF"], [1, "#FFD23F"]]], "Drag": 1.5, "Rotation": ["range", 0, 360],
                    "RotSpeed": ["range", -120, 120], "LightEmission": 1, "LightInfluence": 0,
                    "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, burst=20),
    ]},
    "confetti": {"life": 3.5, "emitters": [
        E("square", {"Lifetime": ["range", 1.8, 3.0], "Speed": ["range", 18, 32], "SpreadAngle": ["v2", 35, 35],
                     "Size": ["seq", [[0, 0.35], [1, 0.35]]], "Transparency": ["seq", [[0, 0], [0.85, 0], [1, 1]]],
                     "Squash": ["seq", [[0, 0], [0.25, -0.8], [0.5, 0], [0.75, 0.8], [1, 0]]],
                     "Color": ["colors", [[0, col], [1, col]]], "Drag": 2.5, "Acceleration": ["v3", 0, -22, 0],
                     "Rotation": ["range", 0, 360], "RotSpeed": ["range", -360, 360], "LightInfluence": 0.3,
                     "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, burst=14)
        for col in ("#EF476F", "#FFD166", "#06D6A0", "#4CC9F0")]},
    "sparkle": {"life": 1.5, "emitters": [
        E("spark", {"Lifetime": ["range", 0.6, 1.2], "Speed": ["range", 0.5, 2], "SpreadAngle": ["v2", 180, 180],
                    "Size": ["seq", [[0, 0], [0.5, 0.6], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0]]],
                    "Color": ["colors", [[0, "#FFFFFF"], [1, "#BDE0FE"]]], "Rotation": ["range", 0, 360],
                    "RotSpeed": ["range", -60, 60], "LightEmission": 1, "LightInfluence": 0,
                    "Shape": ["enum", "Enum.ParticleEmitterShape.Sphere"]}, rate=8),
    ]},
    "fire": {"life": 1.5, "emitters": [
        E("puff", {"Lifetime": ["range", 0.5, 0.9], "Speed": ["range", 3, 6], "SpreadAngle": ["v2", 12, 12],
                   "Size": ["seq", [[0, 1.2], [0.4, 1.6], [1, 0.2]]], "Transparency": ["seq", [[0, 0.3], [0.7, 0.4], [1, 1]]],
                   "Color": ["colors", [[0, "#FFE66D"], [0.4, "#FF7B00"], [1, "#9D0208"]]], "Rotation": ["range", 0, 360],
                   "RotSpeed": ["range", -60, 60], "LightEmission": 0.9, "LightInfluence": 0,
                   "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, rate=18),
        E("spark", {"Lifetime": ["range", 0.6, 1.2], "Speed": ["range", 4, 9], "SpreadAngle": ["v2", 25, 25],
                    "Size": ["seq", [[0, 0.25], [1, 0]]], "Transparency": ["seq", [[0, 0], [1, 0.5]]],
                    "Color": ["colors", [[0, "#FFE66D"], [1, "#FF7B00"]]], "Acceleration": ["v3", 0, 3, 0],
                    "LightEmission": 1, "LightInfluence": 0, "EmissionDirection": ["enum", "Enum.NormalId.Top"]}, rate=5),
    ]},
    "smoke": {"life": 3.5, "emitters": [
        E("puff", {"Lifetime": ["range", 2.0, 3.2], "Speed": ["range", 2, 4], "SpreadAngle": ["v2", 15, 15],
                   "Size": ["seq", [[0, 1], [1, 5]]], "Transparency": ["seq", [[0, 0.6], [0.6, 0.8], [1, 1]]],
                   "Color": ["colors", [[0, "#6C757D"], [1, "#343A40"]]], "Drag": 0.5, "Rotation": ["range", 0, 360],
                   "RotSpeed": ["range", -25, 25], "LightInfluence": 1, "EmissionDirection": ["enum", "Enum.NormalId.Top"]},
          rate=6),
    ]},
    "heal": {"life": 1.6, "emitters": [
        E("soft", {"Lifetime": ["range", 0.8, 1.4], "Speed": ["range", 2, 4], "SpreadAngle": ["v2", 10, 10],
                   "Size": ["seq", [[0, 0], [0.3, 0.5], [1, 0]]], "Transparency": ["seq", [[0, 0.2], [1, 0.6]]],
                   "Color": ["colors", [[0, "#D8F3DC"], [1, "#52B788"]]], "LightEmission": 0.8, "LightInfluence": 0,
                   "Shape": ["enum", "Enum.ParticleEmitterShape.Cylinder"], "EmissionDirection": ["enum", "Enum.NormalId.Top"]},
          rate=14),
    ]},
}

EXAMPLE = {"effects": {"slime_splat": {"life": 1.0, "emitters": [
    {"burst": 14, "texture": "soft", "props": {
        "Lifetime": ["range", 0.4, 0.7], "Speed": ["range", 8, 16], "SpreadAngle": ["v2", 70, 70],
        "Size": ["seq", [[0, 0.6], [1, 0.1]]], "Transparency": ["seq", [[0, 0], [1, 0.3]]],
        "Color": ["colors", [[0, "#7CE38B"], [1, "#2FA84F"]]], "Acceleration": ["v3", 0, -40, 0],
        "EmissionDirection": ["enum", "Enum.NormalId.Top"]}}]}}}


def num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) > 1e6:
        raise ValueError("expected a number, got %r" % (v,))
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def rgb(hexstr):
    r, g, b, _ = R.colour(hexstr)
    return "Color3.fromRGB(%d, %d, %d)" % (round(r * 255), round(g * 255), round(b * 255))


def lua_value(prop, value):
    kind = PROPS[prop]
    if kind == "number":
        return num(value)
    if kind == "bool":
        if not isinstance(value, bool):
            raise ValueError("%s must be true or false" % prop)
        return "true" if value else "false"
    if not isinstance(value, list) or not value or value[0] != kind:
        raise ValueError('%s must be written as ["%s", ...], got %r' % (prop, kind, value))
    if kind == "range":
        if len(value) != 3 or value[1] > value[2]:
            raise ValueError("%s: [\"range\", min, max] with min <= max" % prop)
        return "NumberRange.new(%s, %s)" % (num(value[1]), num(value[2]))
    if kind in ("seq", "colors"):
        keys = value[1] if len(value) == 2 else None
        if not isinstance(keys, list) or len(keys) < 2 or keys[0][0] != 0 or keys[-1][0] != 1 \
                or any(a[0] >= b[0] for a, b in zip(keys, keys[1:])):
            raise ValueError("%s: needs 2 or more keypoints with times rising from 0 to 1" % prop)
        if len(keys) > 20:
            raise ValueError("%s: at most 20 keypoints" % prop)
        if kind == "seq":
            return "NumberSequence.new({ %s })" % ", ".join("NumberSequenceKeypoint.new(%s, %s)" % (num(t), num(v)) for t, v in keys)
        return "ColorSequence.new({ %s })" % ", ".join("ColorSequenceKeypoint.new(%s, %s)" % (num(t), rgb(c)) for t, c in keys)
    if kind == "v2":
        return "Vector2.new(%s, %s)" % (num(value[1]), num(value[2]))
    if kind == "v3":
        return "Vector3.new(%s, %s, %s)" % (num(value[1]), num(value[2]), num(value[3]))
    if kind == "enum":
        parts = str(value[1]).split(".")
        if len(parts) != 3 or parts[0] != "Enum" or not all(p.isidentifier() for p in parts):
            raise ValueError('%s: write the enum as ["enum", "Enum.Name.Item"]' % prop)
        return value[1]
    raise ValueError("unsupported prop kind for %s" % prop)


def check_effect(name, fx):
    if not name.isidentifier():
        raise ValueError("effect name %r: use letters, digits and _ only" % name)
    if not isinstance(fx.get("emitters"), list) or not fx["emitters"]:
        raise ValueError("%s: needs an \"emitters\" list" % name)
    if not 0.05 <= float(fx.get("life", 0)) <= 60:
        raise ValueError("%s: \"life\" (seconds until clean-up) must be between 0.05 and 60" % name)
    for e in fx["emitters"]:
        if ("burst" in e) == ("rate" in e):
            raise ValueError("%s: each emitter needs either \"burst\" (one-shot count) or \"rate\" (per second)" % name)
        if e.get("texture", "soft") not in TEXTURE_KEYS:
            raise ValueError("%s: texture must be one of %s" % (name, ", ".join(TEXTURE_KEYS)))
        n = e.get("burst", e.get("rate"))
        if not isinstance(n, (int, float)) or not 0 < n <= 500:
            raise ValueError("%s: burst/rate must be between 1 and 500" % name)
        for prop in e.get("props", {}):
            if prop not in PROPS:
                raise ValueError("%s: %s is not a ParticleEmitter property this tool sets. Allowed: %s"
                                 % (name, prop, ", ".join(sorted(PROPS))))
        # a rough cost signal: particles alive at once
        life = e.get("props", {}).get("Lifetime", ["range", 5, 10])[2]
        alive = n if "burst" in e else n * life
        e["_alive"] = alive


def module(effects):
    out = [
        "--!strict",
        "-- Generated by rbx_vfx.py (roblox-devkit). Effects: %s" % ", ".join(sorted(effects)),
        "-- Client-side: require from a LocalScript. The server only tells clients that something happened.",
        "",
        'local Debris = game:GetService("Debris")',
        'local Workspace = game:GetService("Workspace")',
        "",
        "-- Upload the PNGs made by `rbx_vfx.py textures` and put their asset ids here.",
        "-- An empty string keeps the engine's default particle texture.",
        "local TEXTURES: { [string]: string } = {",
    ]
    used = sorted({e.get("texture", "soft") for fx in effects.values() for e in fx["emitters"]})
    for key in used:
        out.append('\t%s = "",' % key)
    out += [
        "}",
        "",
        "type EmitterDef = { burst: number?, rate: number?, texture: string, props: { [string]: any } }",
        "type EffectDef = { life: number, emitters: { EmitterDef } }",
        "",
        "local EFFECTS: { [string]: EffectDef } = {",
    ]
    for name in sorted(effects):
        fx = effects[name]
        out.append("\t%s = {" % name)
        out.append("\t\tlife = %s," % num(float(fx["life"])))
        out.append("\t\temitters = {")
        for e in fx["emitters"]:
            head = "burst = %s" % num(e["burst"]) if "burst" in e else "rate = %s" % num(e["rate"])
            out.append('\t\t\t{ %s, texture = "%s", props = {' % (head, e.get("texture", "soft")))
            for prop in sorted(e.get("props", {})):
                out.append("\t\t\t\t%s = %s," % (prop, lua_value(prop, e["props"][prop])))
            out.append("\t\t\t} },")
        out.append("\t\t},")
        out.append("\t},")
    out += [
        "}",
        "",
        "local Effects = {}",
        "",
        "local function build(def: EffectDef, parent: Instance): { ParticleEmitter }",
        "\tlocal list = {}",
        "\tfor _, e in def.emitters do",
        '\t\tlocal emitter = Instance.new("ParticleEmitter")',
        "\t\temitter.Enabled = false",
        "\t\temitter.Rate = e.rate or 0",
        "\t\tlocal texture = TEXTURES[e.texture]",
        '\t\tif texture and texture ~= "" then',
        "\t\t\temitter.Texture = texture",
        "\t\tend",
        "\t\tfor prop, value in e.props do",
        "\t\t\t(emitter :: any)[prop] = value",
        "\t\tend",
        "\t\temitter.Parent = parent",
        "\t\ttable.insert(list, emitter)",
        "\tend",
        "\treturn list",
        "end",
        "",
        "-- Plays an effect once at a world position and removes it afterwards.",
        "-- Looping emitters (rate) run for `duration` seconds (default 0.5) and then fade out.",
        "function Effects.play(name: string, at: Vector3 | CFrame, duration: number?)",
        "\tlocal def = EFFECTS[name]",
        "\tif not def then",
        '\t\twarn(`Effects.play: no effect named "{name}"`)',
        "\t\treturn",
        "\tend",
        '\tlocal anchor = Instance.new("Attachment")',
        '\tanchor.Name = "Effect_" .. name',
        "\tanchor.Parent = Workspace.Terrain",
        '\tanchor.WorldCFrame = if typeof(at) == "CFrame" then at else CFrame.new(at)',
        "\tlocal emitters = build(def, anchor)",
        "\tlocal run = duration or 0.5",
        "\tlocal looping = false",
        "\t-- Emit on the next resumption point: an emitter created this instant may not draw a burst yet.",
        "\ttask.defer(function()",
        "\t\tfor i, emitter in emitters do",
        "\t\t\tlocal burst = def.emitters[i].burst",
        "\t\t\tif burst then",
        "\t\t\t\temitter:Emit(burst)",
        "\t\t\telse",
        "\t\t\t\temitter.Enabled = true",
        "\t\t\tend",
        "\t\tend",
        "\tend)",
        "\tfor _, e in def.emitters do",
        "\t\tif e.rate then",
        "\t\t\tlooping = true",
        "\t\tend",
        "\tend",
        "\tif looping then",
        "\t\ttask.delay(run, function()",
        "\t\t\tfor _, emitter in emitters do",
        "\t\t\t\temitter.Enabled = false",
        "\t\t\tend",
        "\t\tend)",
        "\tend",
        "\tDebris:AddItem(anchor, def.life + (if looping then run else 0))",
        "end",
        "",
        "-- Starts a looping effect on a part or attachment. Returns a function that stops it;",
        "-- particles already in the air finish before the emitters are removed.",
        "function Effects.attach(name: string, parent: BasePart | Attachment): () -> ()",
        "\tlocal def = EFFECTS[name]",
        "\tif not def then",
        '\t\twarn(`Effects.attach: no effect named "{name}"`)',
        "\t\treturn function() end",
        "\tend",
        "\tlocal emitters = build(def, parent)",
        "\tfor i, emitter in emitters do",
        "\t\tlocal burst = def.emitters[i].burst",
        "\t\tif burst then",
        "\t\t\ttask.defer(emitter.Emit, emitter, burst)",
        "\t\telse",
        "\t\t\temitter.Enabled = true",
        "\t\tend",
        "\tend",
        "\tlocal stopped = false",
        "\treturn function()",
        "\t\tif stopped then",
        "\t\t\treturn",
        "\t\tend",
        "\t\tstopped = true",
        "\t\tfor _, emitter in emitters do",
        "\t\t\temitter.Enabled = false",
        "\t\t\tDebris:AddItem(emitter, def.life)",
        "\t\tend",
        "\tend",
        "end",
        "",
        "function Effects.names(): { string }",
        "\tlocal list = {}",
        "\tfor name in EFFECTS do",
        "\t\ttable.insert(list, name)",
        "\tend",
        "\ttable.sort(list)",
        "\treturn list",
        "end",
        "",
        "return Effects",
        "",
    ]
    return "\n".join(out)


def textures(size=128):
    W = "#FFFFFF"
    star = []
    for i in range(8):
        a = math.radians(-90 + i * 45)
        r = 0.48 if i % 2 == 0 else 0.07
        star.append([0.5 + r * math.cos(a), 0.5 + r * math.sin(a)])
    specs = {
        "soft": [{"type": "circle", "cx": .5, "cy": .5, "r": .48, "fill": W, "soft": .48}],
        "spark": [{"type": "circle", "cx": .5, "cy": .5, "r": .3, "fill": "#FFFFFF66", "soft": .3},
                  {"type": "polygon", "points": star, "fill": W, "soft": .035}],
        "ring": [{"type": "arc", "cx": .5, "cy": .5, "r": .4, "start": 0, "end": 360, "width": .12, "fill": W, "soft": .06}],
        "puff": [{"type": "circle", "cx": cx, "cy": cy, "r": r, "fill": "#FFFFFFCC", "soft": r * 0.9}
                 for cx, cy, r in ((.5, .52, .34), (.34, .42, .22), (.66, .4, .24), (.4, .66, .22), (.64, .64, .2))],
        "square": [{"type": "rect", "cx": .5, "cy": .5, "w": .8, "h": .8, "radius": .06, "fill": W}],
    }
    return {k: R.render({"shapes": v}, size) for k, v in specs.items()}


def main():
    ap = argparse.ArgumentParser(description="Make a Luau particle-effects module and particle textures.")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("example-spec")
    m = sub.add_parser("make")
    m.add_argument("names", nargs="*")
    m.add_argument("--all", action="store_true")
    m.add_argument("--spec")
    m.add_argument("--out", required=True)
    t = sub.add_parser("textures")
    t.add_argument("--out", default="vfx")
    t.add_argument("--size", type=int, default=128)
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            for n in sorted(PRESETS):
                kind = "loop" if any("rate" in e for e in PRESETS[n]["emitters"]) else "one-shot"
                print("%-10s %s, %d emitter(s)" % (n, kind, len(PRESETS[n]["emitters"])))
            print("textures: " + ", ".join(TEXTURE_KEYS))
            print("props: " + ", ".join(sorted(PROPS)))
            return 0
        if a.cmd == "example-spec":
            print(json.dumps(EXAMPLE, indent=2))
            return 0
        if a.cmd == "textures":
            if a.size not in (32, 64, 128, 256, 512, 1024):
                sys.exit("--size must be a power of two from 32 to 1024")
            os.makedirs(a.out, exist_ok=True)
            for name, cv in textures(a.size).items():
                path = os.path.join(a.out, name + ".png")
                cv.save(path)
                print("%s  %dx%d" % (path, a.size, a.size))
            return 0
        if a.cmd == "make":
            effects = {}
            if a.spec:
                with open(a.spec, encoding="utf-8") as f:
                    data = json.load(f)
                effects.update(data.get("effects", data))
            for n in (sorted(PRESETS) if a.all else a.names):
                if n not in PRESETS:
                    sys.exit("no preset %r. Run `rbx_vfx.py list`, or describe your own with --spec." % n)
                effects[n] = json.loads(json.dumps(PRESETS[n]))
            if not effects:
                sys.exit("nothing to make: give preset names, --all or --spec FILE")
            for name, fx in effects.items():
                check_effect(name, fx)
            text = module(effects)
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
            print("%s  %d effect(s)" % (a.out, len(effects)))
            for name in sorted(effects):
                alive = sum(e["_alive"] for e in effects[name]["emitters"])
                note = "  (many particles at once: check it on a phone)" if alive > 120 else ""
                print("  %-10s about %d particles alive at peak%s" % (name, alive, note))
            return 0
    except (ValueError, KeyError, IndexError, TypeError, OSError) as e:
        sys.exit("error: %s" % e)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
