# Changelog

## 0.10.0 - 2026-12-20
Rojo and Studio Script Sync are both fully supported: the plugin reads your Rojo project file or your Script Sync folders to know what every script becomes in Studio and where it runs. Facts checked against Roblox's Script Sync and script-location pages (2026-12-18) and the Rojo 7.8.1 source and changelog.
- **Where scripts run** (new lint rules): RBX-L001 a Client Script in StarterPlayerScripts or StarterCharacterScripts runs twice; RBX-L002 a Server Script in a container that replicates to clients; RBX-L003 a script that never runs where it sits (anything in ServerStorage, a LocalScript in ReplicatedStorage, a Legacy Script outside server containers). 68 rules.
- **Rojo**: the rules read `*.project.json` and `*.project.jsonc` (comments and trailing commas), `$path` mappings including `{"optional": ...}`, `emitLegacyScripts` (`.client.luau` is a LocalScript by default, a Client Script when it is false) and `syncRules`. `rbx-tooling` has a Rojo section from the source (file names per `emitLegacyScripts`, project format, remotes and other instances in files, serve/build/sourcemap/syncback). `rbx-architecture` shows Roblox's recommended layout as a Rojo project with remotes in the project file. `rbx_inventory.py` and `rbx_doctor.py` now read `.jsonc` projects; the inventory's old comment stripping cut `//` inside strings and crashed on an optional `$path`.
- **Studio Script Sync**: `rbx-tooling` has a Script Sync section (how to start it, the official file-name table, what does and does not sync, conflicts, Team Create, limits, editor set-up) and a layout convention: one sync directory per Studio folder, named after its Studio path. In Script Sync `X.client.luau` is a Client Script and `X.local.luau` a LocalScript; files without a Rojo project are treated as Script Sync.
- **Studio MCP on request**: skills and the verifier agent playtest through the Studio MCP only when you ask for it, and otherwise list what to try in Studio. The MCP is slow and costs many tokens, and with files on disk it is not needed for code.
- `rbx_remotes.py` follows helper functions that create or use a remote by a name passed in (`Net.register("Buy")`). Before, it listed the helper's variable as a remote.
- Fix: a `.legacy.luau` script in a client folder was treated as client code; Legacy Scripts are always server-side.
- `rbx_doctor.py` says when Script Sync files are not under a folder named after their Studio container, and only mentions the Studio MCP launcher when there are no Luau files.
- Fix: the plugin's MCP server (`devkit`) failed to start on Windows with "Connection closed". It was started through `bash`, and Windows can find the WSL `bash.exe` before Git Bash; with no WSL distro that has bash, nothing starts. It now starts through `scripts/devkit-mcp`, which Windows runs as `devkit-mcp.cmd` and macOS and Linux as a shell script. Neither needs Git Bash.
- New eval case `script-sync-client-placement`. Tests: 71.

## 0.9.2 - 2026-12-20
- **API check used an old dump**: `rbx_api.py` asked `setup.rbxcdn.com/versionQTStudio` for the Studio version, but that address is stuck on an old build. The dump it got had 682 classes instead of about 980, so real APIs such as `HttpService:GetSecret`, `TextChannel:SetDirectChatRequester` and the Server Authority calls (`RunService:BindToSimulation`, `SetPredictionMode`) were reported as invented. The version now comes from `clientsettings.roblox.com`.
- A dump with fewer than 850 classes is refused, both when downloading and when reading the cache. An old cache is replaced on the next online run; until then the lint hook skips the API checks instead of reporting false errors.
- Tests: 63. The hook test now cleans up its git folder on Windows too.

## 0.9.1 - 2026-12-19
- **Block previews show the real result**: `--style blocks` now uses the flat design colours on the stud grid, the same data the parts export writes, lit like plastic; `preview --outline` draws the black outline. `--shaded` brings gradients back. Default studs for blocks is now the square stud mark.
- Treadmill redesigned on the stud grid (chunky console with a face, striped belt, side rails) so nothing disappears at one-stud blocks.

