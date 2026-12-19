#!/usr/bin/env python3
"""rbx_modernize.py - mechanical, idempotent modernization of old Roblox Luau code.

Only rewrites that keep behaviour (or keep it close enough to be safe) are applied
automatically. Everything that needs a human decision goes on a MANUAL list.
Strings and comments are never touched.

Default is a dry run. Use --apply to write; each changed file gets a .bak copy
(an existing .bak is never overwritten, so the first original is kept).

Usage:
  rbx_modernize.py [paths...]           dry run: show what would change
  rbx_modernize.py --apply [paths...]   write changes (+ .bak backups)
  rbx_modernize.py --json               machine-readable report
"""
import argparse
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import mask, iter_files, read  # noqa: E402

BARE = r"(?<![\w.:])"

# (id, regex on masked code, replacement, description)
AUTO = [
    ("M001", re.compile(BARE + r"wait(\s*\()"), r"task.wait\1", "wait( -> task.wait("),
    ("M002", re.compile(BARE + r"spawn(\s*\()"), r"task.defer\1", "spawn( -> task.defer( (spawn also deferred; use task.spawn if you need it immediate)"),
    ("M003", re.compile(BARE + r"delay(\s*\()"), r"task.delay\1", "delay( -> task.delay("),
    ("M004", re.compile(r":connect(\s*\()"), r":Connect\1", ":connect -> :Connect"),
    ("M005", re.compile(r":disconnect(\s*\()"), r":Disconnect\1", ":disconnect -> :Disconnect"),
    ("M006", re.compile(BARE + r"unpack(\s*\()"), r"table.unpack\1", "unpack( -> table.unpack("),
    ("M007", re.compile(r"\bgame\s*\.\s*Workspace\b"), "workspace", "game.Workspace -> workspace"),
    ("M008", re.compile(r":isA(\s*\()"), r":IsA\1", ":isA -> :IsA"),
    ("M009", re.compile(r":findFirstChild(\s*\()"), r":FindFirstChild\1", ":findFirstChild -> :FindFirstChild"),
    ("M010", re.compile(r":(getChildren)(\s*\()"), r":GetChildren\2", ":getChildren -> :GetChildren"),
    ("M011", re.compile(r":clone(\s*\()"), r":Clone\1", ":clone -> :Clone"),
    ("M012", re.compile(r":destroy(\s*\()"), r":Destroy\1", ":destroy -> :Destroy"),
]

MANUAL = [
    ("X001", re.compile(r":Remove\s*\(\s*\)"), ":Remove() - use :Destroy(), or Parent = nil if the object is reused"),
    ("X002", re.compile(BARE + r"tick\s*\(\s*\)"), "tick() - os.clock() for durations, os.time()/DateTime for wall-clock time"),
    ("X003", re.compile(r"[Hh]umanoid\s*:\s*LoadAnimation"), "Humanoid:LoadAnimation - load on the Animator child"),
    ("X004", re.compile(r"^\s*while\s+(task\.)?wait\s*\("), "while wait() do - replace polling with events or Heartbeat"),
    ("X005", re.compile(r"Body(Velocity|Gyro|Position|Force|AngularVelocity|Thrust)\b"), "BodyMover - rebuild with LinearVelocity/AlignOrientation/... constraints"),
    ("X006", re.compile(r"table\.getn\s*\("), "table.getn - use #t"),
    ("X007", re.compile(BARE + r"(loadstring|getfenv|setfenv)\s*\("), "loadstring/getfenv/setfenv - remove; check for backdoor"),
    ("X008", re.compile(BARE + r"require\s*\(\s*\d{5,}"), "require(assetId) - vendor the module; check for backdoor"),
    ("X009", re.compile(r"Instance\.new\s*\([^,()]+,\s*[^)]"), "Instance.new(class, parent) - set Parent after properties"),
    ("X010", re.compile(r"\bFilteringEnabled\b"), "FilteringEnabled - always on; remove the check"),
    ("X011", re.compile(r":(SetPrimaryPartCFrame|GetPrimaryPartCFrame)\s*\("), "SetPrimaryPartCFrame - use Model:PivotTo / GetPivot"),
    ("X013", re.compile(r"\bLoadLibrary\s*\("), "LoadLibrary - removed; rewrite"),
    ("X014", re.compile(r":(GetMouse)\s*\("), "Player:GetMouse - prefer UserInputService/ContextActionService (works on touch/gamepad)"),
]


def process(path, apply):
    src = read(path)
    code = mask(src)[0]
    applied, manual = [], []
    # Apply on masked code, then splice edits back into the original text by position.
    edits = []
    # If the file defines its own wait/spawn/delay/unpack, leave those calls alone.
    own = set(re.findall(r"\b(?:local\s+function|function|local)\s+(wait|spawn|delay|unpack)\b", code))
    guard = {"M001": "wait", "M002": "spawn", "M003": "delay", "M006": "unpack"}
    for rid, rx, rep, desc in AUTO:
        if guard.get(rid) in own:
            manual.append({"id": rid, "line": 1, "note": "file defines its own %s(); %s not applied" % (guard[rid], desc)})
            continue
        for m in rx.finditer(code):
            if any(not (m.end() <= a or m.start() >= b) for a, b, _ in edits):
                continue
            new = m.expand(rep)
            edits.append((m.start(), m.end(), new))
            applied.append({"id": rid, "line": code.count("\n", 0, m.start()) + 1, "change": desc})
    lines = code.split("\n")
    for rid, rx, desc in MANUAL:
        for i, ln in enumerate(lines, 1):
            if rx.search(ln):
                manual.append({"id": rid, "line": i, "note": desc})
    if edits:
        edits.sort()
        out, last = [], 0
        for a, b, new in edits:
            out.append(src[last:a])
            out.append(new)
            last = b
        out.append(src[last:])
        new_src = "".join(out)
        if apply and new_src != src:
            bak = path + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new_src)
    return applied, manual


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    report = []
    for p in iter_files(a.paths):
        applied, manual = process(p, a.apply)
        if applied or manual:
            report.append({"file": p, "auto": applied, "manual": manual})
    if a.json:
        print(json.dumps(report, indent=1))
        return 0
    n_auto = sum(len(r["auto"]) for r in report)
    n_man = sum(len(r["manual"]) for r in report)
    mode = "APPLIED" if a.apply else "DRY RUN (use --apply to write, .bak backups are made)"
    print("rbx_modernize: %s - %d automatic fixes, %d manual items in %d files" % (mode, n_auto, n_man, len(report)))
    for r in report:
        print("\n" + r["file"])
        for x in r["auto"]:
            print("  L%-4d auto   %s" % (x["line"], x["change"]))
        for x in r["manual"]:
            print("  L%-4d MANUAL %s" % (x["line"], x["note"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
