---
name: rbx-server-authority
description: Build or migrate gameplay to Roblox Server Authority (server-authoritative physics with client prediction and rollback) - Workspace.AuthorityMode, BindToSimulation, Simulation Access, prediction, mispredictions, Input Action System input. Use for "server authority", "anti speed hack / fly hack", "competitive game netcode", "rollback", "prediction", "my shooter/racing/sports game needs fair physics", "BindToSimulation", "eerlijke multiplayer".
---

# Server Authority

Server Authority makes the server the source of truth for physics and simulation state while clients predict a few frames ahead and roll back on mismatch. It is opt-in and changes how gameplay code must be written. Read the current docs before starting; this area is new and still changing:
`https://create.roblox.com/docs/projects/server-authority` and its "advanced techniques" page (Studio MCP `http_get`, or the web). Summary of the verified basics: `../rbx-write-code/references/platform-notes.md`.

## 1. Decide if the game needs it

| Good fit | Poor fit / not needed |
|---|---|
| Competitive movement, shooters, racing, sports, physics puzzles where position decides outcomes | Tycoons, simulators, obbies without leaderboards that matter, social hangouts |
| Games suffering from speed, fly, fling, noclip exploits | Games whose exploits are remote/economy abuse (fix with `rbx-security`; Server Authority does not touch that) |

It costs: mandatory StreamingEnabled, Deferred signals, fixed-step simulation, the Input Action System, stricter rules for gameplay code, and visible corrections under bad latency. Existing games need a migration, not a switch. Say this before enabling anything.

## 2. Enable (in a copy of the place first)

`Workspace.AuthorityMode = Server` (Properties window; it sets the five dependent properties). Then playtest everything: Deferred signal behaviour and streaming alone break code that assumed immediate events or always-present instances.

## 3. Structure

```
ReplicatedStorage/Simulation   ModuleScript: Initialize() binds the simulation functions
ServerScriptService/...        Script: require(Simulation).Initialize(); clone an InputContext per player
StarterPlayerScripts/...       LocalScript: require(Simulation).Initialize(); effects in RenderStepped
```

Rules inside a function bound with `RunService:BindToSimulation()`:
- Only use properties and methods marked **Simulation Access** in the API reference. Check each one you are not sure of: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" lookup Humanoid MoveTo` prints `simulation access: yes/no` straight from the API dump.
- Time comes from `time()`. Not `tick()`, `os.clock()`, `os.time()`.
- Input comes from `InputAction` state (the `InputContext` must sit under the Player). Sanity-check it. No `UserInputService` events.
- Game state lives in attributes on predicted instances (limits apply to count and string length; see the docs). Write attributes only here.
- Create instances with `Instance.new`/`Clone`; do not `Destroy()` or reparent existing instances here: set an attribute and let the server destroy it in `PostSimulation`.
- No sounds, particles, UI, remotes or randomness without a synced seed: the function re-runs during rollback. Effects belong in `RenderStepped`, reading simulation state, and must tolerate being wrong for a frame.
- Do not cache `AnimationTrack`s across frames; fetch with `Animator:GetTrackByAnimationId()`.
- Tools are not fully supported; equip with a welded model plus an attribute.

`rbx_lint.py --only A` flags the common violations (unsynced clocks, Destroy, effects/remotes/legacy input in bound functions), and `rbx_api.py check` reports members used inside a bound function that have no Simulation Access on any class (API007).

Prediction: automatic near the local character; force with `RunService:SetPredictionMode()` for things like a ball or a vehicle the player is about to touch. Prediction works per physics assembly.

Remote events still exist for discrete things (score, pickups, UI actions) and still need full validation.

## 4. Test under latency

A LAN-quality playtest proves nothing. In Studio set incoming replication lag (Studio network settings) and test at realistic pings; with the Studio MCP: `start_stop_play`, drive input, `screen_capture` with video to see corrections, `get_console_output`. Check: no errors from non-Simulation-Access calls, no effects firing twice, acceptable corrections when another player collides with you.

## 5. Report

What runs in simulation and what does not, which mispredictions remain and why, what was tested at which latency, and what Server Authority does not cover in this game (remotes, economy, data). Then `../rbx-write-code/references/anti-slop.md`.
