# Server handler checklist

Go through this for every `OnServerEvent` / `OnServerInvoke` handler.

## Arguments
- [ ] The acting player is the `player` argument Roblox supplies. A userId or name sent by the client is only ever a *target*, and the sender's right to act on that target is checked.
- [ ] Every argument after `player` is type-checked with `typeof()` (Roblox types) or `type()`. A Luau type annotation on the parameter is not a check.
- [ ] Numbers: not NaN (`x ~= x`), not ±inf, integer where expected (`x % 1 == 0`), within a min **and** max.
- [ ] Strings: length capped, matched against an allow-list or a known key (item ids), never used as a code path, DataStore key or instance path directly.
- [ ] Instances: `typeof(x) == "Instance"`, correct class (`IsA`), and the player is allowed to act on it (it's theirs, it's within range, it's a descendant of the expected container). Clients can pass any instance they can see.
- [ ] Tables: expected shape only; cap size and depth; don't iterate unbounded client tables; ignore extra keys.
- [ ] Enums / CFrame / Vector3: type-checked; components not NaN; positions plausible.

## Authority
- [ ] The server looks up prices, damage, rewards, cooldowns, stats. The client only sends *intent* ("buy item X", "use ability at target Y").
- [ ] Ownership: the player owns the item / plot / pet / vehicle they're acting on.
- [ ] State: the action is legal now (alive, in round, not stunned, has enough currency, not already claimed).
- [ ] Distance / line of sight for interactions and hits (with lag tolerance).
- [ ] Cooldowns enforced on the server per player (os.clock), not only in the UI.

## Rate
- [ ] Per-player rate limit on every remote (token bucket or min interval). Expensive handlers (DataStore, raycasts over many targets, instance creation) get strict limits.
- [ ] Handlers that yield can't be stacked (one in-flight request per player per action).

## Economy & duplication
- [ ] Check-then-act is atomic: no yield between "has enough" and "deduct". If a yield is unavoidable, lock per player.
- [ ] Trades: both sides locked, items verified at commit time, single commit.
- [ ] DataStore writes use `UpdateAsync`/session locking; the same data can't be loaded on two servers and both saved (dupes via server hop).
- [ ] `ProcessReceipt`: idempotent by `PurchaseId`, grants and **saves** before returning `PurchaseGranted`, returns `NotProcessedYet` on any failure, handles player-not-in-server.
- [ ] Game passes: ownership checked with `UserOwnsGamePassAsync` on the server; the prompt-finished event is only a hint.

## Output
- [ ] Player-to-player chat goes through `TextChatService` only; no remote relays chat text between players.
- [ ] Other player-written text shown to others (signs, names) is filtered with `TextService` on the server.
- [ ] Teleports use destinations chosen by the server (allow-list), not place or server ids from the client.
- [ ] `RemoteFunction` server->client (`InvokeClient`) is not used (client can hang it).
- [ ] Errors don't leak internals to clients (stack traces with secrets).

## Physics & characters
- [ ] Important unanchored parts have server network ownership (`SetNetworkOwner(nil)`), or the design accepts client control.
- [ ] If movement decides outcomes: Server Authority is enabled (`Workspace.AuthorityMode = Server`), or there are server-side movement sanity checks. `SetNetworkOwner(player)` is used only where the design accepts that client's control.

## Secrets & HTTP
- [ ] No API keys or webhook URLs in scripts (including ServerScriptService - collaborators and leaked place files can read them). Use the Secrets Store (`HttpService:GetSecret`).
- [ ] No player-controlled values in outgoing URLs without validation and `UrlEncode`.
- [ ] Webhooks can't be triggered at player-controlled rates (spam / ban of your webhook).

## Admin & debug
- [ ] Admin commands check `UserId` (or group rank) on the server, never a client flag or name.
- [ ] Debug remotes and test commands are removed or gated before release.
