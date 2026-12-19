#!/usr/bin/env python3
"""Check the plugin's own skills against the Roblox API dump (dev tool, needs the dump).

1. Every `Class:Method` / `Class.Member` / `Enum.X.Y` written in backticks in skills, agents
   and docs must exist (when Class is a real engine class).
2. Every ```lua code block must pass `rbx_api check` and have no high lint findings
   other than the ones a "bad example" is meant to show.
Exit code 1 when something is wrong.  Usage: python3 tools/check_skill_apis.py
"""
import glob
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rbx_api  # noqa: E402

api = rbx_api.load()
files = sorted(glob.glob(os.path.join(ROOT, "skills", "**", "*.md"), recursive=True) + glob.glob(os.path.join(ROOT, "agents", "*.md"))
               + glob.glob(os.path.join(ROOT, "docs", "*.md")) + glob.glob(os.path.join(ROOT, "studio-skills", "*.md")))
bad = 0
INTENTIONAL = {("Player", "GetCoins"), ("Humanoid", "OnDamaged")}  # examples of invented APIs in anti-slop.md
seen = set()
ALIAS = {"workspace": "Workspace", "game": "DataModel", "Stats": "Stats", "humanoid": "Humanoid", "player": "Player"}
for f in files:
    text = open(f, encoding="utf-8").read()
    for m in re.finditer(r"`([A-Za-z]\w*)([:.])(\w+)(?:\(\)?[^`]*)?`", text):
        cls, sep, member = ALIAS.get(m.group(1), m.group(1)), m.group(2), m.group(3)
        if cls not in api.classes or (cls, member) in seen or (cls, member) in INTENTIONAL:
            continue
        seen.add((cls, member))
        mem, _ = api.member(cls, member)
        if not mem:
            if sep == "." and member[:1].isupper() and member in api.classes:
                continue  # a child instance path such as ReplicatedStorage.Shared
            if sep == "." and not member[:1].isupper():
                continue
            # a dotted name may be a child instance (ReplicatedStorage.Remotes): only methods are certain
            level = "ERROR" if sep == ":" else "check"
            print("%s %s: `%s%s%s` - %s has no such member%s" % (level, os.path.relpath(f, ROOT), m.group(1), sep, member, cls,
                                                               " (did you mean %s?)" % ", ".join(api.suggest(cls, member)) if api.suggest(cls, member) else ""))
            bad += level == "ERROR"
        elif "Deprecated" in api.tags(mem) and "deprecated" not in text[max(0, m.start() - 200):m.end() + 200].lower() \
                and "legacy" not in text[max(0, m.start() - 200):m.end() + 200].lower() and "->" not in text[m.end():m.end() + 6]:
            print("note  %s: `%s%s%s` is deprecated" % (os.path.relpath(f, ROOT), m.group(1), sep, member))
    for m in re.finditer(r"`Enum\.(\w+)\.(\w+)`", text):
        r = api.verify("Enum.%s.%s" % m.groups())
        if not r["exists"]:
            print("ERROR %s: `Enum.%s.%s` - %s" % ((os.path.relpath(f, ROOT),) + m.groups() + (r["reason"],)))
            bad += 1
    for i, block in enumerate(re.findall(r"```lua\n(.*?)```", text, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".luau", delete=False) as tmp:
            tmp.write(block)
        for x in api.check_file(tmp.name):
            if x["id"] != "API006":
                print("ERROR %s code block %d line %d: %s" % (os.path.relpath(f, ROOT), i + 1, x["line"], x["message"]))
                bad += 1
        os.unlink(tmp.name)
print("checked %d files, %d distinct API references, %d errors" % (len(files), len(seen), bad))
sys.exit(1 if bad else 0)
