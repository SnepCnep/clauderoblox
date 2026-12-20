---
name: rbx-tooling
description: Set up or repair the Roblox development toolchain - Studio Script Sync or Rojo (both supported), rojo syncback, Rokit, Wally/pesde packages, selene, StyLua, luau-lsp type checking, .luaurc aliases, git, CI. Use for "Script Sync", "sync my scripts to files", "VS Code met Roblox", "get my Studio game into git", "linter/formatter", "set up Rojo", "wally install fails", "rojo won't sync", "CI for my Roblox game".
---

# Tooling

## 1. Look before changing

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_doctor.py" .`

It prints the workflow in use, installed tools with versions, what the project pins, and concrete advice. Never install or upgrade tools without asking; never write a version number from memory: let `rokit add <owner>/<repo>` resolve the latest, or look the release up.

## 2. Choose the workflow (ask if unclear)

| Workflow | Use when | Trade-off |
|---|---|---|
| **Studio Script Sync** (built in) | Studio stays the home of the place; scripts are edited as files, by you or by Claude, and committed to git | Only scripts and folders sync; UI, remotes and parts stay in the place |
| **Rojo** | Code-first teams; files are the source of truth for more than scripts; CI builds the place | Needs a project file and a running `rojo serve`; assets still live in Studio or model files |
| **Studio only** + Studio MCP | No local files at all | No git; every read and edit goes through the Studio MCP, which costs far more tokens |

Both are fully supported. Follow what the project uses: a `*.project.json` or `*.project.jsonc` means Rojo. For a new project, ask: Script Sync is the lighter start; Rojo fits when the files should hold more than scripts (remotes, values, models), when CI builds the place, or with Wally packages.

## 3. Studio Script Sync

Facts from `https://create.roblox.com/docs/scripting/sync` (checked 2026-12-20; the page wins if it changed):

- **Start**: in the Explorer select one or more folders, right-click > **Script Sync > Sync with Directory...**, pick a directory. **Script Sync > Reveal in Explorer** opens it; **Stop Sync** ends it. Roblox advises syncing folders rather than single scripts: child folders and scripts follow automatically. Studio resumes the sync when the place is opened again.
- **Two-way**: edits on disk reach Studio and the other way round, including create, rename, move and delete of children. Changes made while Studio was closed, or conflicts, open a dialog with **Keep Studio / Keep Disk**.
- **File names** (official table):

| On disk | In Studio |
|---|---|
| `X.luau` | ModuleScript |
| `X.server.luau` | Script, RunContext Server |
| `X.client.luau` | Script, RunContext **Client** (Rojo makes a LocalScript of this name) |
| `X.local.luau` | LocalScript |
| `X.legacy.luau` | Script, RunContext Legacy |
| `X.plugin.luau` | Script, RunContext Plugin |
| `X/` | Folder |
| `X/init.*.luau` | script with children; type from the rules above |

- **Where each kind runs** (`https://create.roblox.com/docs/scripting/locations`): a Client Script runs in ReplicatedStorage; in StarterPlayerScripts or StarterCharacterScripts **both the original and the copy run**. LocalScripts run in the Starter containers and ReplicatedFirst, not in ReplicatedStorage. Legacy Scripts run only in server containers such as ServerScriptService and Workspace. Nothing runs from ServerStorage. Roblox's advice: one Client Script in ReplicatedStorage, one Server Script in ServerScriptService, everything else in ModuleScripts. The `RBX-L` lint rules catch the wrong combinations.
- **Only Script, LocalScript, ModuleScript and Folder sync.** Other instances in a synced folder are ignored, and Roblox advises against syncing folders that mix scripts with other instances. So: create RemoteEvents from code at start-up in one module; build UI in code (`rbx-make-gui`) or keep ScreenGuis outside the synced folders (a single script inside a ScreenGui can be synced on its own).
- **No attributes or tags on synced scripts**: Script Sync ignores them, which can lose data. Put configuration in a module or on non-script instances.
- **Names** must be valid file names, without duplicates among siblings. **Deleting a synced root**: Stop Sync first, then delete the files, then the instance. **Limits**: 10,000 scripts per top-level synced instance, 128 top-level synced instances.
- **Team Create** works with Script Sync; two people editing the same synced script at the same time overwrite each other.
- **Editor**: Roblox recommends the Luau Language Server extension plus its companion Studio plugin (the plugin supplies the instance tree, so no sourcemap is needed). selene and StyLua work on the files as usual.

**Layout convention for this plugin**: put one sync directory per synced folder, named after its Studio path, in one git repository:

```
my-game/
  ServerScriptService/Server/     <- ServerScriptService.Server
  ReplicatedStorage/Shared/       <- ReplicatedStorage.Shared
  ReplicatedStorage/Client/       <- ReplicatedStorage.Client
  StarterPlayerScripts/<Name>/    <- only if LocalScripts are needed
```

The container names in the path let `rbx_lint.py` and the other scripts tell server code from client code and check where each script runs. Commit the directories; the place itself (UI, maps, remotes made in Studio) is not in git, so save versions in Studio too.

**Working this way** (Script Sync and Rojo alike): Claude edits the files and Studio picks the change up; no Studio MCP is needed for code. Verify with lint and the API check, then tell the user what to try in Studio. Use the Studio MCP only when the user asks for a playtest or screenshot.

## 4. Rojo

Facts from the Rojo 7.8.1 source and changelog (checked 2026-12-20; rojo.space still documents only `.lua`, the source accepts `.lua` and `.luau`):

- **File names**, decided by the project's `emitLegacyScripts` (added in 7.4, default `true`):

