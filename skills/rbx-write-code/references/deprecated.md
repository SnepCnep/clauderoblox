# Deprecated or outdated APIs and their replacements

`rbx_modernize.py` fixes the mechanical ones (marked *auto*). The rest need a decision.

| Old | Use instead | Notes |
|---|---|---|
| `wait(n)` | `task.wait(n)` | *auto*. Old `wait` is throttled and imprecise. |
| `spawn(f)` | `task.defer(f)` or `task.spawn(f)` | *auto* -> `task.defer` (closest timing). Use `task.spawn` when it must run immediately. |
| `delay(t, f)` | `task.delay(t, f)` | *auto* |
| `:connect` / `:disconnect` | `:Connect` / `:Disconnect` | *auto* |
| `unpack` / `table.getn` | `table.unpack` / `#t` | `unpack` *auto* |
| `game.Workspace` | `workspace` | *auto* |
| `:Remove()` | `:Destroy()` | Destroy also disconnects and locks Parent. If the object is reused, set `Parent = nil`. |
| `tick()` | `os.clock()` (durations), `os.time()` / `DateTime` (wall clock) | |
| `Humanoid:LoadAnimation` | `Animator:LoadAnimation` | Animator replicates tracks correctly. |
| `BodyVelocity`, `BodyGyro`, `BodyPosition`, `BodyForce`, `BodyAngularVelocity` | `LinearVelocity`, `AlignOrientation`, `AlignPosition`, `VectorForce`, `AngularVelocity` | Needs `Attachment`s; tune `MaxForce` / `Responsiveness`. |
| `Model:SetPrimaryPartCFrame` | `Model:PivotTo(cf)` / `Model:GetPivot()` | Works without PrimaryPart. |
| `Instance.new(class, parent)` | `Instance.new(class)` ... `.Parent = parent` last | Performance. |
| `Player:GetMouse()` | `UserInputService`, `ContextActionService`, raycast from camera | Mouse API ignores touch/gamepad. |
| `while wait() do` | Events, `GetPropertyChangedSignal`, `Heartbeat` with `dt` | |
| `loadstring`, `getfenv`, `setfenv` | Remove | Disable optimizations; common in backdoors. |
| `require(123456)` | Vendored module | Remote code, backdoor risk. |
| `FilteringEnabled` checks | Remove | Always on. |
| `LoadLibrary` | Rewrite | Removed. |
| Legacy chat (`Chat` service, forked chat scripts, custom chat over remotes) | `TextChatService` | Legacy chat is retired and all player-to-player text must use TextChatService. |
| `ContextActionService` / raw `UserInputService` for new gameplay actions | Input Action System | Not deprecated; IAS is cross-device by design and required for Server Authority. |
| Hand-written speed/fly checks | Server Authority, where it fits | See `rbx-server-authority`. |

The Roblox API changes weekly. When something looks off, check the current API reference (Studio MCP `http_get` or the web) rather than trusting this table or memory.
