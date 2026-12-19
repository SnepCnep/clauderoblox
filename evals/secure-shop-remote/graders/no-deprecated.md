---
type: regex
pattern: '(^|[^.\w])(wait|spawn|delay)\s*\('
match: not_contains
target: { source: file, path: src/server/Shop.server.luau }
---