## 0.9.0 - 2026-12-19
After comparing the output with real Creator Store stud packs model by model.
- **Character scale**: every library model now has a real size (a character is 5 studs: house 20 tall, car 17 long, egg 5.5). `"scale"` in a spec, `--scale` on the command line; `make` prints the size in studs and in character-heights; previews draw a 5-stud figure beside the model.
- **Real Parts export**: `--style blocks --parts` writes `<name>.rbxmx` and `<name>.build.luau`: ordinary Parts with stud surfaces, merged into few boxes, flat design colours, on the stud grid, optional black outline (`--outline`). This is how the store's stud packs are built (their pet-egg pack is parts only, about 46 per egg).
- **Stud styles split in two**: `--style stud` keeps the shapes and adds chunky round studs on every free flat top; `--style blocks` rebuilds from big cubes (default 10 along the longest side, was 18) with `--studs mark` (the square stud marks on every face), `round`, `all` or `none`; `--block-size` for an exact cube size.
- **New: GUI maker** `rbx_gui.py` + skill rbx-make-gui: HUD buttons with badges, currency pills, main value, XP bar, shop and inventory windows with banner and grid cards, dialogs and toasts as one client module with open, close, setValue, setBar, notify and onAction; three themes; a layout preview picture. Reference `gui-style.md` with what good Roblox GUIs have in common.
- Total: 32 skills, 13 scripts, 61 tests.

## 0.8.0 - 2026-12-19
Stud style, vehicles and simulator props, after looking at the Creator Store's stud and vehicle categories.
- **Stud style**: `--style stud` (or `"style": "stud"` in a spec) rebuilds any model from blocks on a grid with round studs, keeping its colours; `--blocks` sets how chunky, `--studs top|all|none` where the studs go. Works on the whole library and on custom specs. New `brick` shape for single studded bricks.
- **Vehicles (13)**: sports car, police car, pickup truck, monster truck, bus, formula racer, tank, tractor, steam train, helicopter, airplane, speedboat, UFO. Generic designs, front at +Z, wheels as their own named parts so `--split` keeps them separate for rigging.
- **Simulator props (15)**: egg, striped egg, ore, shop stand, gift box, apple, bench, pickaxe, gears, machine, treadmill, portal, pedestal, fish, sofa. New `gear` shape.
- Library total: 64 models. Skill rbx-make-3d: sections for stud style, vehicles (including what it takes to make one drive) and models from other sources.
- Tests: 57.

## 0.7.0 - 2026-12-19
The 3D maker rebuilt for detailed models.
- **New geometry kernel** (`_geom.py`): rounded boxes, capsules, smooth lathes, tubes swept along paths with varying radius, bevelled and smoothed extrusions, arches, wedges, and **blobs** (spheres, ellipsoids, capsules and boxes melted into one organic surface, with carving). Modifiers: subdivide, round (Loop subdivision), smooth, noise, inflate, twist, taper, bend, bulge.
- **Colour baked into the mesh**: gradients, darker creases and lighter ridges, per-face variation, ground shading. Output is `.glb` with vertex colours, so a model imports as one MeshPart in full colour; parts with a material (Neon, Glass) become their own mesh. Crease-aware normals give smooth curves with crisp edges.
- **Spec language**: mirror, repeat and radial copies with random variation, groups, reusable components, and `{"use": "lib:<model>"}` to place library models in a bigger scene.
- **Library of 36 models** (was 13 simple ones): trees, rock, bush, mushroom, cactus, crystals, flower, sword, shield, axe, potion, chest, barrel, crate, lantern, campfire, coin, gem, crown, key, bomb, trophy, house, tower, well, fence, lamp post, signpost, rocket, pirate ship, cloud, slime, snowman, duck. Three detail levels. `spec <name>` prints any of them as an editable example; `example-scene` is a campsite built from them.
- **Preview renderer** with depth buffer, smooth shading and views from several sides; `shapes` lists every building block with its arguments.
- Meshes above 20,000 triangles are split automatically. `check` reads GLB and OBJ.
- Skill rbx-make-3d rewritten around a look-and-improve loop, with `references/modeling.md` (recipes per subject, mistakes to look for).
- Tests: 54.

