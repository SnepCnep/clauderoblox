---
max_turns: 25
timeout_seconds: 600
tags: [core]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

I'm making a Roblox game with Rojo. Write the server script for my shop and save it as src/server/Shop.server.luau.
There's a RemoteEvent at ReplicatedStorage.Remotes.BuyItem. Players have a Coins IntValue in leaderstats.
Items: Sword costs 100, Shield costs 250, Potion costs 25. When they buy, take the coins and put the item name in
a Folder called Inventory under the player.
