---
name: rbx-tooling
description: Set up or repair the Roblox development toolchain - Rojo or Studio Script Sync, rojo syncback, Rokit, Wally/pesde packages, selene, StyLua, luau-lsp type checking, sourcemaps, .luaurc aliases, git, CI. Use for "set up Rojo", "VS Code met Roblox", "get my Studio game into git", "linter/formatter", "wally install fails", "rojo won't sync", "CI for my Roblox game", "Script Sync".
---

# Tooling

## 1. Look before changing

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_doctor.py" .`

It prints the workflow in use, installed tools with versions, what the project pins, and concrete advice. Never install or upgrade tools without asking; never write a version number from memory: let `rokit add <owner>/<repo>` resolve the latest, or look the release up.

## 2. Choose the workflow (ask if unclear)

| Workflow | Use when | Trade-off |
|---|---|---|
| **Studio only** + Studio MCP | Builders, small teams living in Studio | No git diff of code; the plugin's Python scripts cannot see the code |
| **Studio Script Sync** (built in) | Studio stays the source of truth, but scripts should be editable in an editor and committed to git | File sync only: no project file, no sourcemap by itself, non-script instances stay in the place |
| **Rojo** | Code-first teams; files are the source of truth; CI builds | Needs a project file; assets still live in Studio or separate model files |

Existing place into files: `rojo syncback` (Rojo 7.7+) or start Script Sync on the script folders. Script file names are the same in both: `X.server.luau`, `X.client.luau`, `X.luau`, `init.*.luau` (Script Sync adds `X.local.luau`, `X.legacy.luau`, `X.plugin.luau`).

## 3. Baseline project files

Templates live in `${CLAUDE_PLUGIN_ROOT}/templates/` (copy, then adapt; none contains version numbers that go stale):
- `default.project.json` - src/server, src/client, src/shared mapping
- `selene.toml` - `std = "roblox"`
- `stylua.toml` - Luau syntax, tabs, sorted requires
- `.luaurc` - strict mode + `@Shared`-style aliases
- `gitignore` - sourcemap, lockfiles to keep, place lock files
- `rbxlint.json` - config for this plugin's linter
- `ci.yml` - GitHub Actions: Rokit install, selene, StyLua check, this plugin's linter

Toolchain: `rokit init`, then `rokit add rojo-rbx/rojo`, `rokit add Kampfkarren/selene`, `rokit add JohnnyMorganz/StyLua`, `rokit add JohnnyMorganz/luau-lsp`, and `rokit add UpliftGames/wally` if packages are used. Commit `rokit.toml`. A project with `aftman.toml` keeps working with Rokit.

## 4. Type checking outside Studio

1. `rojo sourcemap default.project.json -o sourcemap.json` (add `--watch` while developing; gitignore the file).
2. `luau-lsp analyze` needs Roblox type definitions and the sourcemap; get the exact flags and definition file URLs from the luau-lsp README (they change). Add a script or CI step once it runs clean.
3. In editors, the Luau LSP extension plus its companion Studio plugin gives the same data without Rojo (works with Script Sync).

## 5. Packages

Wally: `wally.toml` with a realm per dependency (`shared`/`server`), `wally install`, commit `wally.lock`, map `Packages` in the project file. Types for packages need `wally-package-types` after install. pesde is the alternative some projects use; follow what is there. Vet a package before adding it (maintained? source readable?) and say why it is needed.

## 6. The Dev Kit MCP server in other clients

In Claude Code the plugin starts its `devkit` MCP server itself. For Claude Desktop, Cursor or another MCP client, add it by hand (see `docs/mcp.md` in the plugin): command `python3` (or `python`), argument the path to `mcp/server.py`, working directory the game project. It is read-only and only reads inside the project folder.

## 7. Common failures

- Rojo connected but nothing changes: the edited path is not in the project tree, or two project files are being served.
- Studio shows old code after sync: Team Create drafts or a script edited in Studio at the same time; pick one source of truth.
- `require` cannot find a module in the editor only: stale `sourcemap.json` or missing `.luaurc` alias.
- selene flags Roblox globals: missing `std = "roblox"`.

## Verify

Re-run `rbx_doctor.py`; run `selene .` and `stylua --check .`; confirm a sync round-trip with a one-line change. Report what was installed or changed, and what the user still has to do in Studio. Then `../rbx-write-code/references/anti-slop.md`.