| On disk | `emitLegacyScripts` true (default) | `emitLegacyScripts` false |
|---|---|---|
| `X.server.luau` | Script, RunContext Legacy | Script, RunContext Server |
| `X.client.luau` | **LocalScript** | Script, RunContext **Client** |
| `X.plugin.luau` | Script, RunContext Plugin | same |
| `X.luau`, `init.luau` | ModuleScript | same |
| `X/init.server.luau` etc. | the folder becomes that script | same |

  Rojo has no `.local` or `.legacy` names. `syncRules` (7.5+) map a pattern to a kind: `{"pattern": "*.local.luau", "use": "legacyClientScript"}`; other kinds include `legacyServerScript`, `runContextServerScript`, `runContextClientScript`, `moduleScript`.
- **Project file**: `default.project.json` or `.jsonc` (7.7+, comments and trailing commas allowed). `tree` nodes take `$className`, `$path` (relative to the project file; `{"optional": "path"}` for a path that may be missing), `$properties`, `$ignoreUnknownInstances`; every other key is a child instance. Top-level fields include `name`, `servePort`, `globIgnorePaths`, `emitLegacyScripts`, `syncRules`.
- **More than scripts**: a node with `$className` creates an instance (`"BuyItem": {"$className": "RemoteEvent"}`); `.model.json` describes small hand-written models such as a RemoteEvent; `.meta.json` sets properties next to a script; `.rbxm`/`.rbxmx` models, `.txt` (StringValue), `.csv` (LocalizationTable), `.json`/`.toml` (ModuleScript returning a table). So with Rojo, remotes can be declared in the project instead of created in code.
- **Commands**: `rojo serve` with the Rojo Studio plugin connected; `rojo build -o game.rbxlx`; `rojo sourcemap` for luau-lsp; `rojo syncback` (7.7+) turns an existing place into files.
- **Where things run** follows the same Roblox rules as Script Sync (section 3). With the default `emitLegacyScripts`, client code is LocalScripts in StarterPlayerScripts (the template). With `emitLegacyScripts: false`, map client code to ReplicatedStorage: a Client Script in StarterPlayerScripts runs twice. `rbx_lint.py` reads the project file, `emitLegacyScripts` and `syncRules` and checks every mapped script (rules RBX-L001 to L003).

## 5. Baseline project files

Templates live in `${CLAUDE_PLUGIN_ROOT}/templates/` (copy, then adapt; none contains version numbers that go stale):
- `default.project.json` - Rojo only: src/server, src/client, src/shared mapping
- `selene.toml` - `std = "roblox"`
- `stylua.toml` - Luau syntax, tabs, sorted requires
- `.luaurc` - strict mode + `@Shared`-style aliases
- `gitignore` - sourcemap, lockfiles to keep, place lock files
- `rbxlint.json` - config for this plugin's linter
- `ci.yml` - GitHub Actions: Rokit install, selene, StyLua check, this plugin's linter

Toolchain: `rokit init`, then `rokit add rojo-rbx/rojo`, `rokit add Kampfkarren/selene`, `rokit add JohnnyMorganz/StyLua`, `rokit add JohnnyMorganz/luau-lsp`, and `rokit add UpliftGames/wally` if packages are used. Commit `rokit.toml`. A project with `aftman.toml` keeps working with Rokit.

## 6. Type checking outside Studio

- **Script Sync**: in the editor, the Luau Language Server extension with its companion Studio plugin gets the instance tree from Studio; no sourcemap needed. On the command line (CI), `luau-lsp analyze` has no instance tree, so `require` paths through `script.Parent` resolve only partly: rely on `rbx_lint.py` and `rbx_api.py check` there.
- **Rojo**: `rojo sourcemap default.project.json -o sourcemap.json` (add `--watch` while developing; gitignore the file), then `luau-lsp analyze` with Roblox type definitions and the sourcemap; get the exact flags and definition file URLs from the luau-lsp README (they change).

## 7. Packages

Wally: `wally.toml` with a realm per dependency (`shared`/`server`), `wally install`, commit `wally.lock`, map `Packages` in the project file (Rojo). With Script Sync the `Packages` directory would have to be synced into Studio as its own folder; that has not been tested with this plugin, so say so and check it in Studio. Types for packages need `wally-package-types` after install. pesde is the alternative some projects use; follow what is there. Vet a package before adding it (maintained? source readable?) and say why it is needed.

## 8. The Dev Kit MCP server in other clients

In Claude Code the plugin starts its `devkit` MCP server itself. For Claude Desktop, Cursor or another MCP client, add it by hand (see `docs/mcp.md` in the plugin): command `python3` (or `python`), argument the path to `mcp/server.py`, working directory the game project. It is read-only and only reads inside the project folder.

## 9. Common failures

- Script Sync: a client script runs twice: it is `X.client.luau` in StarterPlayerScripts or StarterCharacterScripts (RBX-L001). A script never runs: wrong kind for its container (RBX-L003).
- Script Sync: a RemoteEvent, value or GUI "disappeared" from the files: only scripts and folders sync; create remotes in code or keep them outside synced folders.
- Script Sync: sync stopped after reopening the place: a conflict is waiting (default "Do not resume"); resolve it with Keep Studio / Keep Disk after checking which side is newer.
- Rojo connected but nothing changes: the edited path is not in the project tree, or two project files are being served.
- Studio shows old code after sync: Team Create drafts or a script edited in Studio at the same time; pick one source of truth.
- `require` cannot find a module in the editor only: stale `sourcemap.json` or missing `.luaurc` alias.
- selene flags Roblox globals: missing `std = "roblox"`.

## Verify

Re-run `rbx_doctor.py`; run `selene .` and `stylua --check .`; ask the user to confirm a sync round-trip with a one-line change (Studio shows it in the script). Report what was installed or changed, and what the user still has to do in Studio. Then `../rbx-write-code/references/anti-slop.md`.
