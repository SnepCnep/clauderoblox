---
name: rbx-optimize
description: Find and fix performance problems in a Roblox game - low FPS, server lag/heartbeat drops, memory leaks, high ping, long load times, mobile performance. Use for "mijn game laggt", "optimaliseer", "fps drops", "server memory keeps growing", "make it run on mobile".
---

# Optimize

Measure, change one thing, measure again. Never "optimize" by intuition alone and never claim a speed-up you didn't measure.

## 1. Find out what is slow

Ask (or determine) which of these it is - the fixes are different:

| Symptom | Usually |
|---|---|
| Low client FPS | Rendering (parts, shadows, transparency, particles, lights, UI), client scripts per frame |
| Server lag, delayed hits, rubber-banding | Server scripts per frame, physics, too many humanoids, DataStore yields in hot paths |
| Memory grows over time | Leaked connections, per-player tables never cleared, instances never destroyed, caches without limits |
| High ping / "network lag" | Remote spam, physics replication, large property changes (see `rbx-networking`) |
| Lag with many NPCs | Humanoid cost, per-NPC scripts, pathfinding every tick (see `rbx-npc`) |
| Slow join / long loading | Huge place, no streaming, big assets in ReplicatedFirst/ReplicatedStorage, many WaitForChild chains |

## 2. Cheap static pass

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --only P,D007 --min low .`
Then read the hot paths it points to (per-frame callbacks, loops, Touched handlers). Studio-only: `script_grep` for `RenderStepped`, `Heartbeat`, `while true`, `GetDescendants`, `Touched`.

## 3. Measure

- With the Studio MCP connected: `start_stop_play`, then `execute_luau` (Server and Client contexts) to sample `workspace:GetRealPhysicsFPS()`, `Stats:GetTotalMemoryUsageMb()`, `Stats.InstanceCount`, `#workspace:GetDescendants()`, per-category memory (`Stats:GetMemoryUsageMbForTag`), and timing around suspect functions with `os.clock()`. Repeat after a minute of play to see growth. `screen_capture` for visual checks. `get_console_output` for warnings.
- Ask the user for MicroProfiler dumps or Developer Console (F9) screenshots for live-server issues: those show real players on real devices.
- Write the numbers down. They are the baseline.

## 4. Fix with the playbook

See `references/playbook.md`. Prefer the biggest, safest win first. Typical order: stop per-frame work that isn't needed -> fix leaks -> reduce instance/physics cost -> streaming -> parallel/native code for genuinely heavy math.

## 5. Re-measure and report

Same measurement, same conditions. Report: baseline -> after, per change, and what you couldn't measure (e.g. mobile devices - ask the user to test on a low-end phone). For a whole-game review, delegate to the `rbx-perf-analyst` agent (read-only) first.

Then check `../rbx-write-code/references/anti-slop.md` (especially: no unmeasured claims).
