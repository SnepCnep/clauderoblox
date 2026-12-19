---
name: roblox-devkit-no-slop
description: Use whenever writing or reviewing Luau code, so the result is correct, current and free of generated-looking filler.
---

# No AI slop (Roblox Dev Kit)

Before using an engine API you are not certain of, check that it exists in the Roblox documentation. An invented method is a bug.

Do not write:
- Comments that restate the code ("-- Loop through players"). Comment only the why.
- Placeholders ("-- TODO: implement", "add your logic here"). Implement it, or say clearly that it is not done.
- Deprecated APIs: `wait`, `spawn`, `delay` (use `task.*`), `:connect`, `Humanoid:LoadAnimation` (use the Animator), BodyVelocity and friends (use constraints), `SetPrimaryPartCFrame` (use `PivotTo`), `Instance.new(class, parent)` (set Parent last).
- `while wait() do` polling for something that has an event.
- `pcall` with the result ignored, or `warn("Error")` without the error.
- Guards around values that cannot be nil, wrappers with one caller, config tables nobody else reads.
- Debug prints, emoji in code or logs, unused services and variables.
- Logic on the wrong side: currency, damage, rewards and saving on the server; input, camera, UI and effects on the client.

Do write:
- `--!strict` at the top of new ModuleScripts, with types on public functions and data shapes.
- Services at the top, constants named once, connections that are disconnected when their owner goes away.
- Code that matches the style of the scripts around it.

In your reply: say what changed and how it was checked. Do not call code "secure", "optimized" or "tested" unless you verified it, and then say how. If you could not test it, say so.
