#!/usr/bin/env python3
"""Build dist/roblox-devkit-<version>.mcpb: the devkit MCP server as a one-click bundle for Claude Desktop
and other MCPB hosts. Standard library only.

    python3 tools/build_mcpb.py            # writes dist/roblox-devkit-<version>.mcpb
    python3 tools/build_mcpb.py --check    # only validates the manifest against the server

The bundle keeps the plugin's directory layout (mcp/, scripts/, skills/.../references/) because the
server finds its files relative to itself. Manifest format: https://github.com/modelcontextprotocol/mcpb
"""
import json, os, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

REFERENCES = [
    "skills/rbx-write-code/references/platform-notes.md",
    "skills/rbx-write-code/references/anti-slop.md",
    "skills/rbx-security/references/checklist.md",
    "skills/rbx-security/references/patterns.md",
    "skills/rbx-optimize/references/playbook.md",
]


MAKERS = {"rbx_sfx.py", "rbx_emoji.py", "rbx_mesh.py", "rbx_vfx.py", "_raster.py", "_geom.py", "_models.py", "rbx_gui.py"}   # write files; not in the read-only bundle


def ask_server(method):
    import rbx_mcp
    with rbx_mcp.McpClient([sys.executable, os.path.join(ROOT, "mcp", "server.py")], cwd=ROOT) as c:
        return c.request(method, {})


def manifest():
    plugin = json.load(open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8"))
    tools = ask_server("tools/list")["tools"]
    prompts = ask_server("prompts/list")["prompts"]
    return {
        "manifest_version": "0.3",
        "name": "roblox-devkit",
        "display_name": "Roblox Dev Kit",
        "version": plugin["version"],
        "description": "Read-only checks for Roblox (Luau) projects: verify APIs against the real API dump, "
                       "lint for security and performance, map remotes and require cycles.",
        "long_description": "Eight read-only tools for a Roblox project on disk (Rojo or Studio Script Sync). "
                            "Nothing is changed in your files or in Studio. The server only reads the folders you pick. "
                            "It downloads the public Roblox API dump once a week and caches it.",
        "author": plugin.get("author", {"name": "Roblox Dev Kit contributors"}),
        "license": plugin.get("license", "MIT"),
        "icon": "icon.png",
        "keywords": ["roblox", "luau", "security", "lint", "gamedev"],
        "server": {
            "type": "python",
            "entry_point": "mcp/server.py",
            "mcp_config": {
                "command": "python3",
                "args": ["${__dirname}/mcp/server.py", "--root", "${user_config.project_dirs}"],
                "env": {"CLAUDE_PLUGIN_DATA": "${__dirname}/.cache"},
                "platform_overrides": {"win32": {"command": "python"}},
            },
        },
        "user_config": {
            "project_dirs": {
                "type": "directory",
                "title": "Roblox project folders",
                "description": "The folders with your Luau code. The server can read these and nothing else.",
                "multiple": True,
                "required": True,
            }
        },
        "tools": [{"name": t["name"], "description": t["description"].split(". ")[0].rstrip(".") + "."} for t in tools],
        "prompts": [{"name": p["name"], "description": p.get("description", ""), "text": "Use the %s prompt." % p["name"]}
                    for p in prompts],
        "compatibility": {"platforms": ["darwin", "win32", "linux"], "runtimes": {"python": ">=3.8,<4.0"}},
    }


def files():
    out = [("mcp/server.py", "mcp/server.py"), (".claude-plugin/icon.png", "icon.png"), ("LICENSE", "LICENSE")]
    for n in sorted(os.listdir(os.path.join(ROOT, "scripts"))):
        if n.endswith(".py") and n not in MAKERS:
            out.append(("scripts/" + n, "scripts/" + n))
    out += [(r, r) for r in REFERENCES]
    return out


def main():
    m = manifest()
    for key in ("manifest_version", "name", "version", "description", "author", "server"):
        assert m.get(key), "manifest misses " + key
    missing = [src for src, _ in files() if not os.path.isfile(os.path.join(ROOT, src))]
    assert not missing, "missing files: %s" % missing
    if "--check" in sys.argv:
        print("manifest ok: %d tools, %d prompts, %d files" % (len(m["tools"]), len(m["prompts"]), len(files())))
        return 0
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    path = os.path.join(dist, "roblox-devkit-%s.mcpb" % m["version"])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(m, indent=2) + "\n")
        for src, dst in files():
            z.write(os.path.join(ROOT, src), dst)
    print("%s (%d bytes)" % (path, os.path.getsize(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
