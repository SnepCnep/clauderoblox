---
name: rbx-networking
description: Design or fix client-server communication in Roblox - RemoteEvents, RemoteFunctions, UnreliableRemoteEvents, attributes, replication, bandwidth. Use for "hoe moet ik remotes opzetten", "network lag", "too much network traffic", "sync state to clients", "replicate this to everyone".
---

# Networking

## Choose the channel

| Need | Use |
|---|---|
| Client asks server to do something | RemoteEvent (intent only; validate everything) |
| Client needs an answer from the server | RemoteFunction `InvokeServer` (validate; keep handler fast; never yield long) |
| Server tells clients something happened | RemoteEvent `FireClient` / `FireAllClients` |
| Server asks client for something | **Don't** (`InvokeClient` can hang the server). Fire an event and wait for a reply event with a timeout. |
| High-frequency cosmetic data (VFX positions, aim direction for others) | `UnreliableRemoteEvent` (may drop or reorder; payloads above roughly 900 bytes are dropped, so pack with `buffer` and keep it small) |
| Player-to-player text | `TextChatService` only, never a remote |
| Physics and movement that must be fair | Server Authority (`rbx-server-authority`) instead of hand-rolled position remotes |
| Small state everyone can see (round state, team score) | Attributes or Value objects on a replicated instance; clients listen with `GetAttributeChangedSignal` |
| Per-player private state | Remote to that player, or instances under the player only they need |
| Big static data (item catalog) | ModuleScript in ReplicatedStorage (it's public: no secrets, no drop rates you want hidden) |

## Rules

- Remotes are created once, in one place (a `Remotes` folder or a networking module), named by intent: `PurchaseItem`, `RequestRespawn`. Not created per player, not created at runtime by clients' requests.
- The server handler validates types, ranges, ownership and rate (see `rbx-security`). This is not optional for "internal" remotes: every remote is public.
- Send ids and deltas, not whole objects. Don't send instances the client can't see. Don't send tables with mixed keys (array + dictionary) - they don't survive serialization reliably.
- The engine throttles client-to-server remotes at roughly 500 requests per second per client, shared across remotes; that protects the engine, not your handlers. Your own per-player limits should be orders of magnitude lower.
- With Server Authority enabled, remotes are not ordered relative to property and attribute replication: do not rely on "the remote arrives after the state".
- Batch per frame: collect changes and send one message, not one per change. Throttle cosmetic updates (10-20 Hz is usually plenty) and interpolate on the client.
- `buffer` packs numbers compactly for heavy traffic.
- Use the client for prediction/feel (play the animation and sound immediately), the server for truth (apply damage, correct if it disagrees).
- If the project uses a networking library (ByteNet, Red, Zap, BridgeNet, Warp, Knit services...), use it consistently; don't mix in raw remotes.

## Diagnose bandwidth

1. Map remotes: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_remotes.py" .`
2. Find senders in hot paths: `rbx_lint.py --only P009,P003`.
3. With the Studio MCP: playtest, open the Developer Console network stats via `execute_luau`-driven logging (count fires per remote per second with a temporary wrapper), read `get_console_output`, then remove the instrumentation.
4. Usual culprits: `FireAllClients` every Heartbeat, replicating whole inventories on every change, unanchored parts with constant physics replication, frequently changing properties on replicated instances (e.g. updating a part's CFrame on the server every frame for a cosmetic effect - do it on clients).

## Verify

Remote map has no HIGH rows you introduced; every new handler has validation + rate limit; lint hook clean; playtest if available. Then check `../rbx-write-code/references/anti-slop.md`.
