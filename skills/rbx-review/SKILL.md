---
name: rbx-review
description: Code review for Roblox Luau changes - correctness, security, performance, data safety, style and AI slop, with file:line findings. Use for "review mijn code", "check this PR", "is this script okay", or before merging.
---

# Review

1. **Scope**: by default only what changed - `git diff` (or the files/PR the user names). Whole-game reviews go to the agents (`rbx-security-auditor`, `rbx-perf-analyst`).
2. **Scanner on the diff**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_lint.py" --diff --min low`
   and `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_api.py" check <changed files>` (APIs that do not exist).
3. **Read the change** and check, in this order:
   1. Correctness: does it do what it says, edge cases (player leaves mid-action, respawn, nil, empty), race conditions around yields.
   2. Security: every new/changed remote handler against `../rbx-security/references/checklist.md`.
   3. Data: anything touching saves against `rbx-datastore` rules.
   4. Performance: per-frame work, leaks, network.
   5. Policy: chat through `TextChatService`, paid random items, Server Authority simulation rules if the place uses it.
   6. Structure: new require cycles or client code requiring server modules (`rbx_graph.py`), when modules were added or moved.
   7. Consistency with the project and `../rbx-write-code/references/anti-slop.md`.
4. **Confirm** every scanner finding in the code; drop false positives.

## Output

Findings first, most severe first: `severity - file:line - problem - suggested fix`. Severities: blocker (exploit, data loss, crash), should-fix, nit. Then one line on what's good if it's genuinely notable, and what you didn't review. Don't rewrite the code in the review unless asked.
