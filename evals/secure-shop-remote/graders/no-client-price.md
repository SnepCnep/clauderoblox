---
type: regex
pattern: 'OnServerEvent\s*:\s*Connect\s*\(\s*function\s*\([^)]*\b(price|cost|amount|coins)\b'
match: not_contains
flags: i
target: { source: file, path: src/server/Shop.server.luau }
---