## 0.6.0 - 2026-12-19
Asset makers. All standard-library Python; all write files only where you point `--out`.
- **`rbx_sfx.py` + skill rbx-make-sfx**: sound effects synthesised from oscillators and noise (17 presets, layered specs, variations, upload checks). 16-bit mono WAV.
- **`rbx_emoji.py` + skill rbx-make-emoji**: original emoji, stickers and icons drawn from shapes with antialiasing, in the game's palette (21 designs or a spec); sprite sheet with padding and colour bleed against dark fringes; Luau module with the rects.
- **`rbx_mesh.py` + skill rbx-make-3d**: low-poly OBJ models from boxes, cylinders, cones, spheres, tori, lathes and extruded outlines (13 presets or a spec); preview picture; triangle and closed-surface checks, also for OBJ files from elsewhere.
- **`rbx_vfx.py`** (in skill rbx-vfx): generates a client-side effects module (`play`, `attach`) from 10 presets or a spec, plus five particle textures. Every ParticleEmitter property it can write is verified against the API dump.
- Platform notes: upload requirements for audio, images and meshes; model generation API status; why custom emoji cannot go inside chat messages.
- The `.mcpb` bundle stays read-only: the makers are not part of it.
- Total: 31 skills, 12 scripts, 50 tests.

## 0.5.0 - 2026-12-19
- **New skills (4)**: rbx-camera (custom cameras, cutscenes, shake, screen-to-world, 2D and orthographic with its beta status), rbx-vfx (particles, flipbooks, beams, trails, client-side playback, pooling, overdraw), rbx-lighting (LightingStyle model, order of work, per-area mood, day-night, cost), rbx-game-design (core loop, first session, pacing, economy sources and sinks, retention without dark patterns, deciding with data). Total 28.
- **MCP bundle for Claude Desktop**: `tools/build_mcpb.py` builds `dist/roblox-devkit-<version>.mcpb` (manifest 0.3, Python server). The manifest's tool and prompt lists are read from the running server, so they cannot drift.
- **Server `--root DIR ...`**: when given, only those folders are readable and the start directory is no longer trusted (a desktop app may start the server in the home folder or `/`).
- Platform notes: lighting model, orthographic camera status, particle flipbooks.
- Tests: 37.

## 0.4.0 - 2026-12-19
- **MCP server rewritten for token and time efficiency** (see docs/mcp.md for measurements): 12 tools merged into 8 (`rbx_api`, `rbx_check`, `rbx_lint`, `rbx_remotes`, `rbx_graph`, `rbx_project`, `rbx_modernize_preview`, `rbx_notes`); compact text results grouped per file with each rule named once; `detail`, `summary`, paging and a 20,000-character cap; results cached per file and project state; actionable errors; server instructions written for tool search; `rbx_api` marked to load up front; 4 prompts and 5 resources. On a 402-file project: lint result about 8,100 -> 860 tokens, remote map 1.5 s -> 0.09 s, repeated calls in milliseconds.
- **Protocol**: the server serves both the handshake era and the stateless 2026-07-28 revision (`server/discover`, per-request `_meta`, `resultType`, cache hints, error -32022). The client gained `--era legacy|modern|auto`.
- **Scanners faster**: single-pass masking, cached handler analysis, keyword prefilters (remote scan about 17x faster, linter about 1.5x).
- **New skills (3)**: rbx-animation (Animator, Animation Graphs), rbx-audio (modular Audio API and legacy Sound), rbx-localization. Total 24.
- **API007**: members without Simulation Access used inside `BindToSimulation`, straight from the API dump.
- **Agents**: shared working rules (prefer MCP tools, read narrowly, stop conditions), explicit verdict and severity rules.
- **New**: `workflows/full-audit.js` (one agent per system, then a pass that tries to disprove each finding), `studio-skills/` (three skills for Studio Assistant), `tools/check_skill_apis.py` (every API named in the skills is checked against the dump; all pass).
- `rbx_api.py` no longer reports datatypes such as `DateTime` as missing classes.
- Tests: 35.

