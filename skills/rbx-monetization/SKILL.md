---
name: rbx-monetization
description: Implement and audit Roblox monetization safely - developer products (ProcessReceipt), game passes, subscriptions, premium payouts, private servers, paid items - plus fair design and policy compliance. Use for "gamepass toevoegen", "developer product", "purchases not granting", "players didn't get their item", "monetization review".
---

# Monetization

Purchases are where bugs cost real money and trust. The engine contracts are strict; follow them exactly.

## Developer products (consumables)

- Exactly **one** `MarketplaceService.ProcessReceipt` callback in the whole game (a second assignment silently replaces the first). Search for it before adding one.
- The callback must be **idempotent**: record handled `PurchaseId`s in the player's saved data (or a dedicated store) and return `PurchaseGranted` immediately for ones already handled.
- Grant **and persist** before returning `PurchaseGranted`. If the player isn't in this server, the data can't be loaded, or saving fails: return `NotProcessedYet` (Roblox retries later).
- Never yield indefinitely inside the callback; handle errors with `pcall` and return `NotProcessedYet` on error.
- Product ids live in one config module; the handler maps id -> grant function.

## Game passes

- Check ownership on the server with `UserOwnsGamePassAsync` (pcall, cache per session) when the player joins and when needed.
- `PromptGamePassPurchaseFinished` is a hint to re-check and grant immediately; it is not proof.
- Gifting or granting passes from scripts isn't possible: grant the *perks* through your own data if you need that.

## Other

- Subscriptions, Premium payouts, paid access, private servers and paid items have their own APIs and rules - **look up the current docs** before implementing; they change.
- Price and product info from `GetProductInfo` is cached by Roblox; don't call it per frame.

## Design and policy

- Make purchases clear: what you get, how long it lasts, no misleading timers or fake scarcity, no pay-to-win that ruins it for free players unless the user explicitly wants that design.
- **Paid random items** are broader than loot boxes: anything random bought with Robux *or with currency that can be bought with Robux* (eggs, spins, chests, upgrade chances, luck boosts). Requirements: show the actual odds before purchase (and the changed odds while a boost is active), and check `PolicyService:GetPolicyInfoForPlayerAsync()` per player: do not offer them when `ArePaidRandomItemsRestricted` is true, and gate trading on `IsPaidItemTradingAllowed`. Read the current guideline before building: `https://create.roblox.com/docs/production/monetization/paid-random-items`. Roll results on the server from the same table the UI displays.
- Age-appropriate design: many players are children. Avoid pressure tactics.

## Audit

`bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --only S008,S009,S005 --min low .` plus a search for `ProcessReceipt`, `PromptProductPurchase`, `PromptGamePassPurchase`, `UserOwnsGamePassAsync`. Then read the receipt flow end to end against the rules above. Test in Studio (test purchases are free there) including: buy twice quickly, leave during purchase, rejoin.

Check `../rbx-write-code/references/anti-slop.md` before reporting.
