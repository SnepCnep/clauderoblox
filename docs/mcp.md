# The Dev Kit MCP server and client

## Server (`mcp/server.py`)

A read-only MCP server (stdio, Python 3.8+, no packages) that gives any MCP client the Dev Kit's analysis. It complements Roblox Studio's own MCP server: Studio's server edits and playtests the open place; this one analyses code on disk and knows the engine's API surface.

| Tool | What it does |
|---|---|
| `rbx_api` | Check engine APIs against the real Roblox API dump. `verify` a list (`Humanoid:MoveTo`, `Enum.KeyCode.Space`), `lookup` a class or member (signature, tags, Simulation Access), or `search` by name |
| `rbx_check` | The one call after writing or changing code: lint + APIs that do not exist + require cycles. `changed=true` checks the git diff |
| `rbx_lint` | The linter with filters (`only`, `min`), `summary`, paging, `detail` (fixes) and `explain` for one rule |
| `rbx_remotes` | Remote map with risk per remote; `risk="high"` to filter |
| `rbx_graph` | Require cycles, wrong-side requires, unused modules |
| `rbx_project` | Project and toolchain overview |
| `rbx_modernize_preview` | Dry run of the modernizer |
| `rbx_notes` | Dated notes on recent platform changes, by topic |

**Prompts** (slash commands in clients that show them, e.g. `/mcp__devkit__security_audit` in Claude Code): `security_audit`, `check_changes`, `modernize`, `release_check`.

**Resources** (read on demand, e.g. `@devkit:devkit://security-checklist`): platform notes, the anti-slop standard, the security checklist, hardening patterns, the performance playbook.

## Built to be cheap for the model

Design follows Anthropic's guidance on writing tools for agents and the Claude Code MCP documentation:

- **Few tools, small definitions.** 8 tools; the whole tool list is about 1,600 tokens. Claude Code defers tool definitions until needed, so the server's `instructions` say when to reach for it, and only `rbx_api` asks to be loaded up front.
- **Concise by default, detail on request.** Findings are grouped per file as `line rule severity`; each rule's title is printed once; fixes come with `detail=true` or `explain`.
- **Paging and a hard cap.** `offset`/`limit` everywhere; results are capped at 20,000 characters with advice on how to narrow, well below the size at which clients warn or move output to a file.
- **Errors that say what to do** (what is accepted, which path the server may read).
- **Caching.** The API dump is parsed once; lint and API results are cached per file state, and graph and remote results per project state. A repeated call on an unchanged project takes a few milliseconds.
- **Reference text is not pushed into results**: it lives in resources and prompts.

Measured on Roblox/Core-Scripts (402 Luau files), same questions, before (v0.3.0) and after:

| Call | Before | After |
|---|---|---|
| Tool list | 12 tools, ~1,930 tokens | 8 tools, ~1,580 tokens |
| Lint, medium and higher | ~8,100 tokens, 1.9 s every call | ~860 tokens (first page), 1.3 s first call, 4 ms after |
| Remote map | ~1,520 tokens, 1.5 s | ~570 tokens, 0.09 s first call, 2 ms after |
| Require graph | ~8,600 tokens, 0.6 s | ~620 tokens, 0.6 s first call, 2 ms after |
| Verify 5 APIs | ~230 tokens, 45 ms | ~110 tokens, 49 ms first call, 1 ms after |

Token figures are characters divided by four. The benchmark script is not part of the plugin; `tests/test_scripts.py` keeps the tool list under a size limit.

## Protocol support

Dual-era: legacy clients open with `initialize` (protocol 2024-11-05 through 2025-11-25). Clients on the stateless 2026-07-28 revision send per-request `_meta`, may call `server/discover`, and get `resultType`, server identity and cache hints (`ttlMs`, `cacheScope`) in results; an unsupported version is answered with error -32022 and the supported list.

## Safety

Every tool is read-only. File tools only read inside the folder the server was started in, `$CLAUDE_PROJECT_DIR`, and folders listed in `$RBX_DEVKIT_ROOTS`; other paths are refused (symlinks are resolved first). The only network access is downloading the Roblox API dump (Roblox's CDN, then the Roblox-Client-Tracker mirror on GitHub), cached for a week in `$CLAUDE_PLUGIN_DATA` or `~/.cache/roblox-devkit`. Set `RBX_API_DUMP` to a local `API-Dump.json` to work offline.

## Use it

In Claude Code the plugin starts it as `devkit` (see `/mcp`) through `scripts/devkit-mcp`: a shell script on macOS and Linux, `devkit-mcp.cmd` on Windows. Both pick the first Python 3.8+ they find. In Claude Desktop, Cursor or another client:

```json
{
  "mcpServers": {
    "roblox-devkit": {
      "command": "python3",
      "args": ["/absolute/path/to/roblox-devkit/mcp/server.py"],
      "env": { "RBX_DEVKIT_ROOTS": "/absolute/path/to/your/game" }
    }
  }
}
```
On Windows use `python` (or `py`). Clients that do not start servers in your project folder need `RBX_DEVKIT_ROOTS`.

## Client (`scripts/rbx_mcp.py`)

A small MCP client for scripts, hooks and CI: it talks to an MCP server without an AI in the loop.

```
rbx_mcp.py tools                                  # Dev Kit server: list tools
rbx_mcp.py call rbx_api '{"verify": ["Humanoid:MoveTo"]}'
rbx_mcp.py call rbx_check changed=true            # key=value arguments
rbx_mcp.py --server studio tools                  # Roblox Studio's built-in server
rbx_mcp.py --server studio schema start_stop_play # read a tool's input schema first
rbx_mcp.py --server studio studios                # list_roblox_studios
rbx_mcp.py --cmd "some other server" --era auto tools
```
`--era legacy` (default) uses the handshake every current server understands; `modern` speaks the stateless 2026-07-28 revision; `auto` probes with `server/discover` and falls back. Exit codes: 0 ok, 1 the tool reported an error, 2 the server could not be started or reached. As a library: `from rbx_mcp import McpClient`.

## What was tested

Automatically (`tests/`): both protocol eras, version rejection, tool listing and its size limit, every tool, paging, caching and cache invalidation, every error path, path guarding, resources and prompts, and the client against the Dev Kit server and a deliberately noisy legacy mock. **Not tested**: the client against a live Roblox Studio (no Studio on the build machine), the dump download from Roblox's own CDN (only the mirror), and the server inside Claude Code, Claude Desktop or Cursor.

## Claude Desktop bundle (.mcpb)

`python3 tools/build_mcpb.py` writes `dist/roblox-devkit-<version>.mcpb`. Open that file with Claude Desktop (or another MCPB host), pick your Roblox project folders when asked, and the eight tools are available there. The bundle contains only the server, the scripts and the five reference files.

- Requires Python 3.8+ on the computer (`python3` on macOS and Linux, `python` on Windows); the bundle does not ship its own Python.
- The server is started with `--root <your folders>`: it reads those folders and nothing else. Without `--root` (Claude Code) it uses the directory it was started in.
- Status: the bundle is built and its unpacked server is tested by the unit tests; installing it in Claude Desktop has not been tested yet.
