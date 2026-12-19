# Performance playbook

Engine limits and defaults change; when a number matters, check the current docs.

## Scripts
- Do nothing every frame that can be done on an event. Replace polling with `Changed` / `GetPropertyChangedSignal` / `CollectionService` signals.
- Cache services, instances and `RaycastParams` / `OverlapParams` outside per-frame callbacks. Reuse tables (`table.clear`) in hot loops.
- One Heartbeat loop that updates a list of objects beats one connection per object.
- Throttle: not every system needs 60 Hz. Accumulate `dt` and run at 10-20 Hz where fine.
- Spread heavy work across frames (`task.wait()` between batches) or move it to Parallel Luau: Actors + `task.desynchronize()` for read-heavy work (raycasts, pathing math, AI decisions), `task.synchronize()` before writing to the DataModel. `SharedTable` for shared data between actors.
- `--!native` on modules with heavy numeric code (math, buffers, procedural generation) after measuring; it doesn't help code that mostly calls engine APIs.
- Avoid `getfenv/setfenv/loadstring` (they turn off optimizations for the whole script).

## Memory
- Every `:Connect` has an owner that disconnects (Trove/Maid/Janitor or `:Once`). Connections on destroyed instances are freed with `:Destroy()`, not with `Parent = nil`.
- Per-player tables cleared on `PlayerRemoving`. Caches have a cap or expiry.
- Pool frequently created objects (projectiles, VFX, damage numbers) instead of `Instance.new` + `Destroy` each time.
- Watch for closures capturing big tables in long-lived connections.

## Instances, rendering, physics
- Anchor everything that doesn't move. `CanCollide`, `CanTouch`, `CanQuery` off where not needed. `CastShadow` off on small or interior parts.
- MeshPart `CollisionFidelity` = Box / Hull where precision doesn't matter; `RenderFidelity` Automatic.
- Fewer parts: union/mesh static decor, reuse meshes and textures (same asset id = shared memory).
- Transparency, glass, many lights with shadows, big particle counts and `Beam`s are GPU-heavy on mobile.
- NPCs: `Humanoid` is expensive; many NPCs -> simpler rigs with `AnimationController`, server-side logic at low rate, client-side visual interpolation. Disable unused Humanoid states.
- Network ownership: let the server own important physics; let clients own their own projectiles/vehicles only if you accept the trust trade-off.

## Streaming and loading
- `StreamingEnabled` for large maps; set `ModelStreamingMode` on models (Atomic for things that must arrive whole, Persistent only when really needed - persistent models cost everyone memory). Client code must handle parts not being there (`WaitForChild` with timeout, `StreamingEnabled`-aware patterns, `Player:RequestStreamAroundAsync` before teleports).
- Keep ReplicatedFirst tiny (loading screen only). Preload only what the first screen needs (`ContentProvider:PreloadAsync` with a short list).

## UI
- Don't rebuild UI every frame or on every value change; update the text/size that changed.
- Many frames in a ScrollingFrame: virtualize (render only visible rows).
- `UIGradient`/`UIStroke`/`CanvasGroup` cost GPU; `CanvasGroup` especially - use sparingly.

## Network
See `rbx-networking`: batch, throttle, send deltas, `UnreliableRemoteEvent` for cosmetic high-rate data, `buffer` for compact packing.

## Server
- DataStore and HTTP calls never inside per-frame or per-hit paths.
- `task.spawn` per player for independent yields instead of sequential loops (e.g. saving everyone in BindToClose).
- Check `workspace:GetServerTimeNow()` / heartbeat rate under load with bots or many test clients (Studio's multi-client test).
