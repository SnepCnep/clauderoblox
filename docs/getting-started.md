# Getting started

1. **Install** the plugin (see README) and restart Claude Code.
2. **Open your project folder**: your Rojo project or the folder with your Script Sync directories. No files yet? Say "set up Script Sync" or "set up Rojo" and `rbx-tooling` walks you through it. Studio-only games can also work through the Studio MCP: [studio-mcp.md](studio-mcp.md).
3. Say **"set up this project"**. `rbx-init` scans the project and toolchain, writes a short "Roblox project" section in `CLAUDE.md`, and runs a quick health check.
4. Work normally. Ask for features, fixes, reviews. The lint hook checks every Luau file Claude writes.

## Typical flows

**New feature**: rbx-architecture (if it spans systems) -> rbx-write-code -> rbx-verifier agent -> you try it in Studio (or ask Claude for a playtest through the Studio MCP).

**Security pass**: rbx-security-auditor agent (read-only report) -> fix in the main session -> rbx-playtester tries the exploits again.

**Cheaters in a physics game**: rbx-server-authority (is it a fit, migration, testing under latency).

**Lag**: rbx-perf-analyst agent (measures with Studio) -> rbx-optimize fixes -> re-measure.

**New UI**: rbx-design (brief, theme tokens, build) -> rbx-ui-reviewer agent looks at it in Studio -> fix.

**Old game**: rbx-remake -> backup -> backdoor sweep -> `rbx_modernize.py` dry run -> apply -> MANUAL list per system with rbx-remaker -> rbx-verifier.

**Messy codebase**: `rbx_graph.py` -> rbx-architecture (break cycles, move logic to the right side).

**Before publishing**: rbx-release-check, then rbx-liveops for the rollout and rollback plan.

## Catching invented APIs

`rbx-init` downloads the Roblox API dump once (cached, refreshed weekly). From then on the hook flags services, classes, Enum items and service methods that do not exist as soon as Claude writes them, and Claude verifies uncertain APIs with the `rbx_api` tool before using them.

## Options

- `.rbxlint.json` in your project turns rules off, changes severities and excludes folders (template in `templates/`).
- `/output-style roblox-devkit:rbx-terse` gives short, evidence-first replies.
- `templates/` has starter files: selene, StyLua, `.luaurc`, gitignore, CI, and a Rojo project file.
- `/roblox-devkit:full-audit` is a workflow that audits a whole game with one agent per system and a second pass that tries to disprove each finding (it uses many agents; try it on one folder first).
- `studio-skills/` has three skills to paste into Studio Assistant so the core rules also apply inside Studio.
- `evals/` holds nine test cases for `claude plugin eval .` if you change the plugin.

## Saving tokens

- Scripts run locally and print only what matters; Claude reads the flagged lines, not the whole game.
- Reviews default to `git diff`, not the whole repo.
- Whole-game audits run in agents, so their file reading does not fill your main conversation.
- In Studio, the built-in `subagent` tool can explore the place and return a summary.

## Windows

The hook and scripts run through `bash` (Git Bash, which Claude Code uses on Windows when it is installed) and find Python as `python3`, `python` or `py -3`. Without Git Bash the hook cannot start and Claude Code shows a "hook failed" notice; everything else keeps working.

The MCP server does not need Git Bash: Claude Code starts `scripts/devkit-mcp.cmd`, which looks for `py -3`, `python` and `python3` in that order. If `/mcp` shows `devkit` as failed, run `py -3 --version` in a terminal: the server needs Python 3.8 or newer.
