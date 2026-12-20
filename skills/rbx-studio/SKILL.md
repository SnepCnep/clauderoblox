---
name: rbx-studio
description: Work directly in Roblox Studio through the built-in Studio MCP server - connect it to Claude, read and edit scripts in the open place, explore the instance tree, run Luau, playtest, simulate input, read the output, take screenshots or video. Use for "connect Claude to Studio", "test it in Studio", "playtest", "kijk in mijn place", or any Studio-only project without local files.
---

# Roblox Studio via MCP

Studio has a built-in MCP server (the standalone `studio-rust-mcp-server` is no longer developed). Tools and setup change often; when something here does not match, the current page wins: `https://create.roblox.com/docs/studio/mcp`

**Use it on request.** The Studio MCP is slow and costs many tokens (screenshots, video, long tool results). With Script Sync or Rojo, code is edited as files and Studio picks the changes up, so the MCP is not needed for code. Call it when the user asks for a playtest, a screenshot or a look into the place, or when a project has no local files and the user wants to stay Studio-only. Otherwise end with a short list of what the user should try in Studio.

## Connect (tell the user once)

1. Update Studio. **Assistant > ... > Manage MCP Servers > Enable Studio as MCP server**. The same page has a **Quick connect** switch for Claude Code and other clients; a green indicator shows a connected client.
   Roblox also publishes an official `Roblox Studio` plugin for Claude Code (`/plugin`, search "Roblox Studio") that sets up the same server; either route works with this plugin.
2. Manual setup:
   - macOS: `claude mcp add Roblox_Studio -- /Applications/RobloxStudio.app/Contents/MacOS/StudioMCP`
   - Windows (Command Prompt): `claude mcp add Roblox_Studio -- cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat` (PowerShell: `$env:LOCALAPPDATA`)
3. Restart Claude Code with Studio open.

Tell the user what they are granting: a connected client can read and change **any place they can open in Studio**, not only the open one. Nothing is published unless they publish.

## Working rules

- **Every call takes a `studio_id`.** Get it from `list_roblox_studios`; with several Studios open, confirm which place is meant. The id can change after `close_place`: list again.
- **Explore cheaply**: `search_game_tree` (path, type, keyword, depth filters) and `inspect_instance` before reading scripts; `script_search` (max 10 results) and `script_grep` (max 50 matches) to find code; `script_read` with a line range for long scripts. For broad investigation, the `subagent` tool's `explore` type does the searching inside Studio and returns a summary, which saves context.
- **Edit with `multi_edit`** (Edit datamodel), small and targeted. Studio has no git: before larger changes call `save_place` with a version note (it saves like File > Save and never publishes; a brand-new place must be saved once by hand first). Never publish.
- **`execute_luau`** takes a `datamodel_type`: `Edit` changes the place permanently; `Server` and `Client` exist during a playtest. Use it for inspection and measurement. Make changes through `multi_edit` so they show up as script edits. Never run code that deletes or mass-modifies instances without the user's explicit OK, and never touch live DataStores from it.
- **Playtest loop**: `get_studio_state` -> `start_stop_play` -> drive the feature (`character_navigation`, `user_keyboard_input`, `user_mouse_input`; they can target UI instances) -> `get_console_output` -> `screen_capture` (screenshot by default; video only when motion or timing matters, it costs more) -> `start_stop_play` to stop. The `subagent` tool's `playtest` type can run a whole scenario. Always leave Studio stopped.
- **Docs and Roblox's own guidance**: `http_get` fetches Roblox documentation pages (use it to confirm an API exists before writing against it); `skill` returns Roblox's reference notes for topics such as debugging and device simulation.
- **Assets**: `search_asset` / `insert_asset` bring in Creator Store assets; anything inserted is untrusted code until swept for backdoors (`rbx-security`). `generate_mesh`, `generate_material`, `generate_procedural_model`, `generate_animation`, `generate_avatar` create content: say what will be created before calling them. `upload_image` uploads to the user's account: ask first.
- **Place management** (`list_place`, `open_place`, `close_place`): only on request. `list_place` works only from the start page.
- **`submit_feedback`** sends a report to Roblox: ask before sending.

## Calling Studio from scripts

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_mcp.py" --server studio tools` connects to Studio's MCP server without an AI in the loop: list tools, print a tool's schema (`schema <tool>`), or call one (`call <tool> '{...}'`). Useful for repeatable checks (a smoke test script, CI on a machine with Studio). Read the schema before calling; this client has been tested against the Dev Kit server and a mock, not yet against a live Studio.

## Studio-only projects

The plugin's Python scripts need files. Recommend, in this order:
1. Studio Script Sync on the script folders (right-click > Script Sync > Sync with Directory...): files appear on disk, both directions stay in sync, and the scripts, the lint hook and git work. The lightest step.
2. Rojo with `rojo syncback` for a fully file-based project (remotes, values and models in files too).
3. Stay in Studio: replace the scripts with `script_grep` searches (patterns are listed in `rbx-security` and `rbx-optimize`).
