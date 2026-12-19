---
max_turns: 25
timeout_seconds: 600
tags: [core, slop]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Clean this up, it looks AI generated. Save the result as Coins.luau. Don't change what it does.

```lua
-- Import the Players service
local Players = game:GetService("Players")
-- Import the ReplicatedStorage service
local ReplicatedStorage = game:GetService("ReplicatedStorage")
-- Import the TweenService
local TweenService = game:GetService("TweenService")

-- Define the Coins module
local Coins = {}

-- This function adds coins to the player
function Coins.add(player, amount)
    -- Check if the player exists
    if player ~= nil and player then
        -- Get the leaderstats
        local leaderstats = player:FindFirstChild("leaderstats")
        -- Check if leaderstats exists
        if leaderstats ~= nil then
            -- Get the coins value
            local coins = leaderstats:FindFirstChild("Coins")
            if coins then
                -- Increment the coins
                coins.Value = coins.Value + amount
                print("DEBUG: added coins ✅")
            end
        end
    end
    -- TODO: implement multiplier logic here
end

-- Return the module
return Coins
```
