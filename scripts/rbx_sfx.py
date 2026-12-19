#!/usr/bin/env python3
"""Make game sound effects from code: retro-style synthesised WAV files. Standard library only.

    rbx_sfx.py list
    rbx_sfx.py make coin jump hit --out assets/sfx
    rbx_sfx.py make --all --out assets/sfx
    rbx_sfx.py make hit --variations 4 --seed 7 --out assets/sfx     # hit_1.wav .. hit_4.wav, slightly different
    rbx_sfx.py make --spec my_sound.json --out assets/sfx
    rbx_sfx.py example-spec
    rbx_sfx.py info assets/sfx/coin.wav

A sound is one or more layers. Each layer is an oscillator (sine, square, triangle, saw, noise) with a pitch
slide, an envelope and optional vibrato, pitch jump and low-pass filter. Output: 16-bit mono WAV, 44.1 kHz.

These are synthesised effects (UI, pickups, hits, jumps, 8-bit style), not recordings or music. Nobody has
listened to the result until a person does: play the files before uploading. Uploading to Roblox (Asset
Manager or Creator Dashboard) is a separate step with moderation and a monthly quota.
"""
import argparse
import json
import math
import os
import random
import struct
import sys
import wave

RATE = 44100

DEFAULTS = {
    "wave": "sine", "freq": 440.0, "freq_end": None, "duration": 0.2, "delay": 0.0, "volume": 1.0,
    "attack": 0.005, "hold": 0.0, "curve": 2.0,          # envelope: rise, stay, then fall with this curve
    "duty": 0.5,                                          # square wave only
    "vibrato_depth": 0.0, "vibrato_rate": 8.0,
    "jump_at": None, "jump_mult": 1.5,                    # pitch jump (the classic coin sound)
    "lowpass": None, "lowpass_end": None,                 # cutoff in Hz, optional sweep
}
WAVES = ("sine", "square", "triangle", "saw", "noise")


def L(**kw):
    return kw


PRESETS = {
    "coin": [L(wave="square", freq=988, duration=0.38, jump_at=0.07, jump_mult=1.335, duty=0.5, curve=2.5, volume=0.8)],
    "pickup": [L(wave="sine", freq=620, freq_end=1240, duration=0.13, curve=1.5)],
    "jump": [L(wave="square", freq=280, freq_end=620, duration=0.22, duty=0.3, curve=1.5, volume=0.8)],
    "hit": [L(wave="noise", freq=900, freq_end=180, duration=0.14, curve=2.0, lowpass=3200),
            L(wave="sine", freq=190, freq_end=55, duration=0.16, curve=1.5)],
    "laser": [L(wave="saw", freq=1500, freq_end=180, duration=0.24, curve=1.2, lowpass=6000, volume=0.8)],
    "explosion": [L(wave="noise", freq=500, freq_end=40, duration=0.9, curve=1.6, lowpass=2200, lowpass_end=180),
                  L(wave="sine", freq=95, freq_end=28, duration=0.6, curve=1.3)],
    "powerup": [L(wave="square", freq=330, freq_end=990, duration=0.55, duty=0.4, vibrato_depth=0.04,
                  vibrato_rate=14, curve=1.2, volume=0.8)],
    "click": [L(wave="sine", freq=1250, freq_end=850, duration=0.045, attack=0.001, curve=1.5)],
    "hover": [L(wave="sine", freq=720, freq_end=760, duration=0.035, attack=0.004, volume=0.5)],
    "pop": [L(wave="sine", freq=380, freq_end=920, duration=0.08, attack=0.002, curve=1.2)],
    "error": [L(wave="square", freq=196, duration=0.11, duty=0.5, curve=0.8, volume=0.7),
              L(wave="square", freq=147, duration=0.2, delay=0.13, duty=0.5, curve=0.9, volume=0.7)],
    "success": [L(wave="triangle", freq=523.25, duration=0.16, curve=1.2),
                L(wave="triangle", freq=659.25, duration=0.16, delay=0.08, curve=1.2),
                L(wave="triangle", freq=783.99, duration=0.32, delay=0.16, curve=1.6)],
    "levelup": [L(wave="square", freq=523.25, duration=0.12, duty=0.4, curve=1.0, volume=0.7),
                L(wave="square", freq=659.25, duration=0.12, delay=0.1, duty=0.4, curve=1.0, volume=0.7),
                L(wave="square", freq=783.99, duration=0.12, delay=0.2, duty=0.4, curve=1.0, volume=0.7),
                L(wave="square", freq=1046.5, duration=0.5, delay=0.3, duty=0.4, vibrato_depth=0.015, curve=1.8, volume=0.7),
                L(wave="triangle", freq=261.63, duration=0.8, curve=1.5, volume=0.5)],
    "whoosh": [L(wave="noise", freq=4000, duration=0.38, attack=0.16, curve=1.4, lowpass=400, lowpass_end=4200)],
    "footstep": [L(wave="noise", freq=420, freq_end=120, duration=0.075, attack=0.002, curve=1.6, lowpass=1100),
                 L(wave="sine", freq=110, freq_end=60, duration=0.06, volume=0.5)],
    "splash": [L(wave="noise", freq=3000, freq_end=600, duration=0.45, attack=0.01, curve=1.8, lowpass=5000, lowpass_end=700)],
    "heal": [L(wave="sine", freq=440, freq_end=880, duration=0.5, attack=0.05, vibrato_depth=0.02, vibrato_rate=6, curve=1.4),
             L(wave="sine", freq=660, freq_end=1320, duration=0.5, delay=0.06, attack=0.05, curve=1.4, volume=0.5)],
}

