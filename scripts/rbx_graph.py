#!/usr/bin/env python3
"""rbx_graph.py - require() graph of a Roblox project: cyclic requires, client/shared
code that requires server-only modules, modules nobody requires, and the most
depended-on modules.

Why it matters:
  * A require cycle makes one module receive a half-initialised table (or errors
    with "Requested module was required recursively").
  * Client or shared code requiring a server module fails at runtime, and shows
    that logic lives on the wrong side.
  * Unrequired modules are dead code (or are loaded dynamically - check before deleting).

Resolution is by name and path hints (script.Parent.X, ReplicatedStorage.Shared.X,
WaitForChild("X"), string requires "./x", "@self/x"). Dynamic requires (a variable)
are counted but not followed. Treat results as leads and confirm in the code.

Usage:
  rbx_graph.py [paths...]        markdown report (default: .)
  rbx_graph.py --json
  rbx_graph.py --dot > graph.dot Graphviz output
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import mask, iter_files, read, context_of, is_test_file  # noqa: E402

REQ = re.compile(r"\brequire\s*\(")
SUFFIX = re.compile(r"\.(server|client|local|legacy|plugin)$")


def module_name(path):
    base = os.path.basename(path)
    stem = re.sub(r"\.luau?$", "", base)
    stem = SUFFIX.sub("", stem)
    if stem == "init":
        return os.path.basename(os.path.dirname(os.path.abspath(path)))
    return stem


def call_arg(code, start):
    """Text of the balanced (...) argument starting right after `require(`."""
    depth, i = 1, start
    while i < len(code) and depth:
        c = code[i]
        depth += c == "("
        depth -= c == ")"
        i += 1
    return code[start:i - 1]


def segments(expr):
    """Name chain of an instance-path expression, e.g.
    ReplicatedStorage:WaitForChild("Shared").Util -> ['ReplicatedStorage', 'Shared', 'Util']"""
    expr = re.sub(r":\s*(WaitForChild|FindFirstChild)\s*\(\s*\"([^\"]+)\"[^)]*\)", r".\2", expr)
    expr = re.sub(r"\[\s*\"([^\"]+)\"\s*\]", r".\1", expr)
    expr = re.sub(r"game\s*:\s*GetService\s*\(\s*\"(\w+)\"\s*\)", r"\1", expr)
    if not re.match(r"^[\w.\s]+$", expr.strip()):
        return None
    return [s for s in re.split(r"\s*\.\s*", expr.strip()) if s]


def build(paths):
    files = [p for p in iter_files(paths)]
    by_name = defaultdict(list)
    for p in files:
        by_name[module_name(p)].append(p)
    by_path = {os.path.normpath(p): p for p in files}
    edges = defaultdict(set)
    unresolved, dynamic = [], 0

    def resolve_string(src, s):
        base = os.path.dirname(src)
        if s.startswith("@self/"):
            s = "./" + s[6:]
        if s.startswith("./") or s.startswith("../"):
            target = os.path.normpath(os.path.join(base, s))
            for cand in (target + ".luau", target + ".lua", os.path.join(target, "init.luau"),
                         os.path.join(target, "init.lua"), target + ".server.luau", target + ".client.luau"):
                if cand in by_path:
                    return by_path[cand]
            return None
        return pick(src, [x for x in re.split(r"[/@]", s) if x])

    def pick(src, segs):
        if not segs:
            return None
        cands = by_name.get(segs[-1], [])
        if not cands:
            return None
        if len(cands) == 1:
            return cands[0]
        hints = [h.lower() for h in segs[:-1] if h not in ("script", "Parent", "game")]
        src_dir = os.path.dirname(os.path.abspath(src))

        def score(c):
            parts = os.path.abspath(c).lower().replace("\\", "/").split("/")
            sc = sum(1 for h in hints if h in parts)
            if "script" in segs and os.path.dirname(os.path.abspath(c)).startswith(os.path.dirname(src_dir)):
                sc += 1
            if os.path.dirname(os.path.abspath(c)) == src_dir:
                sc += 1
            return sc
        ranked = sorted(cands, key=score, reverse=True)
        if score(ranked[0]) > score(ranked[1]):
            return ranked[0]
        return None

    for p in files:
        src = read(p)
        blank = mask(src)[0]                     # strings and comments blanked: where real code is
        code = mask(src, keep_strings=True)[0]   # same offsets, string contents kept for the names
        # local aliases: local Shared = ReplicatedStorage.Shared  -> expand one level
        alias = {}
        for m in re.finditer(r"local\s+(\w+)\s*=\s*([\w.:()\"\s]+?)\s*(?:\n|$)", code):
            if "require" not in m.group(2):
                segs = segments(m.group(2))
                if segs and len(segs) > 1:
                    alias[m.group(1)] = segs
        for m in REQ.finditer(blank):
            arg = call_arg(code, m.end()).strip()
            sm = re.match(r"^\"([^\"]+)\"$", arg)
            if sm:
                t = resolve_string(p, sm.group(1))
            else:
                segs = segments(arg)
                if not segs:
                    dynamic += 1
                    continue
                if segs[0] in alias:
                    segs = alias[segs[0]] + segs[1:]
                if len(segs) == 1 and segs[0] not in by_name:
                    dynamic += 1
                    continue
                t = pick(p, segs)
            if t and t != p:
                edges[p].add(t)
            elif not t:
                unresolved.append((p, arg[:60]))
    return files, edges, unresolved, dynamic


def cycles(files, edges):
    """Tarjan SCC (iterative); returns components with more than one module."""
    index, low, on, stack, out, n = {}, {}, set(), [], [], [0]
    for root in files:
        if root in index:
            continue
        work = [(root, iter(sorted(edges.get(root, ()))))]
        index[root] = low[root] = n[0]
        n[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = n[0]
                    n[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(edges.get(w, ())))))
                    advanced = True
                    break
                elif w in on:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    out.append(sorted(comp))
    return out


def cycle_path(comp, edges):
    """One concrete cycle inside a component, as a list of files."""
    comp_set, start = set(comp), comp[0]
    prev, queue = {start: None}, [start]
    while queue:
        v = queue.pop(0)
        for w in sorted(edges.get(v, ())):
            if w == start:
                path, x = [], v
                while x is not None:
                    path.append(x)
                    x = prev[x]
                return path[::-1] + [start]
            if w in comp_set and w not in prev:
                prev[w] = v
                queue.append(w)
    return comp + [comp[0]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dot", action="store_true")
    a = ap.parse_args(argv)
    files, edges, unresolved, dynamic = build(a.paths)
    root = os.path.commonpath([os.path.abspath(p) for p in files]) if files else "."
    if os.path.isfile(root):
        root = os.path.dirname(root)

    def rel(p):
        return os.path.relpath(os.path.abspath(p), root).replace("\\", "/")
    comps = cycles(files, edges)
    cyc = [[rel(x) for x in cycle_path(c, edges)] for c in comps]
    ctx = {p: context_of(p) for p in files}
    violations = sorted((rel(s), rel(t)) for s, ts in edges.items() for t in ts
                        if ctx[s] in ("client", "client-module", "module") and ctx[t] in ("server", "server-module")
                        and not is_test_file(s))
    fan_in = defaultdict(int)
    for s, ts in edges.items():
        for t in ts:
            fan_in[t] += 1
    orphans = sorted(rel(p) for p in files if ctx[p] in ("module", "server-module", "client-module")
                     and fan_in[p] == 0 and not is_test_file(p))
    n_edges = sum(len(v) for v in edges.values())
    if a.dot:
        print("digraph requires {\n  rankdir=LR; node [shape=box, fontsize=10];")
        for s, ts in sorted(edges.items()):
            for t in sorted(ts):
                print('  "%s" -> "%s";' % (module_name(s), module_name(t)))
        print("}")
        return 0
    if a.json:
        print(json.dumps({"files": len(files), "edges": n_edges, "cycles": cyc, "server_required_from_client_or_shared": violations,
                          "unrequired_modules": orphans, "unresolved": [(rel(p), e) for p, e in unresolved],
                          "dynamic_requires": dynamic,
                          "most_required": sorted(((rel(p), n) for p, n in fan_in.items()), key=lambda x: -x[1])[:15]}, indent=1))
        return 0
    print("# Require graph\n\n%d scripts, %d resolved requires, %d unresolved, %d dynamic\n" % (len(files), n_edges, len(unresolved), dynamic))
    print("## Require cycles (%d)" % len(cyc))
    for c in cyc[:20]:
        print("- " + " -> ".join(c))
    if not cyc:
        print("- none found")
    print("\n## Client or shared code requiring server-only modules (%d)" % len(violations))
    for s, t in violations[:30]:
        print("- %s requires %s" % (s, t))
    if not violations:
        print("- none found")
    print("\n## Modules nobody requires (%d) - dead code, or loaded dynamically" % len(orphans))
    for o in orphans[:25]:
        print("- " + o)
    if len(orphans) > 25:
        print("- ... %d more (--json for all)" % (len(orphans) - 25))
    print("\n## Most required")
    for p, n in sorted(fan_in.items(), key=lambda x: -x[1])[:10]:
        print("- %3d  %s" % (n, rel(p)))
    return 1 if cyc or violations else 0


if __name__ == "__main__":
    sys.exit(main())
