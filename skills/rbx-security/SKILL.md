---
name: rbx-security
description: Security audit and hardening of a Roblox game - exploitable RemoteEvents, client trust, currency/item duping, DataStore abuse, unsafe purchases, backdoors in free models and plugins, leaked secrets. Use for "is mijn game veilig", "check for exploits", "anti-cheat", "beveilig mijn remotes", "find backdoors", or before a release.
---

# Roblox security

The core truth: **exploiters fully control their own client.** They can fire any remote with any arguments at any rate, read every LocalScript and ReplicatedStorage module, and change anything their client owns (including their character's physics). Security means the server never needs to trust the client. Client-side "anti-cheat" is a speed bump, not a wall.

## Workflow

1. **Map the attack surface (cheap):**
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_remotes.py" .`
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --only S,DS --min low .`
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_graph.py" .` (client or shared code that requires server modules)
   Studio-only: `script_grep` for `OnServerEvent`, `OnServerInvoke`, `ProcessReceipt`, `require(`, `loadstring`, `getfenv`, `InvokeClient`, `webhooks`.
2. **Read every server handler**, highest risk first (HIGH rows, then anything touching currency, items, damage, teleports, admin, saving). For each one, go through `references/checklist.md`.
3. **Backdoor sweep** of free models / inserted assets / plugins (section below).
4. **Confirm every finding in the code.** Scanner output is a lead. Write down the concrete exploit: which remote, which arguments, what the attacker gains.
5. **Fix** (if asked) with the patterns in `references/patterns.md`. Prefer one shared validation module over copy-pasted checks.
6. **Verify:** re-run the scanner, re-read the fixed handlers, and if the user wants a live test and the Studio MCP is connected, simulate the attack with `execute_luau` in Client context (fire the remote with bad arguments) during a playtest and check `get_console_output` and server state.

For a full-game audit, delegate to the `rbx-security-auditor` agent (read-only) and then fix in the main thread.

## Report format

Per finding: **severity** (critical / high / medium / low), **file:line**, **exploit** in one or two sentences (what an attacker sends and gains), **fix**. Critical = free currency/items, other players' data, server crash, remote code execution. End with what you did not check. No "your game is now secure".

## Backdoor sweep

Look in scripts that came from the Toolbox, models, or plugins (often deeply nested, oddly named: `Script`, `Vaccine`, `Fix`, `Anti-Lag`, `Weld`, `Thumbnail`):
- `require(<number>)`, `loadstring`, `getfenv`/`setfenv`, `string.reverse`/`string.char` building names, long `\x`/`\ddd` escape strings, `HttpService` calls to unknown hosts, `MarketplaceService:PromptPurchase` you didn't write, `game:GetService("InsertService"):LoadAsset`.
- Scripts inside parts, meshes, or `Folder`s in Workspace; disabled scripts that are enabled by another script.
- Studio-only: `search_game_tree` for all `Script`/`ModuleScript` outside your normal folders.
Report each with its full path. Don't "clean" obfuscated code: delete the whole script after the user confirms.

## Server Authority and what it does not cover

Roblox's Server Authority (`Workspace.AuthorityMode = Server`) makes physics and character movement server-authoritative with client prediction. For games where speed, fly, fling or noclip cheats matter, it replaces hand-written movement checks; recommend evaluating it (`rbx-server-authority`) instead of writing a custom anti-cheat. It does nothing for remotes, economy, purchases or data: everything in the checklist still applies. In places without it, the client still owns its character's physics.

## Chat and player text

Player-to-player text must go through `TextChatService` (age-based chat groups, filtering, reporting). A remote that relays one player's text to others is a policy violation and a safety problem, not only a missing filter (`RBX-S014`). Fix by moving it to a `TextChannel` or `TextChatCommand`; preset phrases from a fixed list are fine. Non-chat text players write (signs, pet names, plot titles) is filtered on the server with `TextService` before anyone else sees it.

## Things that are not fixes

- Client anti-cheat (detect speed/fly on the client): bypassable; at most a telemetry signal. Movement authority belongs on the server: Server Authority where it fits, otherwise server-side sanity checks (distance over time vs max speed, with tolerance for lag).
- Obfuscating LocalScripts: they are still readable and modifiable.
- Hiding remotes or giving them random names.
- Kicking on first anomaly: false positives hit real players with lag. Log, correct state, and kick only on repeated, clearly impossible values.

Check `../rbx-write-code/references/anti-slop.md` before reporting.