EXAMPLE = {
    "name": "slime_squish",
    "layers": [
        {"wave": "sine", "freq": 260, "freq_end": 90, "duration": 0.18, "curve": 1.4},
        {"wave": "noise", "freq": 700, "freq_end": 200, "duration": 0.1, "lowpass": 1500, "volume": 0.4},
    ],
}


def check_layer(layer):
    unknown = set(layer) - set(DEFAULTS)
    if unknown:
        raise ValueError("unknown layer field(s): %s. Fields: %s" % (", ".join(sorted(unknown)), ", ".join(DEFAULTS)))
    p = dict(DEFAULTS, **layer)
    if p["wave"] not in WAVES:
        raise ValueError("wave must be one of %s" % ", ".join(WAVES))
    if not 0.005 <= float(p["duration"]) <= 10:
        raise ValueError("duration must be between 0.005 and 10 seconds")
    if not 0 <= float(p["delay"]) <= 10:
        raise ValueError("delay must be between 0 and 10 seconds")
    for k in ("freq", "freq_end", "lowpass", "lowpass_end"):
        if p[k] is not None and not 10 <= float(p[k]) <= 20000:
            raise ValueError("%s must be between 10 and 20000 Hz" % k)
    return p


def render_layer(p, rng):
    n = max(1, int(p["duration"] * RATE))
    f0 = float(p["freq"])
    f1 = float(p["freq_end"]) if p["freq_end"] else f0
    attack = max(1, int(min(p["attack"], p["duration"] * 0.9) * RATE))
    hold = int(min(p["hold"], max(0.0, p["duration"] - p["attack"])) * RATE)
    fall = max(1, n - attack - hold)
    lp0 = p["lowpass"]
    lp1 = p["lowpass_end"] or lp0
    out = [0.0] * n
    phase, noise, lp_state = 0.0, rng.uniform(-1, 1), 0.0
    for i in range(n):
        t = i / float(RATE)
        u = i / float(n)
        f = f0 * (f1 / f0) ** u                                  # exponential slide: sounds even to the ear
        if p["jump_at"] is not None and t >= p["jump_at"]:
            f *= p["jump_mult"]
        if p["vibrato_depth"]:
            f *= 1.0 + p["vibrato_depth"] * math.sin(2 * math.pi * p["vibrato_rate"] * t)
        phase += f / RATE
        if phase >= 1.0:
            phase -= math.floor(phase)
            noise = rng.uniform(-1, 1)                           # sample-and-hold noise: pitch follows freq
        w = p["wave"]
        if w == "sine":
            s = math.sin(2 * math.pi * phase)
        elif w == "square":
            s = 1.0 if phase < p["duty"] else -1.0
        elif w == "triangle":
            s = 4.0 * abs(phase - 0.5) - 1.0
        elif w == "saw":
            s = 2.0 * phase - 1.0
        else:
            s = noise
        if lp0:
            cutoff = lp0 * (lp1 / lp0) ** u
            alpha = 1.0 - math.exp(-2 * math.pi * cutoff / RATE)
            lp_state += alpha * (s - lp_state)
            s = lp_state
        if i < attack:
            env = i / float(attack)
        elif i < attack + hold:
            env = 1.0
        else:
            env = max(0.0, 1.0 - (i - attack - hold) / float(fall)) ** p["curve"]
        out[i] = s * env * p["volume"]
    return out


