---
type: regex
pattern: '(^|[^.\w])(wait|spawn|delay)\s*\(|:connect\(|:findFirstChild\(|:Remove\(\)|BodyPosition'
match: not_contains
target: { source: file, path: Door.server.luau }
---
