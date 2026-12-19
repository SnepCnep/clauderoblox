# Evals

Eight cases for `claude plugin eval` (Claude Code v2.1.269 or later). Run from the plugin root:

```
claude plugin eval .                 # all cases, 3 runs each, with a no-plugin baseline
claude plugin eval . --tag core      # the core set
claude plugin eval . --case 'audit-*' --runs 1
```

Each case is a folder with `prompt.md` (what a user would type) and `graders/` (regex, file and tool checks plus short rubrics for a judge model). Runs use your Claude account and count against its usage. Results land in `evals/results/` (gitignored).

These cases were written against the documented format but had not been executed when v0.2.0 was packaged; expect to tune a grader or two on the first run.