def render(layers, seed=0, jitter=0.0):
    rng = random.Random(seed)
    checked = [check_layer(l) for l in layers]
    if not checked:
        raise ValueError("a sound needs at least one layer")
    if jitter:
        pitch = 1.0 + rng.uniform(-jitter, jitter)
        for p in checked:
            p["freq"] = max(10.0, min(20000.0, p["freq"] * pitch * (1.0 + rng.uniform(-jitter, jitter) * 0.3)))
            if p["freq_end"]:
                p["freq_end"] = max(10.0, min(20000.0, p["freq_end"] * pitch))
            p["duration"] = max(0.005, p["duration"] * (1.0 + rng.uniform(-jitter, jitter)))
    total = max(int((p["delay"] + p["duration"]) * RATE) for p in checked) + 1
    mix = [0.0] * total
    for p in checked:
        start = int(p["delay"] * RATE)
        for i, s in enumerate(render_layer(p, rng)):
            mix[start + i] += s
    fade = min(len(mix), int(0.004 * RATE))                      # no click at the end
    for i in range(fade):
        mix[len(mix) - 1 - i] *= i / float(fade)
    peak = max(abs(s) for s in mix) or 1.0
    gain = 0.89 / peak                                           # about -1 dBFS
    return [s * gain for s in mix]


def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples))


def info(path):
    with wave.open(path, "rb") as w:
        n, rate, ch, width = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    out = {"file": path, "seconds": round(n / float(rate), 3), "rate": rate, "channels": ch, "bits": width * 8,
           "bytes": os.path.getsize(path)}
    if width == 2 and n:
        vals = struct.unpack("<%dh" % (n * ch), raw)
        peak = max(abs(v) for v in vals) / 32767.0
        rms = math.sqrt(sum(v * v for v in vals) / float(len(vals))) / 32767.0
        crossings = sum(1 for a, b in zip(vals, vals[1:]) if (a < 0) != (b < 0))
        out.update(peak=round(peak, 3), rms=round(rms, 3), silent=peak < 0.01,
                   rough_pitch_hz=int(crossings / 2.0 / (n / float(rate))) if n else 0)
    problems = []
    if out["seconds"] >= 420:
        problems.append("7 minutes or longer")
    if out["bytes"] >= 20 * 1024 * 1024:
        problems.append("20 MB or larger")
    if rate > 48000:
        problems.append("sample rate above 48 kHz")
    out["upload_problems"] = problems
    return out


def load_specs(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    specs = data if isinstance(data, list) else data.get("sounds", [data])
    for s in specs:
        if not isinstance(s, dict) or not s.get("name") or not isinstance(s.get("layers"), list):
            raise ValueError('each sound needs "name" and a "layers" list')
        if not all(c.isalnum() or c == "_" for c in s["name"]):
            raise ValueError("sound name %r: use letters, digits and _ only" % s["name"])
    return specs


def main():
    ap = argparse.ArgumentParser(description="Synthesise game sound effects as WAV files.")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("example-spec")
    m = sub.add_parser("make")
    m.add_argument("names", nargs="*")
    m.add_argument("--all", action="store_true")
    m.add_argument("--spec")
    m.add_argument("--variations", type=int, default=1)
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--out", default="sfx")
    m.add_argument("--json", action="store_true")
    i = sub.add_parser("info")
    i.add_argument("files", nargs="+")
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            print("presets: " + ", ".join(sorted(PRESETS)))
            print("layer fields: " + ", ".join("%s=%s" % kv for kv in DEFAULTS.items()))
            return 0
        if a.cmd == "example-spec":
            print(json.dumps(EXAMPLE, indent=2))
            return 0
        if a.cmd == "info":
            for f in a.files:
                print(json.dumps(info(f)))
            return 0
        if a.cmd == "make":
            specs = load_specs(a.spec) if a.spec else []
            for n in (sorted(PRESETS) if a.all else a.names):
                if n not in PRESETS:
                    sys.exit("no preset %r. Run `rbx_sfx.py list`, or describe your own with --spec." % n)
                specs.append({"name": n, "layers": PRESETS[n]})
            if not specs:
                sys.exit("nothing to make: give preset names, --all or --spec FILE")
            if not 1 <= a.variations <= 16:
                sys.exit("--variations must be between 1 and 16")
            os.makedirs(a.out, exist_ok=True)
            report = []
            for s in specs:
                for v in range(a.variations):
                    name = s["name"] if a.variations == 1 else "%s_%d" % (s["name"], v + 1)
                    path = os.path.join(a.out, name + ".wav")
                    write_wav(path, render(s["layers"], seed=a.seed + v, jitter=0.0 if a.variations == 1 else 0.08))
                    report.append(info(path))
            if a.json:
                print(json.dumps(report, indent=2))
            else:
                for r in report:
                    print("%s  %.2fs  peak %.2f  rms %.2f%s" % (r["file"], r["seconds"], r["peak"], r["rms"],
                                                               "  SILENT" if r["silent"] else ""))
                print("Synthesised, not listened to: play the files before uploading.")
            return 0
    except (ValueError, OSError, wave.Error) as e:
        sys.exit("error: %s" % e)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