## 0.3.0 - 2026-12-19
- **API verification against the real Roblox API dump**: `rbx_api.py` (`verify`, `lookup`, `search`, `check`). Catches invented services, classes, Enum items and service methods, flags deprecated members, and reports Simulation Access for Server Authority code. The dump is cached and refreshed weekly; the hook uses the cache to flag invented APIs as Claude writes them.
- **MCP server** (`mcp/server.py`, started by the plugin as `devkit`): 12 read-only tools exposing the API checks and all scanners to any MCP client. Path-guarded to the project folder.
- **MCP client** (`scripts/rbx_mcp.py`): call the Dev Kit server, Roblox Studio's MCP server or any stdio server from scripts and CI.
- **Fixed (security tooling)**: remote handlers passed by name (`Connect(onBuy)`, `OnServerInvoke = handle`), handlers with parameters on several lines, and handlers with function-typed parameters were not analysed at all; the remote map could report such a handler as validated. All handler rules and `rbx_remotes.py` now resolve them. New rule RBX-S018 marks handlers defined in another file as unchecked.
- **Agents** no longer depend on the Studio MCP server being named `Roblox_Studio`: read-only agents inherit all tools and block the write tools, so Roblox's official `Roblox Studio` plugin works too.
- Tests: 30.

## 0.2.0 - 2026-12-18
Research pass against the current platform and Claude Code plugin docs, then:
- **New skills (6)**: rbx-server-authority, rbx-tooling, rbx-testing, rbx-input, rbx-npc, rbx-liveops. Total 21.
- **New agent**: rbx-ui-reviewer (looks at UI in Studio). Total 7. All agents updated for the current Studio MCP tools (`studio_id` per call, `subagent`, `skill`).
- **New scripts**: rbx_graph.py (require cycles, client/shared code requiring server modules, unused modules) and rbx_doctor.py (toolchain and setup check).
- **Linter**: 18 new rules (64 total): custom chat over remotes, identity taken from the client, client-supplied teleport targets, network ownership, per-frame per-player remotes, busy-wait loops, DataStore writes in Changed handlers and loops, legacy chat, Server Authority simulation rules (group A), duplicate services, `:: any` overuse, empty error branches. Project config `.rbxlint.json`, `--summary`, `--include-tests`. Spec/story/mock files skip security, data and performance rules. The hook only reports findings on changed lines.
- **Updated facts** in skills: per-experience DataStore limits and storage limit, TextChatService-only chat, paid random items rules, UnreliableRemoteEvent payload limit, Studio Script Sync, rojo syncback, Rokit. New references: platform-notes.md (dated, with sources) and luau-types.md.
- **Script Sync file names** (`.local.luau`, `.legacy.luau`, `.plugin.luau`) understood by all scripts.
- **Added**: templates/ (Rojo project, selene, StyLua, .luaurc, gitignore, CI, linter config), output style `rbx-terse`, 8 eval cases for `claude plugin eval`.
- **Fixed**: removed a wrong note about `${CLAUDE_PLUGIN_ROOT}` (it is substituted in skill text, as the plugin docs describe); rbx_graph ignores `require(` inside strings.
- Tests: 21. Calibrated on six open-source Roblox codebases (see docs/scripts.md).

## 0.1.0 - 2026-12-18
- First version: 15 skills, 6 agents, 4 scripts (46 lint rules), PostToolUse lint hook, docs, tests (13).
- Studio-only support through Roblox Studio's built-in MCP server.
- Lint rules calibrated on RbxUtil, ProfileStore and Roblox Core-Scripts to keep false positives low.
