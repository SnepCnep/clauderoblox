#!/usr/bin/env python3
"""rbx_doctor.py - check the local Roblox toolchain and project setup in one go.

Reports which tools are installed (with versions), which workflow the project uses
(Rojo, Studio Script Sync folder, Studio-only), what is missing for linting and
formatting, and whether Roblox Studio's MCP launcher is present. It only reads;
it never installs or changes anything.

Usage:
  rbx_doctor.py [root]      text report (default: .)
  rbx_doctor.py --json
"""
import argparse
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import container_of  # noqa: E402

TOOLS = [
    ("git", ["git", "--version"], "version control; needed for --diff reviews and safe remakes"),
    ("rokit", ["rokit", "--version"], "toolchain manager (pins rojo/selene/stylua per project)"),
    ("aftman", ["aftman", "--version"], "older toolchain manager (archived; Rokit reads aftman.toml)"),
    ("rojo", ["rojo", "--version"], "sync files <-> Studio, build place files, syncback"),
    ("wally", ["wally", "--version"], "package manager"),
    ("pesde", ["pesde", "--version"], "package manager (alternative to Wally)"),
    ("selene", ["selene", "--version"], "linter with a Roblox standard library"),
    ("stylua", ["stylua", "--version"], "formatter"),
    ("luau-lsp", ["luau-lsp", "--version"], "type checker / language server (luau-lsp analyze)"),
    ("lune", ["lune", "--version"], "standalone Luau runtime for scripts and tests"),
    ("darklua", ["darklua", "--version"], "code transforms / bundling"),
]


def version(cmd):
    if not shutil.which(cmd[0]):
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=8, stdin=subprocess.DEVNULL)
        out = (r.stdout or r.stderr).strip().splitlines()
        m = re.search(r"\d+\.\d+(\.\d+)?", out[0]) if out else None
        return m.group(0) if m else (out[0][:40] if out else "installed")
    except Exception:
        return "installed (version check failed)"


def studio_mcp():
    system = platform.system()
    if system == "Darwin":
        p = "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"
        return p if os.path.exists(p) else None
    if system == "Windows":
        p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "mcp.bat")
        return p if os.path.exists(p) else None
    return None


def pinned(root):
    out = {}
    for f in ("rokit.toml", "aftman.toml", "foreman.toml"):
        p = os.path.join(root, f)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="replace") as fh:
                for m in re.finditer(r"^\s*([\w-]+)\s*=\s*\"([^\"]+)\"", fh.read(), re.M):
                    out[m.group(1)] = m.group(2)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = a.root
    tools = {name: version(cmd) for name, cmd, _ in TOOLS}
    has = lambda f: os.path.exists(os.path.join(root, f))  # noqa: E731
    projects = sorted(glob.glob(os.path.join(root, "*.project.json")) + glob.glob(os.path.join(root, "*.project.jsonc")))
    luau_files = placed = 0
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "Packages", "_Index")]
        for f in fs:
            if f.endswith((".luau", ".lua")):
                luau_files += 1
                placed += container_of(os.path.relpath(os.path.join(d, f), root)) is not None
        if luau_files > 5000:
            break
    if projects:
        workflow = "Rojo project"
    elif luau_files:
        workflow = "Studio Script Sync folders (Luau files, no Rojo project)"
    else:
        workflow = "no Luau files here (start Studio Script Sync on your script folders; Studio-only work goes through the Studio MCP)"
    pins = pinned(root)
    advice = []
    if not tools["git"]:
        advice.append("Install git: reviews on diffs, safe modernizing and backups depend on it.")
    elif luau_files and subprocess.run(["git", "-C", root, "rev-parse", "--is-inside-work-tree"],
                                       capture_output=True, text=True, stdin=subprocess.DEVNULL).returncode != 0:
        advice.append("This folder is not a git repository: run `git init` and commit before large changes.")
    if projects and not tools["rojo"]:
        advice.append("A Rojo project file exists but `rojo` is not on PATH (install via Rokit: `rokit install`).")
    if projects and not (has("rokit.toml") or has("aftman.toml") or has("foreman.toml")):
        advice.append("No toolchain file: `rokit init` + `rokit add rojo-rbx/rojo` pins tool versions for everyone on the project.")
    if has("aftman.toml") and not has("rokit.toml"):
        advice.append("aftman.toml found: Aftman is archived; Rokit reads the same file and is the maintained successor.")
    if luau_files and not projects and placed < luau_files:
        advice.append("%d of %d Luau files are not under a folder named after their Studio container "
                      "(ServerScriptService/..., ReplicatedStorage/..., StarterPlayerScripts/...). Name each Script Sync "
                      "directory after its Studio path so lint can tell server from client and check where scripts run."
                      % (luau_files - placed, luau_files))
    if luau_files and not has("selene.toml"):
        advice.append("No selene.toml: add one (std = \"roblox\") to catch bugs the type checker misses. Template in the plugin's templates/.")
    if luau_files and not (has("stylua.toml") or has(".stylua.toml")):
        advice.append("No stylua.toml: add one so formatting is automatic and diffs stay small.")
    if projects and not has("sourcemap.json") and tools["luau-lsp"]:
        advice.append("No sourcemap.json: run `rojo sourcemap -o sourcemap.json` so luau-lsp can resolve instance paths.")
    if (has("wally.toml") and not has("wally.lock")):
        advice.append("wally.toml without wally.lock: run `wally install` and commit the lockfile.")
    mcp = studio_mcp()
    if not luau_files and platform.system() in ("Darwin", "Windows") and not mcp:
        advice.append("Roblox Studio's MCP launcher was not found: install/update Studio, then enable it under Assistant > Manage MCP Servers.")
    info = {"root": os.path.abspath(root), "os": platform.system(), "python": platform.python_version(),
            "workflow": workflow, "projects": [os.path.basename(p) for p in projects], "luau_files": luau_files,
            "tools": tools, "pinned": pins, "studio_mcp_launcher": mcp, "advice": advice,
            "config": {f: has(f) for f in ("selene.toml", "stylua.toml", ".stylua.toml", ".luaurc", "sourcemap.json",
                                           "wally.toml", "pesde.toml", ".rbxlint.json", "CLAUDE.md")}}
    if a.json:
        print(json.dumps(info, indent=1))
        return 0
    print("rbx_doctor: %s, Python %s" % (info["os"], info["python"]))
    print("Workflow: %s%s" % (workflow, " (%s)" % ", ".join(info["projects"]) if projects else ""))
    print("\nTools on PATH:")
    for name, _, why in TOOLS:
        v = tools[name]
        pin = " (project pins %s)" % pins[name] if name in pins else ""
        if v or name in ("git", "rojo", "selene", "stylua", "luau-lsp", "rokit"):
            print("  %-9s %-28s %s" % (name, (v or "not found") + pin, "" if v else "- " + why))
    print("\nProject files: " + ", ".join(f for f, ok in info["config"].items() if ok) or "none")
    if platform.system() in ("Darwin", "Windows"):
        print("Studio MCP launcher: %s" % (mcp or "not found"))
    else:
        print("Studio MCP launcher: Roblox Studio does not run on this OS; the Studio MCP is unavailable here.")
    print("\nAdvice:" if advice else "\nNo setup problems found.")
    for x in advice:
        print("  - " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
