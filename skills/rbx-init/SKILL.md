---
name: rbx-init
description: Set up project memory for a Roblox project - detect Rojo or Studio-only, toolchain (Rokit, Wally/pesde, selene, StyLua, luau-lsp), frameworks and conventions, and write a "Roblox project" section in CLAUDE.md so every later session starts informed. Use at the start of work on a new project, or for "set up", "init", "leer mijn project kennen".
---

# Initialise a Roblox project

1. **Overview**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_inventory.py" .`
   and the toolchain: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_doctor.py" .`
   No local files? Check for the Studio MCP (`list_roblox_studios`). If connected, use `search_game_tree` on the services (ServerScriptService, ReplicatedStorage, StarterPlayer, StarterGui) to learn the structure. If not connected, explain how to enable it (see `rbx-studio`).
2. **Detect** (read only what's needed): framework (Knit, plain modules, ECS like Matter/jecs, custom), UI library (React-lua, Fusion, Vide, plain), networking library, data library (ProfileStore etc.), test framework (TestEZ, Jest-lua), naming style, module pattern, tabs vs spaces, how remotes are created and fetched.
3. **Tooling advice** (only mention, don't install unasked): pass on what `rbx_doctor.py` advises; details in `rbx-tooling`. For Studio-only projects mention Studio Script Sync as the light way to get scripts into files and git. Check whether the place uses Server Authority (`Workspace.AuthorityMode`, via `inspect_instance` or the project file) and StreamingEnabled: both change how code must be written.
4. **Write/update `CLAUDE.md`** with a section like this (keep it under ~40 lines, facts only):

```markdown
## Roblox project
- Type: Rojo (default.project.json) | Script Sync folder | Studio-only via MCP
- Engine modes: AuthorityMode Server/Automatic, StreamingEnabled on/off, SignalBehavior
- Structure: src/server -> ServerScriptService.Server, src/shared -> ReplicatedStorage.Shared, ...
- Framework: ... ; UI: ... ; Data: ... ; Networking: ...
- Conventions: --!strict in modules, camelCase functions, remotes in ReplicatedStorage.Remotes (created by server/Remotes.server.luau)
- Commands: rojo serve | selene . | stylua . | (tests)
- Rules: never change DataStore names; all remotes validated with Shared.Guard; ...
- Known issues / in progress: ...
```

If CLAUDE.md already exists, edit only this section. Show the user the section you wrote.

5. **API dump**: run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" version` once. It downloads and caches the Roblox API dump (a few MB, refreshed weekly), which lets the hook catch invented APIs offline. If the download is blocked, say so and continue.
6. **Quick health check**: `rbx_lint.py --min high --summary .`, `rbx_remotes.py .` and `rbx_graph.py .` (same `py.sh` prefix). Report counts and the top 3 issues in one short list; offer `rbx-security` / `rbx-optimize` for depth.
