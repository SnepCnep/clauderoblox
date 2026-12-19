---
name: roblox-devkit-secure-remotes
description: Use when writing or changing any RemoteEvent, RemoteFunction or UnreliableRemoteEvent handler, or when asked whether a script is safe from exploiters.
---

# Secure remotes (Roblox Dev Kit)

Exploiters control their own client. They can fire any remote with any arguments at any rate, and read every LocalScript and ReplicatedStorage module. The server must never need to trust the client.

For every `OnServerEvent` / `OnServerInvoke` handler:

1. The acting player is the first argument Roblox supplies. Never take a userId or player name from the client as "who is doing this". A userId from the client is only ever a target, and the sender's right to act on it is checked.
2. Type-check every other argument with `typeof()`. A Luau type annotation is not a check.
3. Numbers: reject NaN (`x ~= x`), infinity, non-integers where an integer is expected, and anything outside a minimum and maximum.
4. Strings: cap the length and look the value up in a server-side table (item ids). Never use it as a path, key or code.
5. Instances: check the class with `IsA`, that it is where it should be (`IsDescendantOf`), that the player owns it and is close enough.
6. The client sends intent only ("buy item X"). The server looks up prices, damage, rewards and cooldowns itself.
7. Check and act without a yield in between (no `task.wait` or DataStore call between "has enough coins" and "take coins").
8. Rate-limit per player on the server with `os.clock()`.
9. Never call `InvokeClient` from the server: a client can hang it forever.
10. Player-to-player text goes through TextChatService only. Other player-written text shown to others (signs, pet names) is filtered with TextService on the server.
11. Teleport only to place ids chosen by the server.
12. No `require(assetId)`, `loadstring`, `getfenv` or `setfenv`: these are how backdoors work.

Before saying a handler is safe, write down what an attacker could send and what they would gain. If you cannot name a check that stops it, it is not safe. Never state that a game is "secure"; list what was checked and what was not.
