---
name: roblox-devkit-safe-data
description: Use when writing or changing code that saves or loads player data with DataStoreService, OrderedDataStore or MemoryStore, or when players report lost or duplicated data.
---

# Safe player data (Roblox Dev Kit)

Data loss and item duplication are the bugs players do not forgive.

1. If the project already uses a data library (ProfileStore and similar), work inside it. Do not add a second save system.
2. Key by `UserId`, never by name. Keep a `version` field in the data for migrations.
3. Use `UpdateAsync`, not `SetAsync`, for player data, with a session lock (which server owns the data) so two servers cannot both save.
4. Wrap every DataStore call in `pcall`, retry a few times with growing delays, and decide what happens when it still fails.
5. If loading fails, kick the player with a clear message. Never let them play on default data that will overwrite their real save.
6. Save on `PlayerRemoving`, on an interval of minutes, after purchases, and in `game:BindToClose` for everyone still in the server.
7. Never save on every value change and never write in a tight loop: request limits are per experience and shared with Open Cloud, and there is a total storage limit per experience.
8. Store plain tables only: no Instances, functions, NaN or mixed array/dictionary tables.
9. Add new fields with defaults on load; do not rename or remove fields in the same update that old servers still run.
10. Developer products: one `ProcessReceipt` in the whole game, idempotent by `PurchaseId`, grant and save before returning `PurchaseGranted`, return `NotProcessedYet` on any failure.
11. Never let the client tell the server what to save.

Test with a separate test DataStore name, including a forced load failure and a server shutdown.
