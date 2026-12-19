---
name: rbx-npc
description: NPCs, enemies and AI in Roblox - pathfinding, state machines, targeting, spawning, many-NPC performance, server/client split for NPC visuals, animation. Use for "maak een enemy AI", "zombie NPC", "pathfinding stuck", "NPCs lag the server", "boss fight", "pets that follow the player", "100 enemies".
---

# NPCs and AI

The two usual failures: NPC brains that run every frame for every NPC, and full Humanoid rigs simulated on the server by the hundred.

## Architecture

- **One manager, many NPCs.** A single server module owns a list of NPC records and one update loop. No Script inside each NPC model.
- **State machine per NPC** (Idle, Patrol, Chase, Attack, Return, Dead) as data: a `state` field and a table of handlers. Transitions are explicit; timers use `os.clock()` stored on the record.
- **Think slowly, move smoothly.** Decide at 2-10 Hz, staggered across NPCs (bucket by index); let physics or client interpolation fill the frames between.
- **Server decides, clients show.** Position, health, target and state are server truth. For crowds, replicate a compact state (attributes or a batched remote) and let each client run the animation, sounds and cosmetic movement for the NPCs near it.
- **Config as data**: a table per NPC type (speed, range, damage, loot table id). Loot rolls happen on the server.

## Pathfinding

- `PathfindingService:CreatePath(agentParams)` once per NPC type; `ComputeAsync` yields and can fail: wrap it, check `path.Status`, and fall back (move straight, wait, or give up) instead of looping.
- Recompute on a timer or when the target moved more than a few studs, not every tick. Use `path.Blocked` to react to changes.
- Cheap paths first: direct `MoveTo` when a raycast shows a clear line; pathfind only when blocked.
- Follow waypoints with a timeout per waypoint; on timeout, recompute or teleport a short hop. Handle `Jump` waypoints.
- Costs and `PathfindingModifier`/`PathfindingLink` shape routes (avoid lava, use ladders).
- Flying or swimming NPCs: steer directly (constraints or CFrame on anchored parts); the navmesh is for walking.

## Targeting and combat

- Find targets from the player list and distances (`GetPlayers` at think rate), or spatial queries with reused `OverlapParams`. Not `Touched` on big hitboxes, not `GetDescendants`.
- Line of sight: one raycast with reused `RaycastParams`, only when in range.
- Damage through one server function that checks range, cooldown and alive state; the same function players use where possible.
- Aggro, leashing (return home past a distance) and despawn timers prevent NPCs piling up.

## Performance

- Humanoids are expensive. For many NPCs: disable unused `HumanoidStateType`s, set `CollisionGroup`s so NPCs do not collide with each other, or drop Humanoid for an `AnimationController` rig moved by the manager.
- Pool NPC models; spawn near players and despawn far away; cap the total and per-area count.
- Set network ownership of NPC parts to the server (`SetNetworkOwner(nil)`) so clients cannot move them, unless clients simulate purely cosmetic copies.
- Parallel Luau (Actors) helps when thinking is the cost (many raycasts or scoring loops), not when Humanoid physics is.

## Verify

`rbx_lint.py --only P` on the NPC code; with the Studio MCP, spawn the target count, sample server heartbeat and memory with `execute_luau` before and after a minute, and watch one NPC through each state with `screen_capture`. Report measured numbers and the NPC count they were taken at. Then `../rbx-write-code/references/anti-slop.md`.
