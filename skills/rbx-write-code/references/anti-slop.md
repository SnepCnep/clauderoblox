# Anti-AI-slop standard (Roblox Dev Kit)

"Slop" is code or text that looks finished but was not thought through: generic, padded, confidently wrong. Every skill in this plugin ends by checking its output against this list. If a line from your output matches, fix it before you report.

## In code

1. **Comments that restate the code.** `-- Create a new part`, `-- Loop through players`, `-- This function handles X`. Delete them. Keep comments that say *why*: a constraint, an engine quirk, a link to the bug.
2. **Placeholders.** `-- TODO: implement`, `-- add your logic here`, `...rest of code`, stub functions that return nothing. Either implement it or say clearly in the reply that it is not done.
3. **Invented APIs.** Methods, properties, events or enum items that don't exist (`Player:GetCoins()`, `Humanoid.OnDamaged`). If you are not certain an API exists, verify it against the API dump (`rbx_api.py verify`, or the `rbx_api` tool) or the Roblox docs before using it.
4. **Deprecated APIs** out of habit: `wait`, `spawn`, `delay`, `:connect`, BodyVelocity, `Humanoid:LoadAnimation`, `SetPrimaryPartCFrame`. See `deprecated.md`.
5. **Defensive noise.** `if part and part.Parent and part:IsA("BasePart") and part ~= nil then` around values that cannot be nil; `pcall` around code that cannot error. Guard real boundaries (client input, yields, `FindFirstChild`), not everything.
6. **Swallowed errors.** `pcall(f)` with the result ignored; `warn("Error!")` without the error. Handle, retry, or surface it.
7. **Fake generality.** A `Utils` module with one function, an `EventBus` wrapping one remote, a config table nobody else reads, OOP classes for a single instance. Build the simplest thing that the actual requirement needs.
8. **Client trust.** The client sends price, damage, reward or position and the server uses it. Always wrong.
9. **Polling.** `while wait() do` checking a value that has a Changed event.
10. **Magic numbers** sprinkled inline (`if dist < 17.5`). Name them once at the top.
11. **Debug leftovers.** `print("here")`, `print("DEBUG", ...)`, emoji in logs.
12. **Unused code.** Unused services, locals, parameters, whole functions "for later".
13. **Copy-paste variants.** Five near-identical functions that differ by one value. Use data.
14. **Inconsistent style** with the surrounding project (naming, module pattern, quotes, tabs).

15. **Stale platform knowledge.** Per-server DataStore budget formulas, custom chat over remotes, client-side anti-cheat as the answer to speed hacks, `ContextActionService`-only input for a new game, the standalone Studio MCP server. Check `platform-notes.md` and the docs.

## In replies and docs

16. **Claims without evidence.** "This is fully secure", "optimized", "production-ready", "tested" - only if you actually verified it, and then say how.
17. **Padding.** Restating the question, long intros, summaries of what the user can already see, "Great question!".
18. **Lists of generic tips** instead of findings in *this* code with file:line.
19. **Hedged non-answers.** If you know, say it. If you don't, say what you would check.
20. **Emoji, ASCII banners, excessive bold.**
21. **Hallucinated numbers.** Limits, quotas, prices, version numbers from memory. Look them up or leave them out.

## Self-check (run before reporting)

- Could I delete 20% of this without losing anything? Then do it.
- Does every API I used exist today? (Check when unsure.)
- Is every client value validated on the server?
- Did I run the checks I said I ran?
