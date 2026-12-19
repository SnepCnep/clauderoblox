---
type: regex
pattern: 'Instance\.new\s*\(\s*\"[^\"]+\"\s*,'
match: not_contains
target: { source: file, path: Door.server.luau }
---
