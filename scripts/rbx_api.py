#!/usr/bin/env python3
"""rbx_api.py - check Roblox engine APIs against the real API dump, so invented or
deprecated APIs are caught before they reach Studio.

The dump is downloaded once and cached (refreshed after 7 days): first from Roblox's
own CDN, then from the Roblox-Client-Tracker mirror on GitHub. Set RBX_API_DUMP to a
local JSON file to work offline. Cache: $CLAUDE_PLUGIN_DATA, else ~/.cache/roblox-devkit.

Usage:
  rbx_api.py lookup Humanoid                 class summary (members grouped, tags)
  rbx_api.py lookup Humanoid LoadAnimation   one member: signature, tags, security
  rbx_api.py verify Humanoid:LoadAnimation Player:GetCoins Enum.KeyCode.E
  rbx_api.py search "prediction"             classes, members and enums by name
  rbx_api.py check [paths...]                scan Luau files for APIs that do not exist
  rbx_api.py version                         dump version and cache age
Add --json for machine output, --refresh to re-download.

`check` only reports what it can prove from the code:
  API001 unknown service in GetService("X")        API005 unknown Enum or EnumItem
  API002 unknown class in Instance.new/IsA/...     API006 deprecated method on a service
  API003 Instance.new on a class that cannot be created
  API004 method that does not exist on a service variable (local X = game:GetService("X"))
  API007 member without Simulation Access used inside a BindToSimulation function
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import mask, iter_files, read  # noqa: E402

# setup.rbxcdn.com/versionQTStudio is frozen on an old Studio build: its dump lacks
# hundreds of current classes and members. clientsettings gives the live build.
OFFICIAL_VERSION = "https://clientsettings.roblox.com/v2/client-version/WindowsStudio64"
OFFICIAL_DUMP = "https://setup.rbxcdn.com/%s-API-Dump.json"
MIRROR_DUMP = "https://raw.githubusercontent.com/MaximumADHD/Roblox-Client-Tracker/roblox/Mini-API-Dump.json"
MAX_AGE = 7 * 24 * 3600
# A current dump has ~980 classes (Studio 0.751, Dec 2026). Far fewer means an old or
# truncated dump, which would flag real APIs as invented: refuse it.
MIN_CLASSES = 850


def _check_dump(raw):
    """Parse a downloaded dump; raise ValueError when it is not JSON or looks stale."""
    data = json.loads(raw)
    n = len(data.get("Classes") or [])
    if n < MIN_CLASSES:
        raise ValueError("dump has only %d classes (expected %d+): old or incomplete" % (n, MIN_CLASSES))
    return data
# Luau/engine datatypes and libraries are not in the class dump: they cannot be verified here.
DATATYPES = {"Vector3", "Vector2", "CFrame", "Color3", "UDim", "UDim2", "DateTime", "TweenInfo", "Random", "Ray", "Rect",
             "Region3", "NumberRange", "NumberSequence", "ColorSequence", "BrickColor", "Font", "RaycastParams",
             "OverlapParams", "RaycastResult", "PathWaypoint", "Vector3int16", "Vector2int16", "PhysicalProperties",
             "RBXScriptSignal", "RBXScriptConnection", "Instance", "Enum", "SharedTable", "buffer", "task", "math",
             "string", "table", "os", "utf8", "bit32", "coroutine", "debug", "vector"} - {"Instance", "Enum"}


def cache_dir():
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".cache", "roblox-devkit")
    os.makedirs(d, exist_ok=True)
    return d


def _get(url, timeout=30):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "roblox-devkit"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def download():
    """Return (bytes, parsed, source) or raise RuntimeError with both failures."""
    errors = []
    try:
        info = json.loads(_get(OFFICIAL_VERSION, 15))
        ver = str(info.get("clientVersionUpload", ""))
        if re.match(r"^version-[0-9a-f]+$", ver):
            raw = _get(OFFICIAL_DUMP % ver, 60)
            return raw, _check_dump(raw), "setup.rbxcdn.com (%s, Studio %s)" % (ver, info.get("version", "?"))
        errors.append("unexpected version answer from Roblox clientsettings")
    except Exception as e:
        errors.append("Roblox CDN: %s" % e)
    try:
        raw = _get(MIRROR_DUMP, 60)
        return raw, _check_dump(raw), "Roblox-Client-Tracker mirror"
    except Exception as e:
        errors.append("GitHub mirror: %s" % e)
    raise RuntimeError("could not download the API dump (" + "; ".join(errors) + ")")


class Api:
    def __init__(self, data, source="", age=0):
        self.source, self.age = source, age
        self.version = data.get("Version")
        self.classes = {c["Name"]: c for c in data.get("Classes", [])}
        self.enums = {e["Name"]: {i["Name"] for i in e.get("Items", [])} for e in data.get("Enums", [])}
        self._low = {k.lower(): k for k in self.classes}
        # member names by Simulation Access (for Server Authority code)
        self.sim_ok, self.sim_known = set(), set()
        for c in self.classes.values():
            for m in c.get("Members", []):
                if m.get("MemberType") in ("Function", "Property"):
                    self.sim_known.add(m["Name"])
                    if m.get("SimulationAccess"):
                        self.sim_ok.add(m["Name"])

    # ---- queries
    def chain(self, name):
        out = []
        while name in self.classes and name not in out:
            out.append(name)
            name = self.classes[name].get("Superclass", "")
        return out

    def member(self, cls, name):
        """(member, defining class) or (None, None). Case-sensitive."""
        for c in self.chain(cls):
            for m in self.classes[c].get("Members", []):
                if m["Name"] == name:
                    return m, c
        return None, None

    def suggest(self, cls, name, n=3):
        import difflib
        names = sorted({m["Name"] for c in self.chain(cls) for m in self.classes[c].get("Members", [])})
        return difflib.get_close_matches(name, names, n=n, cutoff=0.6)

    def suggest_class(self, name, n=3):
        import difflib
        return difflib.get_close_matches(name, list(self.classes), n=n, cutoff=0.7)

    @staticmethod
    def tags(obj):
        return [t for t in obj.get("Tags", []) if isinstance(t, str)]

    @staticmethod
    def preferred(obj):
        for t in obj.get("Tags", []):
            if isinstance(t, dict) and t.get("PreferredDescriptorName"):
                return t["PreferredDescriptorName"]
        return None

    @staticmethod
    def type_name(t):
        if isinstance(t, list):
            return "(" + ", ".join(Api.type_name(x) for x in t) + ")"
        if isinstance(t, dict):
            return t.get("Name", "?")
        return str(t)

    def signature(self, cls, m):
        kind = m["MemberType"]
        if kind == "Property":
            return "%s.%s: %s" % (cls, m["Name"], self.type_name(m.get("ValueType")))
        params = ", ".join("%s: %s%s" % (p["Name"], self.type_name(p.get("Type")), "?" if "Default" in p else "")
                           for p in m.get("Parameters", []))
        if kind == "Event":
            return "%s.%s(%s)  [event]" % (cls, m["Name"], params)
        if kind == "Callback":
            return "%s.%s = function(%s)  [callback]" % (cls, m["Name"], params)
        return "%s:%s(%s) -> %s" % (cls, m["Name"], params, self.type_name(m.get("ReturnType")))

    def describe_member(self, cls, name):
        m, owner = self.member(cls, name)
        if not m:
            return None
        sec = m.get("Security")
        sec = sec if isinstance(sec, str) else "/".join(sorted(set(sec.values()))) if isinstance(sec, dict) else "None"
        return {"class": cls, "defined_on": owner, "name": name, "kind": m["MemberType"],
                "signature": self.signature(owner, m), "tags": self.tags(m),
                "deprecated": "Deprecated" in self.tags(m),
                "use_instead": self.preferred(m) if self.preferred(m) != name else None,
                "security": sec, "scriptable": sec in ("None", "None/None"),
                "thread_safety": m.get("ThreadSafety"), "simulation_access": bool(m.get("SimulationAccess"))}

    def verify(self, ref):
        """ref: 'Class:Method', 'Class.Member', 'Enum.Name.Item', 'Enum.Name' or 'Class'."""
        ref = ref.strip()
        m = re.match(r"^Enum\.(\w+)(?:\.(\w+))?$", ref)
        if m:
            en, item = m.group(1), m.group(2)
            if en not in self.enums:
                return {"ref": ref, "exists": False, "reason": "no Enum named %s" % en}
            if item and item not in self.enums[en]:
                import difflib
                return {"ref": ref, "exists": False, "reason": "Enum.%s has no item %s" % (en, item),
                        "did_you_mean": difflib.get_close_matches(item, sorted(self.enums[en]), n=3, cutoff=0.6)}
            return {"ref": ref, "exists": True, "kind": "EnumItem" if item else "Enum"}
        m = re.match(r"^(\w+)(?:[:.](\w+))?$", ref)
        if not m:
            return {"ref": ref, "exists": False, "reason": "could not parse (use Class:Method, Class.Member or Enum.Name.Item)"}
        cls, name = m.group(1), m.group(2)
        if cls in DATATYPES:
            return {"ref": ref, "exists": True, "kind": "datatype or library (not covered by the API dump: check the docs for its members)"}
        if cls not in self.classes:
            return {"ref": ref, "exists": False, "reason": "no class named %s" % cls, "did_you_mean": self.suggest_class(cls)}
        if not name:
            c = self.classes[cls]
            return {"ref": ref, "exists": True, "kind": "Class", "tags": self.tags(c), "superclass": c.get("Superclass")}
        d = self.describe_member(cls, name)
        if not d:
            return {"ref": ref, "exists": False, "reason": "%s has no member %s" % (cls, name),
                    "did_you_mean": self.suggest(cls, name)}
        d.update({"ref": ref, "exists": True})
        if not d["scriptable"]:
            d["warning"] = "not callable from game scripts (security: %s)" % d["security"]
        return d

    def search(self, query, limit=40):
        q = query.lower()
        out = []
        for cn, c in self.classes.items():
            if q in cn.lower():
                out.append({"kind": "Class", "name": cn, "tags": self.tags(c)})
            for m in c.get("Members", []):
                if q in m["Name"].lower():
                    out.append({"kind": m["MemberType"], "name": "%s.%s" % (cn, m["Name"]), "tags": self.tags(m)})
        for en, items in self.enums.items():
            if q in en.lower():
                out.append({"kind": "Enum", "name": "Enum." + en, "tags": []})
        out.sort(key=lambda x: (x["name"].lower() != q, "Deprecated" in x["tags"], len(x["name"])))
        return out[:limit]

    def class_summary(self, cls):
        if cls not in self.classes:
            return None
        c = self.classes[cls]
        groups = {"Property": [], "Function": [], "Event": [], "Callback": []}
        for m in c.get("Members", []):
            sec = m.get("Security")
            ok = sec == "None" or (isinstance(sec, dict) and set(sec.values()) == {"None"})
            if ok:
                groups[m["MemberType"]].append(m["Name"] + (" (deprecated)" if "Deprecated" in self.tags(m) else ""))
        return {"name": cls, "inherits": self.chain(cls)[1:], "tags": self.tags(c),
                "creatable": "NotCreatable" not in self.tags(c), "service": "Service" in self.tags(c),
                "members": {k: sorted(v) for k, v in groups.items() if v}}

    # ---- code check
    def check_file(self, path):
        src = read(path)
        code = mask(src, keep_strings=True)[0]
        blank = mask(src)[0]
        out = []

        def line_of(pos):
            return code.count("\n", 0, pos) + 1

        def add(pos, rid, msg, hint=None):
            out.append({"file": path, "line": line_of(pos), "id": rid, "message": msg, "hint": hint})
        services = {}
        for m in re.finditer(r"\bgame\s*[:.]\s*GetService\s*\(\s*(?:game\s*,\s*)?\"(\w+)\"\s*\)", code):
            if blank[m.start():m.start() + 10] != code[m.start():m.start() + 10]:
                continue
            name = m.group(1)
            if name not in self.classes:
                add(m.start(), "API001", "GetService(\"%s\"): no such service" % name, self.suggest_class(name))
        # A variable counts as a service only when the whole statement is the GetService call
        # (not `GetService("X").Child` or `:Method()`), and the name is declared once in the file.
        for m in re.finditer(r"local\s+(\w+)(?:\s*:\s*\w+)?\s*=\s*game\s*:\s*GetService\s*\(\s*\"(\w+)\"\s*\)"
                             r"(?=[ \t]*(?:\r?\n|$|;|::))", code):
            if m.group(2) in self.classes:
                services[m.group(1)] = m.group(2)
        for var in list(services):
            declared = len(re.findall(r"\blocal\s+(?:[\w\s,]*,\s*)?" + re.escape(var) + r"\b", blank))
            assigned = len(re.findall(r"(?<![\w.:])" + re.escape(var) + r"\s*=(?!=)", blank))
            if declared != 1 or assigned != 1:
                del services[var]
        for m in re.finditer(r"(Instance\.new|:\s*IsA|:\s*FindFirstChildOfClass|:\s*FindFirstChildWhichIsA|"
                             r":\s*FindFirstAncestorOfClass|:\s*FindFirstAncestorWhichIsA)\s*\(\s*\"(\w+)\"", code):
            if blank[m.start():m.start() + 6] != code[m.start():m.start() + 6]:
                continue
            fn, cls = m.group(1).replace(" ", ""), m.group(2)
            if cls not in self.classes:
                add(m.start(), "API002", "%s(\"%s\"): no such class" % (fn.lstrip(":"), cls), self.suggest_class(cls))
            elif fn == "Instance.new" and "NotCreatable" in self.tags(self.classes[cls]):
                add(m.start(), "API003", "Instance.new(\"%s\"): this class cannot be created from scripts" % cls,
                    ["get it with game:GetService"] if "Service" in self.tags(self.classes[cls]) else None)
        for var, cls in services.items():
            for m in re.finditer(r"(?<![\w.:])" + re.escape(var) + r"\s*:\s*(\w+)\s*\(", blank):
                name = m.group(1)
                mem, owner = self.member(cls, name)
                if not mem:
                    add(m.start(), "API004", "%s:%s(): %s has no such method" % (var, name, cls), self.suggest(cls, name))
                elif "Deprecated" in self.tags(mem):
                    pref = self.preferred(mem) if self.preferred(mem) != name else None
                    add(m.start(), "API006", "%s:%s() is deprecated" % (cls, name), [pref] if pref else None)
        for m in re.finditer(r"(?<![\w.])Enum\.(\w+)(?:\.(\w+))?", blank):
            en, item = m.group(1), m.group(2)
            if en not in self.enums:
                import difflib
                add(m.start(), "API005", "Enum.%s does not exist" % en,
                    difflib.get_close_matches(en, list(self.enums), n=3, cutoff=0.7))
            elif item and item not in self.enums[en] and item not in ("GetEnumItems", "FromName", "FromValue", "Name", "Value"):
                import difflib
                add(m.start(), "API005", "Enum.%s.%s does not exist" % (en, item),
                    difflib.get_close_matches(item, sorted(self.enums[en]), n=3, cutoff=0.6))
        if "BindToSimulation" in blank and self.sim_ok:
            from _luau import block_after
            lines = blank.split("\n")
            offsets, pos = [], 0
            for ln in lines:
                offsets.append(pos)
                pos += len(ln) + 1
            seen = set()
            for i, ln in enumerate(lines, 1):
                if not re.search(r"BindToSimulation\s*\(", ln):
                    continue
                for j, body in block_after(lines, i, 80):
                    for m in re.finditer(r"[\w\])]\s*:\s*([A-Z]\w*)\s*\(|[\w\])]\s*\.\s*([A-Z]\w*)\s*=(?!=)", body):
                        name = m.group(1) or m.group(2)
                        if name in self.sim_known and name not in self.sim_ok and (j, name) not in seen:
                            seen.add((j, name))
                            add(offsets[j - 1] + m.start(), "API007",
                                "%s has no Simulation Access on any class: it cannot be used inside BindToSimulation" % name)
        return sorted(out, key=lambda x: x["line"])


def load(refresh=False, offline=False):
    """Load the dump: RBX_API_DUMP file, then a fresh cache, then download, then a stale cache.
    offline=True never touches the network (returns None when nothing is cached)."""
    override = os.environ.get("RBX_API_DUMP")
    if override:
        with open(override, encoding="utf-8") as fh:
            return Api(json.load(fh), "RBX_API_DUMP=" + override)
    path = os.path.join(cache_dir(), "api-dump.json")
    meta = os.path.join(cache_dir(), "api-dump.source")
    age = time.time() - os.path.getmtime(path) if os.path.exists(path) else None
    if offline and age is None:
        return None
    data = None
    if not offline and not refresh and age is not None and age <= MAX_AGE:
        try:  # a cache written before 0.9.2 may hold the stale dump: replace it
            with open(path, "rb") as fh:
                data = _check_dump(fh.read())
        except (OSError, ValueError):
            refresh = True
    if not offline and (refresh or age is None or age > MAX_AGE):
        try:
            raw, fresh, source = download()  # stale or non-JSON dumps are refused there
            with open(path, "wb") as fh:
                fh.write(raw)
            with open(meta, "w") as fh:
                fh.write(source)
            data, age = fresh, 0
        except Exception as e:
            if age is None:
                raise RuntimeError("%s. Set RBX_API_DUMP to a local API-Dump.json to work offline." % e)
            sys.stderr.write("rbx_api: using cached dump (%d days old); refresh failed: %s\n" % (age // 86400, e))
    if data is None:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    if len(data.get("Classes") or []) < MIN_CLASSES:
        if offline:
            return None  # an old dump would flag real APIs; the next online run replaces it
        raise RuntimeError("the cached API dump is old or incomplete and could not be refreshed. "
                           "Set RBX_API_DUMP to a local API-Dump.json to work offline.")
    source = open(meta).read() if os.path.exists(meta) else "cache"
    return Api(data, source, age or 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["lookup", "verify", "search", "check", "version"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args(argv)
    try:
        api = load(a.refresh)
    except (RuntimeError, OSError, ValueError) as e:
        print("rbx_api: " + str(e), file=sys.stderr)
        return 3
    if a.command == "version":
        res = {"dump_format": api.version, "source": api.source, "age_days": round(api.age / 86400, 1),
               "classes": len(api.classes), "enums": len(api.enums)}
        print(json.dumps(res, indent=1) if a.json else "API dump from %s, %s days old, %d classes, %d enums" % (
            res["source"], res["age_days"], res["classes"], res["enums"]))
        return 0
    if a.command == "lookup":
        if not a.args:
            ap.error("lookup needs a class name")
        res = api.describe_member(a.args[0], a.args[1]) if len(a.args) > 1 else api.class_summary(a.args[0])
        if res is None:
            res = api.verify(a.args[0] + (":" + a.args[1] if len(a.args) > 1 else ""))
        if a.json:
            print(json.dumps(res, indent=1))
        elif "members" in res:
            print("%s  (inherits %s)%s" % (res["name"], " > ".join(res["inherits"]) or "-",
                                         "  [" + ", ".join(res["tags"]) + "]" if res["tags"] else ""))
            for kind, names in res["members"].items():
                print("\n%s (%d): %s" % (kind, len(names), ", ".join(names)))
            print("\nInherited members are not listed; look up the parent class or a specific member.")
        elif res.get("signature"):
            print(res["signature"])
            print("defined on %s; tags: %s; security: %s; thread safety: %s; simulation access: %s" % (
                res["defined_on"], ", ".join(res["tags"]) or "-", res["security"], res["thread_safety"],
                "yes" if res["simulation_access"] else "no"))
            if res["deprecated"]:
                print("DEPRECATED" + (" - use %s" % res["use_instead"] if res["use_instead"] else ""))
        else:
            print("NOT FOUND: %s%s" % (res.get("reason"), " - did you mean: " + ", ".join(res["did_you_mean"])
                                         if res.get("did_you_mean") else ""))
        return 0 if res and res.get("exists", True) else 1
    if a.command == "verify":
        results = [api.verify(r) for r in a.args]
        if a.json:
            print(json.dumps(results, indent=1))
        else:
            for r in results:
                if not r["exists"]:
                    print("MISSING     %-34s %s%s" % (r["ref"], r["reason"], " - did you mean: " + ", ".join(r["did_you_mean"])
                                                      if r.get("did_you_mean") else ""))
                elif r.get("deprecated"):
                    print("DEPRECATED  %-34s %s%s" % (r["ref"], r["signature"], " - use " + r["use_instead"] if r.get("use_instead") else ""))
                elif r.get("warning"):
                    print("RESTRICTED  %-34s %s" % (r["ref"], r["warning"]))
                else:
                    print("ok          %-34s %s" % (r["ref"], r.get("signature", r.get("kind", ""))))
        return 1 if any(not r["exists"] for r in results) else 0
    if a.command == "search":
        res = api.search(" ".join(a.args))
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            for r in res:
                print("%-9s %s%s" % (r["kind"], r["name"], "  [" + ", ".join(r["tags"]) + "]" if r["tags"] else ""))
            if not res:
                print("no matches")
        return 0
    findings = []
    files = list(iter_files(a.args or ["."]))
    for p in files:
        findings += api.check_file(p)
    if a.json:
        print(json.dumps({"dump_source": api.source, "files": len(files), "findings": findings}, indent=1))
    else:
        print("rbx_api check: %d files, %d findings (dump: %s)" % (len(files), len(findings), api.source))
        for f in findings[:200]:
            hint = f["hint"] if isinstance(f["hint"], list) else ([f["hint"]] if f["hint"] else [])
            print("%s:%d  %s %s%s" % (f["file"], f["line"], f["id"], f["message"],
                                      " - did you mean: " + ", ".join(hint) if hint else ""))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
