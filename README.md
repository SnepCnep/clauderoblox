# Roblox Dev Kit

A Claude plugin for Roblox (Luau) development: 32 skills, 7 agents, 13 scripts, an automatic lint hook and its own token-efficient MCP server. It writes secure, fast, modern Luau, audits games for exploits and data loss, designs UI that does not look generated, helps you remake and modernize games, and holds every output to an anti-AI-slop standard.

Works with **Rojo** and **Studio Script Sync**, both fully supported: the plugin reads your project file or your sync folders to know what every script becomes in Studio and where it runs. **Studio-only** places work through Roblox Studio's built-in MCP server.

Nederlands: [README.nl.md](README.nl.md)

## Install

```
/plugin marketplace add SnepCnep/clauderoblox
/plugin install roblox-devkit@roblox-devkit
```

Needs Python 3.8+ for the scripts and hook (no packages). Without Python the plugin still works; the hook stays silent.

Optional: connect Roblox Studio's MCP server ([docs/studio-mcp.md](docs/studio-mcp.md)) for playtests and screenshots. It is slow and costs many tokens, so the plugin only uses it when you ask; with Rojo or Script Sync, Claude edits the files and Studio picks them up.

## What's inside

| | |
|---|---|
| **Build** | `rbx-init`, `rbx-architecture`, `rbx-write-code`, `rbx-networking`, `rbx-datastore`, `rbx-monetization`, `rbx-input`, `rbx-npc`, `rbx-animation`, `rbx-audio`, `rbx-localization`, `rbx-camera`, `rbx-vfx`, `rbx-lighting`, `rbx-game-design` |
| **Fair multiplayer** | `rbx-server-authority` (server-authoritative physics with prediction and rollback) |
| **Design & remakes** | `rbx-design` (UI system, game feel, phone/console/PC), `rbx-remake` (modernize your old game, or remake a game concept with original code and assets) |
| **Quality** | `rbx-security`, `rbx-optimize`, `rbx-deslop`, `rbx-review`, `rbx-debug`, `rbx-testing`, `rbx-release-check` |
| **Make assets** | `rbx-make-sfx` (sound effects as WAV), `rbx-make-emoji` (emoji, stickers and icons as PNG + sprite sheet), `rbx-make-3d` (detailed models and scenes as GLB with baked colours, library of 64, smooth or stud style, incl. vehicles), and the effect generator in `rbx-vfx` |
| **Make a GUI** | `rbx-make-gui`: HUD, shop, inventory, dialogs and toasts in the simulator style as one Luau module, with a layout picture |
| | Details and limits: [docs/makers.md](docs/makers.md) |
| **Workflow** | `rbx-studio` (built-in Studio MCP), `rbx-tooling` (Script Sync, Rojo, Rokit, selene, StyLua, luau-lsp, CI), `rbx-liveops` (analytics, safe updates, flags) |
| **Agents** | `rbx-architect`, `rbx-security-auditor`, `rbx-perf-analyst`, `rbx-verifier`, `rbx-ui-reviewer`, `rbx-playtester` (all read-only) and `rbx-remaker` |
| **API truth** | `rbx_api.py` and the `rbx_api` tool check code against the real Roblox API dump: invented methods, classes, services and Enum items are caught before they reach Studio |
| **MCP** | `devkit` server: 8 read-only tools with compact, cached, paged results, plus prompts and resources (works in Claude Code, Claude Desktop, Cursor ...) and `rbx_mcp.py`, a client for scripts and CI that can also call Roblox Studio's MCP server |
| **Scripts** | `rbx_lint.py` (68 rules, including where each script runs, from your Rojo project or Script Sync folders), `rbx_remotes.py` (attack-surface map), `rbx_graph.py` (require cycles, wrong-side requires, dead modules), `rbx_inventory.py`, `rbx_doctor.py` (toolchain check), `rbx_modernize.py` (safe automatic modernization with backups) |
| **Hook** | Lints every Luau file Claude writes, checks it for APIs that do not exist, and returns the findings on the changed lines to Claude |
| **Extras** | Project templates, `rbx-terse` output style, 9 eval cases, a `full-audit` workflow, and three skills to paste into Studio Assistant (`studio-skills/`) |

Details: [MCP server and client](docs/mcp.md) · [getting started](docs/getting-started.md) · [skills](docs/skills.md) · [agents](docs/agents.md) · [scripts](docs/scripts.md) · [lint rules](docs/lint-rules.md)

## Principles

- **The server decides.** Every remote is treated as public input from an exploiter.
- **Current platform rules.** Server Authority, TextChatService-only chat, per-experience DataStore limits, the Input Action System: the skills carry dated notes with sources and tell Claude to re-check them.
- **No invented APIs.** Engine APIs are verified against the API dump, not recalled.
- **Scripts first, then reading.** Cheap local scans point Claude at the few lines worth reading, which saves tokens.
- **Leads, not verdicts.** Scanner findings are confirmed in the code before they are reported. The rules are calibrated on real open-source Roblox code ([numbers](docs/scripts.md)).
- **Verify before "done".** Every skill ends with lint, the API check and the anti-slop check, plus a Studio playtest when you ask for one. Judging agents cannot edit files.
- **No numbers from memory.** Versions, limits and quotas are looked up in current docs.
- **Remakes copy ideas, not assets.** Game design can be reused; scripts, meshes, images, sounds and branding of other games cannot.

## Try it

- "Set up this project"
- "Get my Studio scripts into files with Script Sync"
- "Make a shop where players buy speed coils with coins"
- "Is my game safe from exploiters?"
- "People are speed hacking in my racing game"
- "My server lags after 20 minutes"
- "Redesign my inventory UI, it looks bad on phones"
- "Remake my 2017 obby with modern code"
- "Get my Studio game into git"
- "Is this ready to publish?"

## Development

```
python3 -m unittest discover tests      # 71 tests
python3 tools/check_skill_apis.py       # every API named in the skills must exist in the API dump
claude plugin validate .
claude plugin eval .                    # 9 eval cases, uses your Claude account
python3 scripts/rbx_lint.py --list-rules   # regenerate docs/lint-rules.md after changing rules
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licence: MIT. Not affiliated with Roblox Corporation.
