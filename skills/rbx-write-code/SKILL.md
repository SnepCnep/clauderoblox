---
name: rbx-write-code
description: Write or change Roblox Luau code (server scripts, LocalScripts, ModuleScripts) to a production standard - correct client/server split, typed Luau, no deprecated APIs, no AI slop. Use for any "make/schrijf/bouw a script/system/feature" request in a Roblox project, e.g. "maak een shop systeem", "write a round system", "add a sprint ability".
---

# Write Roblox Luau code

Code that a senior Roblox engineer would merge without comments. Read `references/anti-slop.md` and `references/luau-style.md` once per session before writing. Also: `references/platform-notes.md` (what changed on the platform recently: chat rules, DataStore limits, Server Authority, input), `references/luau-types.md` for typed code, `references/deprecated.md` when touching old code.

## 1. Orient (cheap first)

- If `CLAUDE.md` has a "Roblox project" section, follow it (framework, naming, folders). If not and the task is bigger than one file, suggest `rbx-init`.
- Unknown project: run the overview instead of opening files one by one:
  `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_inventory.py" .`
- Rojo project (`*.project.json(c)`): the project file decides where a file lands. `X.client.luau` is a LocalScript, or a Client Script when the project sets `"emitLegacyScripts": false`; read the project file before naming new scripts. Remotes and other instances can be declared in the project file or a `.model.json`.
- Script Sync project (local files, no project file): write the files; Studio picks them up. Name new files by what they must become in Studio (`X.luau` module, `X.server.luau`, `X.client.luau` = Client Script, `X.local.luau` = LocalScript) and put them in a folder where that kind runs once (`rbx-tooling`, section 3). RemoteEvents, UI and values do not sync: create them from code.
- Studio-only (no local files): suggest Script Sync or Rojo. If the user stays in Studio, use the Studio MCP tools - `search_game_tree`, `script_search`, `script_read`, then `multi_edit` to write. See `rbx-studio`.
- Before adding a module to a larger codebase, check who depends on what: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_graph.py" .` (cycles, server modules required from the client, unused modules).
- Read the 1-3 files the change actually touches and copy their conventions (module pattern, naming, how remotes are fetched). Consistency beats your preference.

## 2. Decide where code runs before writing it

| Concern | Lives on |
|---|---|
| Currency, inventory, damage, rewards, cooldowns that matter, saving | Server (ServerScriptService / ServerStorage) |
| Input, camera, UI, VFX, sounds, prediction | Client (StarterPlayerScripts / StarterGui) |
| Types, constants, pure helpers, config tables | ReplicatedStorage (shared) |
| Secrets, admin lists, loot tables you don't want datamined | ServerStorage |

Specialist skills when the task is mostly one of these: `rbx-animation`, `rbx-audio`, `rbx-input`, `rbx-npc`, `rbx-localization`, `rbx-design` (UI), `rbx-datastore`, `rbx-monetization`.

The client asks, the server decides. Anything a client sends is untrusted input (see `rbx-networking`, `rbx-security`).

## 3. Write

- `--!strict` on new ModuleScripts; type public functions and data shapes (`export type`). The New Type Solver is the default now: avoid `any` as an escape hatch, use `unknown` + refinement at trust boundaries.
- Player-to-player text goes through `TextChatService`, never through your own remotes. Gameplay input for new systems: the Input Action System (`rbx-input`).
- If the place runs Server Authority (`Workspace.AuthorityMode = Server`), gameplay code follows the simulation rules in `rbx-server-authority`.
- **Never write an engine API you have not confirmed.** For any class, method, property, event or Enum item you are not certain of, check it against the real API dump first: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" verify Humanoid:MoveTo Enum.KeyCode.Space` (or the `rbx_api` MCP tool with `verify`). It answers exists / deprecated / not scriptable and suggests the nearest real name. `rbx_api.py lookup <Class>` lists a class's members.
- Modern APIs only: `task.*`, `:Connect`, constraints instead of BodyMovers, `Animator:LoadAnimation`, `Model:PivotTo`, `workspace`, `os.clock()`.
- Services at the top: `local Players = game:GetService("Players")`. Requires next. Constants in `UPPER_SNAKE`. Then types, state, functions, connections.
- Set `.Parent` last when creating instances.
- Every connection has an owner that disconnects it (player leaves, object destroyed, round ends). Clear per-player tables on `PlayerRemoving`.
- Yielding calls (DataStore, HTTP, MarketplaceService, `WaitForChild`) are wrapped and their failure is handled on purpose.
- No new dependency (Wally/pesde package, framework) without saying why and asking. Never `require(assetId)`.
- Version numbers of tools or packages: look them up online, never from memory.

The plugin's own MCP server (`devkit`) offers the same checks as tools. When they are available, prefer them over the Bash commands: `rbx_api` (verify, lookup, search) before using an API, and one `rbx_check` call after writing or changing files (lint + APIs that do not exist + require cycles; `changed=true` for the git diff). Results are compact and cached.

## 4. Verify before you say "done"

1. The lint hook runs automatically on every file you write (including a check for APIs that do not exist, once the API dump is cached); fix medium/high findings or explain why they're false positives. For a whole folder: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" check .` For several files at once:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --diff --min medium`
2. If the project has them, run `selene .` and `stylua --check .` (and `luau-lsp analyze` if configured). If you added or moved modules, re-run `rbx_graph.py` and make sure you introduced no require cycle.
3. Playtest through the Studio MCP only when the user asked for it (it is slow and costs many tokens): `start_stop_play`, exercise the feature (`character_navigation`, `user_keyboard_input`), read `get_console_output`, stop. Otherwise say it was not playtested and list what to try in Studio, short and concrete.
4. Re-read your diff against `references/anti-slop.md`. Remove anything on that list.
5. For anything touching remotes, money or saving, run the `rbx-verifier` agent (fresh eyes) before reporting done.

Report: what changed (files), how it was verified, and anything you could not verify. No victory laps.
