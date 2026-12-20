# Connect Roblox Studio

Optional. With Script Sync you do not need it for code: Claude edits the files and Studio picks them up. The plugin uses the Studio MCP only when you ask for a playtest, a screenshot or a look into the place, because it is slow and costs many tokens.

Roblox Studio has a built-in MCP server. (The older standalone `Roblox/studio-rust-mcp-server` is no longer developed.) Official guide: https://create.roblox.com/docs/studio/mcp

1. Update Roblox Studio.
2. In Studio: **Assistant > ... > Manage MCP Servers** -> turn on **Enable Studio as MCP server**. There's a Quick connect for Claude Code on that page.
   Roblox also publishes an official `Roblox Studio` plugin for Claude Code that sets this up (`/plugin`, search "Roblox Studio").
3. Or add it manually:
   - macOS: `claude mcp add Roblox_Studio -- /Applications/RobloxStudio.app/Contents/MacOS/StudioMCP`
   - Windows (Command Prompt): `claude mcp add Roblox_Studio -- cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat`
4. Restart Claude Code with Studio open. A green indicator in Studio's MCP settings shows a connected client.

Know what you grant: a connected client can read and change any place you can open in Studio, not only the open one. Nothing is published unless you publish.

What Claude can then do: find and edit scripts, inspect the instance tree, run Luau, start/stop playtests, move the character and press keys, read the output log, take screenshots or short videos, search docs, save a version of the place, and insert or generate assets (only when you ask). See `skills/rbx-studio/SKILL.md` for the rules Claude follows (no publishing, ask before bulk changes, save a version first).
