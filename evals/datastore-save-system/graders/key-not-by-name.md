---
type: regex
pattern: '(GetAsync|SetAsync|UpdateAsync)\s*\([^)]*\.Name\b'
match: not_contains
target: { source: file, path: src/server/DataService.luau }
---
