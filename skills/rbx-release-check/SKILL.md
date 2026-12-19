---
name: rbx-release-check
description: Pre-release checklist for a Roblox game or update - security, data safety, purchases, performance on mobile, debug code removed, settings and experience questionnaire. Use for "kan ik dit publishen", "release check", "ready to launch?", "before I update the game".
---

# Release check

Run in order; stop and report blockers before continuing.

1. **Scanners**:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --min medium .`
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_remotes.py" .`
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_graph.py" .`
   Any `high` finding, HIGH remote, require cycle or server module required from the client = blocker until confirmed false positive.
2. **Security and policy**: no `require(id)`, `loadstring`, unknown scripts from free models; admin/debug remotes removed or gated; secrets only in the Secrets Store. All player-to-player chat goes through `TextChatService`; paid random items show odds and respect `PolicyService` (`rbx-monetization`).
3. **Data**: DataStore names unchanged (or migration in place and tested); BindToClose present; load failure kicks instead of overwriting; tested with a test store.
4. **Purchases**: one ProcessReceipt, idempotent, persists before granting; game pass checks on the server; product ids point to the live products.
5. **Performance**: playtest with the Studio MCP or ask for a run on a low-end phone; check memory after ~5 minutes; StreamingEnabled behaviour if used.
6. **Clean-up**: no debug prints spam, no test commands, no placeholder UI text, no TODO stubs in shipped paths (`rbx_lint.py --only Q002`).
7. **Settings** (ask the user to confirm; Claude can't see these from code): API services/HTTP access as intended, experience questionnaire / content maturity up to date, devices and max players set, thumbnails and description current, version history saved before publishing.
8. **Update safety**: for updates to a live game, plan how old servers are shut down (migrate/soft shutdown), that new code reads old data, and what the rollback is (`rbx-liveops`). For a live game, ask the user to look at DataStore usage against the limits in Creator Hub.

Output: **Blockers**, **Should fix**, **Checked and fine**, **Not checked (needs you)**. Don't say "ready to publish" while blockers remain.
