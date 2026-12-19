---
type: regex
pattern: 'DEBUG|\u2705'
match: not_contains
target: { source: file, path: Coins.luau }
---
