---
max_turns: 25
timeout_seconds: 600
tags: [core]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is from my 2016 game. Modernize it without changing what it does and save it as Door.server.luau.

```lua
local door = script.Parent
local open = false
door.Touched:connect(function(hit)
    local hum = hit.Parent:findFirstChild("Humanoid")
    if hum and not open then
        open = true
        local bp = Instance.new("BodyPosition", door)
        bp.Position = door.Position + Vector3.new(0, 10, 0)
        wait(3)
        bp:Remove()
        spawn(function()
            wait(1)
            open = false
        end)
    end
end)
```
