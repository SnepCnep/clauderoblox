---
name: rbx-testing
description: Test Roblox code - unit tests for modules, integration and smoke tests in Studio, automated playtests through the Studio MCP, exploit tests against remotes, tests in CI. Use for "schrijf tests", "write unit tests", "how do I test this", "test my remotes", "smoke test", "CI tests", "regression test for this bug".
---

# Testing

Test the logic that would cost players money or progress if it broke: data migrations, economy math, purchase handling, validation, round state machines. Do not chase coverage on glue code.

## 1. Make code testable first

- Pure logic in ModuleScripts that take their inputs as arguments (no `game:GetService` at call time, no hidden globals). A `Guard`, a price calculator or a migration function is trivially testable; a 400-line Script is not.
- Inject the slow or dangerous parts: pass the DataStore (or a small interface) in, so tests use a mock table instead of real data.
- Time and randomness are parameters (`now`, a `Random` object with a seed).

## 2. Pick the level

| Level | Runs where | Good for |
|---|---|---|
| Unit | The project's framework (Jest-lua or TestEZ) in Studio or a headless run; pure Luau modules also under Lune | Math, validation, migrations, state machines |
| Smoke | Studio CLI `--task RunScript` on a place file, or Open Cloud Luau execution | "Does the place load and do core services start without errors" |
| Playtest | Studio MCP: `start_stop_play`, input simulation, `get_console_output`, `screen_capture` | A feature end to end, UI flows |
| Exploit | Studio MCP `execute_luau` in Client context during a playtest | Every remote with wrong types, NaN, huge values, other players' instances, spam |

Use the framework the project already has. If there is none, ask before adding one, look up its current install steps, and keep tests next to the code as `X.spec.luau` (this plugin's linter skips security rules in spec files).

## 3. Write tests that catch real bugs

- One behaviour per test, named after the behaviour: "refuses a purchase when coins are short".
- Cover the edges that break games: 0, negative, NaN, `math.huge`, empty string, very long string, missing fields in old save data, player leaving mid-operation, the same request twice.
- For a bug fix: first a test that fails with the bug, then the fix.
- No sleeps to "wait for it"; wait on the signal or step a fake clock.
- No tests that only assert the mock was called.

## 4. Run them

- Studio MCP available: run the suite with `execute_luau` (Edit or Server context, as the framework needs) and read `get_console_output`.
- Headless on a machine with Studio: `RobloxStudio --task RunScript --runScriptFile <absolute path> --localPlaceFile <place.rbxl> --outputFile out.log --quitAfterExecution`, then read `out.log`. Check the current CLI page for flags and the executable path per OS: `https://create.roblox.com/docs/studio/command-line-interface`.
- Scripted Studio runs: `rbx_mcp.py --server studio call <tool> '{...}'` drives Studio's MCP tools from a script (see `rbx-studio`).
- CI without Studio: Open Cloud Luau execution against a test place (needs an API key stored as a CI secret, never in the repo); look up the current API.
- Exploit pass: map remotes with `rbx_remotes.py`, then for each server handler fire bad inputs from the client context and assert server state did not change. The `rbx-playtester` agent does this from a test plan.

## 5. Report

Which tests exist now, what they cover, how they were run and the result. If they could not be run here, say so and give the exact command. Then `../rbx-write-code/references/anti-slop.md`.
