#!/usr/bin/env python3
"""rbx_inventory.py - one-screen overview of a Roblox project, so Claude can orient
itself without reading every file.

Reports: project type (Rojo / Studio-only), Rojo tree mapping, toolchain files
(rokit/aftman/foreman, wally/pesde, selene, stylua, .luaurc, luau-lsp), script
counts per run context, --!strict coverage, biggest scripts and the remote count.

Usage:
  rbx_inventory.py [root]        markdown summary (default: .)
  rbx_inventory.py --json
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import iter_files, read, context_of, load_jsonc  # noqa: E402

TOOLING = {
    "rokit.toml": "Rokit (toolchain manager)",
    "aftman.toml": "Aftman (older toolchain manager; Rokit is its successor)",
    "foreman.toml": "Foreman (older toolchain manager)",
    "wally.toml": "Wally (packages)",
    "pesde.toml": "pesde (packages)",
    "selene.toml": "selene (linter)",
    "stylua.toml": "StyLua (formatter)",
    ".stylua.toml": "StyLua (formatter)",
    ".luaurc": "Luau config (.luaurc: aliases, mode)",
    "sourcemap.json": "Rojo sourcemap (for luau-lsp)",
    ".darklua.json": "darklua (code transforms)",
    "lune": "Lune scripts",
    ".rbxlint.json": "Roblox Dev Kit linter config",
}


def rojo_tree(path):
    try:
        data = load_jsonc(path)  # Rojo accepts comments and trailing commas
    except Exception as e:
        return ["(could not parse %s: %s)" % (path, e)]
    out = []

    def walk(node, prefix):
        for k, v in node.items():
            if k.startswith("$") or not isinstance(v, dict):
                continue
            p = v.get("$path")
            if isinstance(p, dict):
                p = "%s (optional)" % p.get("optional")
            cls = v.get("$className", "")
            if p or cls:
                out.append("%s%s%s" % (prefix + k, " <- " + p if p else "", " (" + cls + ")" if cls and not p else ""))
            walk(v, prefix + k + ".")
    walk(data.get("tree", {}), "")
    if data.get("emitLegacyScripts") is False:
        out.append("emitLegacyScripts: false -> X.server.luau / X.client.luau are Scripts with RunContext Server / Client")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = a.root
    projects = sorted(glob.glob(os.path.join(root, "*.project.json")) + glob.glob(os.path.join(root, "*.project.jsonc")))
    tools = {f: d for f, d in TOOLING.items() if os.path.exists(os.path.join(root, f))}
    places = sorted(glob.glob(os.path.join(root, "*.rbxl")) + glob.glob(os.path.join(root, "*.rbxlx")))
    files = list(iter_files([root]))
    ctx_count, strict, sizes = {}, 0, []
    remote_handlers = 0
    for p in files:
        src = read(p)
        c = context_of(p)
        ctx_count[c] = ctx_count.get(c, 0) + 1
        if re.match(r"\s*--!strict", src):
            strict += 1
        n = src.count("\n") + 1
        sizes.append((n, os.path.relpath(p, root)))
        remote_handlers += len(re.findall(r"OnServerEvent|OnServerInvoke", src))
    sizes.sort(reverse=True)
    kind = "Rojo project" if projects else ("Studio place files in folder" if places else
                                              ("Studio Script Sync folders (Luau files, no Rojo project)" if files else "empty (start Studio Script Sync; Studio-only work goes through the Studio MCP)"))
    info = {"root": os.path.abspath(root), "kind": kind, "projects": projects, "tooling": tools,
            "places": places, "scripts": len(files), "by_context": ctx_count,
            "strict_pct": round(100.0 * strict / len(files)) if files else 0,
            "largest": sizes[:10], "server_remote_handlers": remote_handlers,
            "has_git": os.path.isdir(os.path.join(root, ".git")),
            "has_claude_md": os.path.exists(os.path.join(root, "CLAUDE.md"))}
    if a.json:
        info["rojo_tree"] = rojo_tree(projects[0]) if projects else []
        print(json.dumps(info, indent=1))
        return 0
    print("# Project overview\n")
    print("- Type: **%s**%s" % (kind, " (%s)" % ", ".join(os.path.basename(p) for p in projects) if projects else ""))
    print("- Scripts: %d  (%s)" % (len(files), ", ".join("%s %d" % kv for kv in sorted(ctx_count.items())) or "none"))
    print("- --!strict coverage: %d%%" % info["strict_pct"])
    print("- Server remote handlers: %d  (map them with rbx_remotes.py)" % remote_handlers)
    print("- git: %s, CLAUDE.md: %s" % ("yes" if info["has_git"] else "no", "yes" if info["has_claude_md"] else "no (run rbx-init)"))
    print("\n## Tooling")
    for f, d in tools.items():
        print("- %s - %s" % (f, d))
    missing = [x for x in ("selene.toml", "stylua.toml") if x not in tools and "." + x not in tools]
    if projects and missing:
        print("- missing: %s" % ", ".join(missing))
    if not tools:
        print("- none found")
    if projects:
        print("\n## Rojo tree (%s)" % os.path.basename(projects[0]))
        for ln in rojo_tree(projects[0])[:40]:
            print("- " + ln)
    if sizes:
        print("\n## Largest scripts")
        for n, p in sizes[:10]:
            print("- %5d lines  %s" % (n, p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
