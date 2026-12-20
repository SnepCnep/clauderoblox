#!/usr/bin/env python3
"""rbx_remotes.py - map every RemoteEvent / RemoteFunction / UnreliableRemoteEvent:
where it is created, who fires it, who handles it, and whether the server handler
shows signs of validation and rate limiting.

This is the attack surface of a Roblox game: every server handler is a door an
exploiter can knock on with any arguments, at any rate. Use the table to decide
which handlers to read first. Detection is heuristic (variable names are tracked
per file), so treat "?" as "go and look".

Usage:
  rbx_remotes.py [paths...]     markdown table (default: .)
  rbx_remotes.py --json
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import mask, iter_files, read, context_of, server_handlers, block_after  # noqa: E402

GET = re.compile(r"local\s+(\w+)(?:\s*:\s*[\w.]+)?\s*=\s*[^\n]*?(?:WaitForChild|FindFirstChild)\s*\(\s*\"([^\"]+)\"\s*[,)][^\n]*$")
DOT = re.compile(r"local\s+(\w+)(?:\s*:\s*[\w.]+)?\s*=\s*[\w.]*\.(?:Remotes|Events|Network|Net)\.(\w+)")
NEW = re.compile(r"Instance\.new\s*\(\s*\"(RemoteEvent|RemoteFunction|UnreliableRemoteEvent)\"")
NAME_SET = re.compile(r"(\w+)\.Name\s*=\s*\"([^\"]+)\"")
USES = [
    ("server_handler", re.compile(r"(\w+)\.OnServerEvent\s*:\s*Connect")),
    ("server_handler", re.compile(r"(\w+)\.OnServerInvoke\s*=")),
    ("client_handler", re.compile(r"(\w+)\.OnClientEvent\s*:\s*Connect")),
    ("client_handler", re.compile(r"(\w+)\.OnClientInvoke\s*=")),
    ("client_fires", re.compile(r"(\w+)\s*:\s*(FireServer|InvokeServer)\s*\(")),
    ("server_fires", re.compile(r"(\w+)\s*:\s*(FireClient|FireAllClients|InvokeClient)\s*\(")),
]
VALIDATE = re.compile(r"\btypeof\s*\(|\btype\s*\(|\bt\.(strict|string|number|integer|boolean|table|instance|Instance|interface|"
                      r"union|optional|array|map|tuple|Vector3|CFrame|literal)\w*|\b(validate|check|guard|assert|sanitize|verify)\w*\s*[.(]|"
                      r"\bGuard\.\w+|\bisfinite\b|:IsA\s*\(", re.I)
RATE = re.compile(r"os\.clock|cooldown|rateLimit|rate_limit|lastFire|throttle|debounce|tokens", re.I)


KEYWORDS = ("OnServerEvent", "OnServerInvoke", "OnClientEvent", "OnClientInvoke", "FireServer", "InvokeServer",
            "FireClient", "FireAllClients", "InvokeClient", "RemoteEvent", "RemoteFunction")
LINE_HINT = ("On", "Fire", "Invoke")

# Helpers: functions that make or use a remote whose name is one of their parameters, e.g.
# `function Net.register(name) local r = Instance.new("RemoteEvent") r.Name = name ... end`.
# Script Sync ignores RemoteEvents in synced folders, so these projects create remotes in code
# and often through such a helper. Calls with a literal name then tell us the remote.
FUNC_DEF = re.compile(r"^\s*(?:local\s+)?function\s+([\w.:]+)\s*\(([^)]*)\)|^\s*(?:local\s+)?([\w.]+)\s*=\s*function\s*\(([^)]*)\)")
HELPER_ROLES = [
    ("created", NEW),
    ("server_handler", re.compile(r"\.OnServer(Event|Invoke)\b")),
    ("client_handler", re.compile(r"\.OnClient(Event|Invoke)\b")),
    ("client_fires", re.compile(r":\s*(FireServer|InvokeServer)\s*\(")),
    ("server_fires", re.compile(r":\s*(FireClient|FireAllClients|InvokeClient)\s*\(")),
]


def _side(path):
    ctx = context_of(path)
    return "server" if ctx.startswith("server") else ("client" if ctx.startswith("client") else "shared")


def find_helpers(files):
    """Pass 1. Returns ({(short name, side): helper}, {path: set of lines inside helper bodies})."""
    helpers, inside = {}, defaultdict(set)
    for path, lines in files:
        for i, ln in enumerate(lines, 1):
            m = FUNC_DEF.match(ln)
            if not m:
                continue
            full, params = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            names = [p.split(":")[0].strip() for p in params.split(",") if p.strip()]
            body = block_after(lines, i, 80)
            text = "\n".join(t for _, t in body)
            for idx, p in enumerate(names):
                if not re.match(r"^\w+$", p):
                    continue
                q = re.escape(p)
                if not re.search(r"\.Name\s*=\s*%s\b|(?:WaitForChild|FindFirstChild)\s*\(\s*%s\b|\[\s*%s\s*\]" % (q, q, q), text):
                    continue
                roles = [r for r, rx in HELPER_ROLES if rx.search(text)]
                if not roles:
                    continue
                kind = NEW.search(text)
                helpers[(re.split(r"[.:]", full)[-1], _side(path))] = {
                    "arg": idx, "roles": roles, "kind": kind.group(1) if kind else "?", "at": "%s:%d" % (path, i)}
                inside[path].update(j for j, _ in body)
                break
    return helpers, inside


def _helper_for(helpers, name, side):
    h = helpers.get((name, side)) or helpers.get((name, "shared"))
    if h:
        return h
    same = [v for (n, _), v in helpers.items() if n == name]
    return same[0] if len(same) == 1 else None


def _literal_names(args, idx):
    """Remote names from the idx-th argument when it is a string literal or a table of them."""
    depth, cur, parts = 0, "", []
    for ch in args:
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            if depth == 0:
                break
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    if idx >= len(parts):
        return []
    a = parts[idx].strip()
    if re.match(r'^"[^"]+"$', a):
        return [a[1:-1]]
    if a.startswith("{"):
        return re.findall(r'"([^"]+)"', a)
    return []


def scan(paths):
    remotes = defaultdict(lambda: {"kind": "?", "created": [], "server_handler": [], "client_handler": [],
                                   "client_fires": [], "server_fires": [], "validated": [], "rate_limited": [], "notes": []})
    files = []
    for path in iter_files(paths):
        src = read(path)
        files.append((path, src, mask(src, keep_strings=True)[0].split("\n")))
    helpers, inside = find_helpers([(p, lines) for p, _, lines in files])
    names = {n for n, _ in helpers}
    call_rx = re.compile(r"(?<![\w])(?:\w+\s*[.:]\s*)*(%s)\s*\(" % "|".join(map(re.escape, sorted(names)))) if names else None
    for path, src, lines in files:
        if call_rx:
            side = _side(path)
            for i, ln in enumerate(lines, 1):
                if i in inside[path] or FUNC_DEF.match(ln):
                    continue
                for m in call_rx.finditer(ln):
                    h = _helper_for(helpers, m.group(1), side)
                    if not h:
                        continue
                    for name in _literal_names(ln[m.end():], h["arg"]):
                        r = remotes[name]
                        r["notes"].append("via %s (%s)" % (m.group(1), h["at"]))
                        if r["kind"] == "?" and h["kind"] != "?":
                            r["kind"] = h["kind"]
                        for role in h["roles"]:
                            r[role].append("%s:%d" % (path, i))
                            if role == "server_handler":
                                fn = re.search(r"function\s*\(([^)]*)\)", ln[m.end():])
                                args = [p.split(":")[0].strip() for p in fn.group(1).split(",")][1:] if fn else None
                                body = "\n".join(t for _, t in block_after(lines, i, 60))
                                r["validated"].append(args == [] or args == ["..."] or bool(VALIDATE.search(body)))
                                r["rate_limited"].append(bool(RATE.search(body)))
        if not any(k in src for k in KEYWORDS):
            continue  # most files never touch a remote
        var2name = {}
        new_vars = {}
        for i, ln in enumerate(lines, 1):
            if "local" not in ln and ".Name" not in ln and "Instance.new" not in ln:
                continue
            m = GET.search(ln) or DOT.search(ln)
            if m:
                var2name[m.group(1)] = m.group(2)
            m = NEW.search(ln)
            if m:
                v = re.search(r"local\s+(\w+)", ln)
                if v:
                    new_vars[v.group(1)] = (m.group(1), i)
            m = NAME_SET.search(ln)
            if m and m.group(1) in new_vars:
                kind, line = new_vars[m.group(1)]
                var2name[m.group(1)] = m.group(2)
                remotes[m.group(2)]["kind"] = kind
                remotes[m.group(2)]["created"].append("%s:%d" % (path, line))
        handlers = {h["line"]: h for h in server_handlers(mask(src)[0].split("\n"))}
        for i, ln in enumerate(lines, 1):
            if not ("On" in ln or "Fire" in ln or "Invoke" in ln) or i in inside[path]:
                continue  # inside a helper the remote is a parameter, not a real name
            for key, rx in USES:
                m = rx.search(ln)
                if not m:
                    continue
                name = var2name.get(m.group(1), m.group(1))
                r = remotes[name]
                r[key].append("%s:%d" % (path, i))
                if key == "server_handler":
                    h = handlers.get(i)
                    body = "\n".join(t for _, t in h["body"]) if h and h["body"] else None
                    args = (h["params"] or [])[1:] if h else []
                    if h and h["params"] is not None and (not args or args == ["..."]):
                        r["validated"].append(True)   # nothing from the client to validate
                    else:
                        r["validated"].append(bool(body and VALIDATE.search(body)))
                    r["rate_limited"].append(bool(body and RATE.search(body)))
                    if h and h["named"]:
                        r["notes"].append("%s -> %s%s" % (i, h["named"], " (line %d)" % h["def_line"] if h["def_line"] else " (not found in file)"))
                    if "OnServerInvoke" in ln and r["kind"] == "?":
                        r["kind"] = "RemoteFunction"
                if key == "client_fires" and "InvokeServer" in ln and r["kind"] == "?":
                    r["kind"] = "RemoteFunction"
    return remotes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    remotes = scan(a.paths)
    if a.json:
        print(json.dumps(remotes, indent=1))
        return 0
    if not remotes:
        print("No remotes found. (Studio-only project? Use the Studio MCP script_grep for OnServerEvent instead.)")
        return 0

    def mark(vals):
        if not vals:
            return "-"
        return "yes" if all(vals) else ("PARTIAL" if any(vals) else "NO")
    print("| Remote | Kind | Server handlers | Validated | Rate-limited | Client fires | Risk |")
    print("|---|---|---|---|---|---|---|")
    rows = []
    for name, r in remotes.items():
        v, rl = mark(r["validated"]), mark(r["rate_limited"])
        risk = "-"
        if r["server_handler"]:
            risk = "HIGH" if v in ("NO", "PARTIAL") else ("medium" if rl in ("NO", "PARTIAL") else "low")
        elif r["client_fires"]:
            risk = "orphan (fired, no handler found)"
        rows.append((0 if risk == "HIGH" else 1 if risk == "medium" else 2, name, r, v, rl, risk))
    for _, name, r, v, rl, risk in sorted(rows, key=lambda x: (x[0], x[1])):
        print("| %s | %s | %s | %s | %s | %d | %s |" % (
            name, r["kind"], "<br>".join(r["server_handler"]) or "-", v, rl, len(r["client_fires"]), risk))
    print("\nHIGH = server handler with no visible argument checks. Read those handlers first (rbx-security).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
