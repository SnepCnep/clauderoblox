---
name: rbx-debug
description: Find and fix bugs in Roblox games from errors, output logs, or descriptions - "attempt to index nil", infinite yield, scripts not running, things working in Studio but not in live, replication issues, physics glitches. Use for "het werkt niet", "error in output", "bug", "works in studio not in game".
---

# Debug

1. **Get the evidence**: exact error text with script path and line, or the output log. With the Studio MCP: `start_stop_play`, reproduce (`character_navigation`, `user_keyboard_input`, `user_mouse_input`), then `get_console_output`. Long logs: read only the first error and its stack, plus warnings just before it.
2. **Reproduce mentally from the stack**: open the script at the line; read the function and its callers. Don't guess from the message alone.
3. **Check the usual Roblox causes**:
   - `X is not a valid member of Y` / `attempt to call a nil value` on an engine object: the API may not exist or was renamed. Confirm with `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" verify Y:X` before looking further.
   - `attempt to index nil`: instance not there yet (replication/streaming), `FindFirstChild` returned nil, character respawned (stale reference), wrong context (server code expecting LocalPlayer).
   - `Infinite yield possible`: wrong name/path, object created on the other side of the client/server boundary, StreamingEnabled removed it.
   - Script doesn't run: wrong container (LocalScript in ServerScriptService or Workspace outside a character), `Disabled`/`Enabled`, RunContext, Rojo not syncing that path.
   - Works in Studio, not live: API access / HTTP disabled in live, DataStore failures, timing (Studio loads faster), StreamingEnabled differences, a client-only change that never replicated, Team Create stale scripts.
   - Physics: network ownership, anchored states, collision groups, `Massless`, constraints fighting.
   - Order of events changed: `SignalBehavior = Deferred` runs handlers later in the frame (state read right after firing is stale); code that relied on immediate handlers breaks when Deferred or Server Authority is switched on.
   - Errors mentioning simulation access or a function re-running: code inside `BindToSimulation` breaking the rules in `rbx-server-authority`.
   - "Requested module was required recursively" or a module table missing functions at start-up: a require cycle; find it with `rbx_graph.py`.
   - DataStore errors with `Throttled` in the name: budget exhausted (per experience); see `rbx-datastore`.
4. **Fix the cause**, not the symptom (no blind `wait()` or `pcall` around it).
5. **Verify**: replay the reproduction; check the output is clean; lint hook clean. If you couldn't reproduce, say so and say what evidence would settle it.

Report: cause (one sentence), fix (files), how verified. Check `../rbx-write-code/references/anti-slop.md`.
