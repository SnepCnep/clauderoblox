# Scripts

Python 3.8+, standard library only. Run from your project root. Inside Claude the skills call them through `scripts/py.sh`, which finds a working Python (`python3`, `python` or `py -3`).

| Script | What it does | Common use |
|---|---|---|
| `rbx_api.py` | Checks APIs against the real Roblox API dump (cached, refreshed weekly): `verify`, `lookup`, `search`, and `check` to scan files for services, classes, Enum items and service methods that do not exist, and members without Simulation Access inside `BindToSimulation` | Before using an API you are not sure of; in reviews and deslop passes |
| `rbx_mcp.py` | MCP client for scripts and CI: list tools, read a schema, call a tool on the Dev Kit server, on Roblox Studio's server (`--server studio`) or any other (`--cmd`) | Repeatable checks without an AI in the loop |
| `rbx_lint.py` | 68 checks for security, performance, DataStores, deprecated APIs, Server Authority simulation code, AI slop and where Script Sync scripts run. Masks strings and comments first. Project config in `.rbxlint.json`. | `--diff --min medium`, `--only S,DS`, `--summary`, `--json`, `--list-rules` |
| `rbx_remotes.py` | Table of every remote: server handlers, signs of validation and rate limiting, client fire sites, risk | Start of every security review |
| `rbx_graph.py` | Require graph: cycles, client or shared code requiring server modules, modules nobody requires, most-required modules. `--dot` for Graphviz | Before restructuring; in reviews when modules move |
| `rbx_inventory.py` | Project type, Rojo tree, toolchain files, scripts per context, --!strict coverage, biggest files | First look at an unknown project |
| `rbx_doctor.py` | Installed tools and versions, what the project pins, missing config, Studio MCP launcher, concrete advice. Read-only | Setting up or repairing tooling |
| `rbx_sfx.py` | Synthesises sound effects as 16-bit WAV: 17 presets (coin, jump, hit, laser, explosion...), own specs with layers, variations, `info` with upload checks | "Make me a coin sound" |
| `rbx_emoji.py` | Draws original emoji and icons as PNG from shapes in your palette (21 designs or your own spec), builds a sprite sheet and a Luau module with the rects | Reaction icons, stickers, UI icons |
| `rbx_mesh.py` | Builds detailed GLB models with baked vertex colours from a spec: 18 shapes (rounded boxes, smooth lathes, tubes along paths, bevelled extrusions, organic blobs), 9 modifiers, gradients and crease shading, mirror/repeat/radial copies, components, scenes that place library models. Library of 64 models including 13 vehicles. Character-scale sizes. `--style stud` adds studs to flat tops, `--style blocks` rebuilds from cubes, `--parts` writes real Roblox Parts with stud surfaces (`.rbxmx` and a builder script). `preview` renders a picture, `shapes` lists the building blocks, `check` reads any GLB or OBJ | Props, nature, buildings, simple creatures, whole scenes |
| `rbx_vfx.py` | Writes a client-side Luau effects module (10 presets or your own spec, only verified ParticleEmitter properties) and five particle textures | A working effect to start tuning from |
| `rbx_gui.py` | Builds a whole game GUI from a spec as one client Luau module (HUD buttons with badges, currency pills, XP bar, shop and inventory windows with cards, dialogs, toasts; themes bubbly, dark, candy) and draws a layout picture | A simulator-style shop and HUD |
| `rbx_modernize.py` | Safe automatic fixes (`wait`->`task.wait`, `spawn`->`task.defer`, `:connect`, `unpack`, `game.Workspace`...) + MANUAL list. Dry run by default; `--apply` writes and keeps `.bak` | Remakes of old games |

Exit codes: `rbx_lint.py` returns 1 when a `high` finding is reported and `rbx_graph.py` returns 1 on a cycle or a server module required from client/shared code (both useful in CI). Hook mode returns 2 to show findings to Claude.

File names understood: Studio Script Sync (`X.server.luau`, `X.client.luau` = Script with RunContext Client, `X.local.luau` = LocalScript, `X.legacy.luau`, `X.plugin.luau`, `init.*.luau`) and Rojo (same names; `X.client.luau` is a LocalScript there unless the project sets `emitLegacyScripts: false`). Rojo projects are read from `*.project.json` / `*.project.jsonc` (comments allowed, `$path` mappings, `emitLegacyScripts`, `syncRules`) to know what each file becomes and which container it lands in; in Script Sync projects the container is read from a folder named after it.

The same scanners are available as MCP tools through `mcp/server.py`: see [mcp.md](mcp.md).

## Measured on real code (18 Dec 2026)

Findings at medium or higher, default settings:

| Project | Files | Medium+ | Of which high | Notes |
|---|---|---|---|---|
| Sleitnick/RbxUtil | 71 | 0 | 0 | |
| Sleitnick/Knit | 6 | 0 | 0 | |
| matter-ecs/matter | 68 | 1 | 1 | unvalidated remote handler in an example |
| MadStudioRoblox/ProfileStore | 2 | 3 | 1 | |
| Quenty/NevermoreEngine | 1833 | 16 | 9 | all nine checked by hand: real `loadstring`/`getfenv` in tools and `InvokeClient` wrappers |
| Roblox/Core-Scripts (legacy) | 402 | 97 | 7 | mostly `Instance.new(class, parent)` and legacy chat |

`rbx_api.py check` on the same six projects: no findings in matter and ProfileStore; one each in Knit and RbxUtil (a test-only service name, a deprecated call); in NevermoreEngine and Core-Scripts only deprecated calls and internal services and methods that the public API dump no longer lists.

Speed: 1833 files in about 4 s for the linter and about 1 s for the require graph.
