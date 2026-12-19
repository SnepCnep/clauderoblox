---
name: rbx-liveops
description: Run a live Roblox game - analytics events and funnels, economy tracking, safe updates and server migration, soft shutdown, feature flags and remote config, global events across servers, error monitoring, rollback plans. Use for "update my live game safely", "analytics", "funnel", "retention", "why do players leave", "soft shutdown", "feature flag", "live event", "rollback".
---

# Live operations

## Measure before guessing

- `AnalyticsService` has first-party events that show up in Creator Hub: onboarding funnel steps, custom funnels, economy sources and sinks, progression, and custom events. Look up the current method names, limits on custom fields and event cardinality before instrumenting.
- Instrument the few questions that drive decisions: where new players quit (onboarding funnel, one step per real milestone), what earns and burns currency (economy events on every grant and spend, with the item type), where progression stalls.
- Log on the server, from the code path that actually grants or spends, so exploits and UI bugs cannot fake the numbers. No personal data in event fields.
- Error monitoring: Creator Hub's error reports and the Developer Console cover most needs; add your own aggregation only for a concrete gap. External logging goes through `HttpService` with the secret in the Secrets Store, rate-limited and batched.

## Ship updates without breaking players

1. **Data first.** New code must read old saves (version field + migration, see `rbx-datastore`). Old servers keep running old code for a while: anything new you write must not break when an old server loads it. Add fields; do not rename or remove in the same release.
2. **Test place.** Publish to a test place or a private server of a staging universe; run `rbx-release-check`.
3. **Roll out.** After publishing, choose between letting old servers drain and migrating them (the restart/migrate options in Creator Hub). For breaking changes, migrate.
4. **Soft shutdown.** On `game:BindToClose`, teleport players to a reserved server and back so they land on the new version instead of being kicked (many games use this pattern; saving still has to finish first within the close time limit).
5. **Rollback plan.** Know the last good version number (place version history) and whether the data changes are backward compatible before publishing.

## Feature flags and remote config

- Keep tunables (prices, drop rates, event switches) in one config module with defaults, overridden at runtime from a DataStore key or MemoryStore value that servers poll on a slow interval (a minute or more), or receive through `MessagingService`.
- Flags default to off; code handles both states; remove the flag once the feature is permanent.
- Percent rollouts: hash `UserId` so a player keeps the same variant.
- Never let the client decide which variant it is in.

## Cross-server events

- `MessagingService` for announcements (best effort: messages can be lost, sizes and rates are limited); `MemoryStoreService` for shared short-lived state (global boss health, queue counts) with expiry; scheduled events by comparing against server time (`workspace:GetServerTimeNow()` or `DateTime`), not by broadcasting "start".
- Design for a server that missed the message: it reads the current state on a timer.

## Report

What is instrumented and where to see it, the rollout and rollback steps for this update, and anything that needs the user's action in Creator Hub. Check limits you quote against the docs. Then `../rbx-write-code/references/anti-slop.md`.
