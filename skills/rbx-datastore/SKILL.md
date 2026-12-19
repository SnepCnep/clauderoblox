---
name: rbx-datastore
description: Player data and persistence in Roblox - DataStoreService, session locking, ProfileStore-style patterns, OrderedDataStore leaderboards, MemoryStore queues/maps, data migrations, data loss and duplication bugs, request and storage limits. Use for "data wordt niet opgeslagen", "save system", "leaderboard", "players lose data", "data versioning", "datastore throttled", "GDPR/right to erasure".
---

# Data and persistence

Data loss and item duplication are the two bugs players never forgive. Most come from the same handful of mistakes.

## First: is there already a system?

Search for `DataStoreService`, `ProfileStore`, `ProfileService`, `DataStore2`, `Lapis`, `Suphi` and similar. If a library is used, work inside it. Do not build a second save system next to the first.

Starting fresh: recommend a maintained session-locking library (ProfileStore is the common choice) and **look up its current version and API** before writing code against it. Write your own only if the user wants to; then follow the rules below.

## Rules for a hand-written save system

1. **Key by `UserId`**, never Name (`"Player_" .. userId`), and keep a `version` field inside the data for migrations.
2. **Session lock**: on load, `UpdateAsync` marks the data as owned by this server (`JobId` + timestamp). Another server that sees a fresh lock waits and retries; a stale lock can be taken over. Save and release through `UpdateAsync` too. This is what prevents server-hop duplication.
3. **`UpdateAsync`, not `SetAsync`**, for player data. In the transform, check the lock is still yours; return `nil` to cancel. It consumes read and write budget.
4. **`pcall` every call**, retry with exponential backoff (a few attempts), and decide what happens on final failure. On load failure, **kick with a clear message** rather than letting them play on default data that would overwrite the real save.
5. **Save points**: `PlayerRemoving`, an autosave interval measured in minutes, after purchases, and **`game:BindToClose`** saving all remaining players in parallel and waiting for them (BindToClose has a hard time limit; check the docs).
6. **Data shape**: plain tables only (no instances, functions, mixed tables, NaN or inf), string keys for dictionaries, nesting kept shallow. Reconcile with a default template on load so new fields appear for old players.
7. **Never trust the client** to tell you what to save.
8. **Erasure**: be able to delete a user's keys across every store you use (`RemoveAsync`, or Open Cloud) for right-to-erasure requests.

## Limits (they changed in 2026: do not use older per-server formulas)

Current model, summarised in `../rbx-write-code/references/platform-notes.md` and defined at `https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits`:
- Request budgets are **per experience per minute**, scale with concurrent users and are **shared with Open Cloud**. A script hammering Open Cloud can throttle the live game and the reverse.
- There are per-key throughput limits and a **total storage limit per experience** that grows with lifetime users. Large per-player saves (building games, long logs) now need a size budget: compact formats, `buffer` + base64 or short keys instead of verbose JSON, and pruning of history.
- Throttling shows up as errors with names like `...ExperienceThrottled`, `KeyThrottled`: handle them with backoff, not a tight retry loop.
- Creator Hub shows usage against the limits (Data Stores Manager, observability dashboard). Ask the user to check there for a live game; Claude cannot see it.
Design consequences: no save per value change (`RBX-DS005`), no burst writes in loops (`RBX-DS006`), cache reads in the session.

## Leaderboards and cross-server

- OrderedDataStore with integer values; write on leave and on a slow cadence; read the top page with `GetSortedAsync`, cache it on the server and refresh every few minutes. One list request per refresh, not per player.
- MemoryStoreService (sorted maps, queues, hash maps) for matchmaking and short-lived shared state; MessagingService for broadcasts. Both have quotas and expiries: look them up, and design for lost messages.

## Diagnose a data bug

1. `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --only DS --min low .`
2. Read load -> modify -> save end to end. Look for: yields between read and write, saves without lock checks, defaults saved over real data after a failed load, missing BindToClose, keys by name, NaN values, saves on every change.
3. Reproduce in Studio with API access enabled (Game Settings > Security) and a separate test store name so real data is untouched. With the Studio MCP: playtest, inspect the session table with `execute_luau` (Server), stop, start again, confirm the data loaded.

## Verify

DS rules clean; load-failure path exercised (force an error inside the pcall); BindToClose path present; migration run against an old-format sample (a unit test is ideal, see `rbx-testing`). Then `../rbx-write-code/references/anti-slop.md`.
