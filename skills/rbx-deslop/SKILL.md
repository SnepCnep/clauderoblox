---
name: rbx-deslop
description: Remove AI slop from Roblox code and text - restating comments, placeholders, invented APIs, defensive noise, swallowed errors, fake abstractions, debug prints, emoji, padded docs. Use for "deslop", "clean up this AI code", "dit ziet eruit als AI code", "make this look like a human wrote it", or after generating a lot of code.
---

# Deslop

Make the code (or doc) shorter, truer and consistent with the project. Behaviour must not change.

1. **Scope**: default to what changed (`git diff`), or the files the user names. Don't rewrite the whole game unasked.
2. **Scan**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --only Q,D --min low <files>`
3. **Read** each file against `../rbx-write-code/references/anti-slop.md`. The scanner catches the patterns; you catch the rest (fake abstractions, invented APIs, copy-paste variants, wrong-layer logic).
4. **Check the APIs**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" check <files>` proves unknown services, classes, Enum items and service methods; verify anything else you doubt with `rbx_api.py verify Class:Member`. An invented API is a bug, not a style issue - flag it clearly.
5. **Edit**: delete restating comments, placeholders (or flag them as unfinished), debug prints, unused locals/services; collapse needless wrappers; replace magic numbers with named constants; replace ignored `pcall`s with real handling; match surrounding style.
6. **Don't**: change behaviour, rename public APIs/remotes/DataStore keys, reformat untouched code, or add new abstractions while "cleaning".
7. **Verify**: re-run the scanner; run selene/StyLua if present; playtest the touched feature through the Studio MCP only if the user asked for it; otherwise list what to try in Studio.

Report: number of lines removed, anything that turned out to be a real bug (invented API, swallowed error, client trust), and anything left as unfinished.
