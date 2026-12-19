# Contributing

- Instructions in skills and agents are in English; skills should still trigger on Dutch and other languages (add example phrases to the description).
- Every skill ends with verification and the anti-slop check (`skills/rbx-write-code/references/anti-slop.md`).
- Agents that judge (audit, analysis, verification) must not have Edit/Write tools.
- Never hard-code version numbers, quotas or limits that change; tell Claude to look them up.

## New lint rule
1. Add it in `scripts/rbx_lint.py` with an id in the right group (S, P, DS, D, Q), a severity and a concrete fix.
2. Add a bad case to `fixtures/bad` and keep `fixtures/good` clean.
3. Run it on real projects and check the false-positive rate before raising the severity above `low`.
4. `python3 -m unittest discover tests` and regenerate `docs/lint-rules.md`.

## Platform facts
`skills/rbx-write-code/references/platform-notes.md` holds the dated facts with their sources. When Roblox changes something, update that file first, then the skills that mention it. Never state a limit or version without a source.

## Evals
`evals/` has one folder per case (`prompt.md` + `graders/`). Add a case when you add a skill; prefer regex and file graders over judge rubrics for long output. Run with `claude plugin eval .`.
