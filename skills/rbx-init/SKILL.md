---
name: rbx-init
description: Set up project memory for a Roblox project - detect Rojo, Studio Script Sync folders or Studio-only, toolchain (selene, StyLua, luau-lsp, Rokit, Wally/pesde), frameworks and conventions, and write a "Roblox project" section in CLAUDE.md so every later session starts informed. Use at the start of work on a new project, or for "set up", "init", "leer mijn project kennen".
---

# Initialise a Roblox project

1. **Overview**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_inventory.py" .`
   and the toolchain: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_doctor.py" .`
   A `*.project.json` or `*.project.jsonc` means **Rojo**: the inventory prints the tree and flags `emitLegacyScripts: false` (then `.client.luau` files are Client Scripts, not LocalScripts).
   Local `.luau` files without a project file are **Script Sync**: learn the structure from the folders, which are named after their Studio path (`ServerScriptService/Server/...`). Folders not named that way? Ask which Studio folder each one syncs with, and suggest renaming the directories so the scripts can tell server from client.
   No local files at all? Offer the two file workflows (`rbx-tooling`): Script Sync (lightest, Studio keeps the place) or Rojo (files are the whole truth). Only if the user wants to stay Studio-only, use the Studio MCP (`list_roblox_studios`, then `search_game_tree` on the services).
2. **Detect** (read only what's needed): framework (Knit, plain modules, ECS like Matter/jecs, custom), UI library (React-lua, Fusion, Vide, plain), networking library, data library (ProfileStore etc.), test framework (TestEZ, Jest-lua), naming style, module pattern, tabs vs spaces, how remotes are created and fetched.
3. **Tooling advice** (only mention, don't install unasked): pass on what `rbx_doctor.py` advises; details in `rbx-tooling`. Ask the user whether the place uses Server Authority (`Workspace.AuthorityMode`) and StreamingEnabled, or read them from the project file (Rojo) or, if the user wants it, with `inspect_instance`: both change how code must be written.
4. **Write/update `CLAUDE.md`** with a section like this (keep it under ~40 lines, facts only):

```markdown
## Roblox project
- Type: Rojo (default.project.json, emitLegacyScripts true/false) | Script Sync | Studio-only via MCP
- Studio MCP: only when asked (playtests, screenshots) | not connected
- Engine modes: AuthorityMode Server/Automatic, StreamingEnabled on/off, SignalBehavior
- Structure: src/server (Rojo) or ServerScriptService/Server (Script Sync) -> ServerScriptService.Server, ...
- Not in files (lives only in the place): UI in StarterGui, maps, ... ; remotes: in the project file (Rojo) or created by Shared/Remotes.luau
- Framework: ... ; UI: ... ; Data: ... ; Networking: ...
- Conventions: --!strict in modules, camelCase functions, remotes in ReplicatedStorage.Remotes (names in Shared/Remotes.luau, created by the server at start-up)
- Commands: selene . | stylua . | (tests) | rojo serve (Rojo only)
- Rules: never change DataStore names; all remotes validated with Shared.Guard; ...
- Known issues / in progress: ...
```

If CLAUDE.md already exists, edit only this section. Show the user the section you wrote.

5. **API dump**: run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" version` once. It downloads and caches the Roblox API dump (a few MB, refreshed weekly), which lets the hook catch invented APIs offline. If the download is blocked, say so and continue.
6. **Quick health check**: `rbx_lint.py --min high --summary .`, `rbx_remotes.py .` and `rbx_graph.py .` (same `py.sh` prefix). Report counts and the top 3 issues in one short list; offer `rbx-security` / `rbx-optimize` for depth.
