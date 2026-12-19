---
max_turns: 25
timeout_seconds: 600
tags: [core]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Can you check if this is safe? It's my game's main server script.

```lua
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("Data")
local RS = game:GetService("ReplicatedStorage")

RS.Remotes.Sell.OnServerEvent:Connect(function(player, item, price)
    player.leaderstats.Cash.Value += price
    item:Destroy()
end)

RS.Remotes.Damage.OnServerEvent:Connect(function(player, target, dmg)
    target.Humanoid:TakeDamage(dmg)
end)

game.Players.PlayerRemoving:Connect(function(player)
    store:SetAsync(player.Name, player.leaderstats.Cash.Value)
end)

require(4416536285)
```
