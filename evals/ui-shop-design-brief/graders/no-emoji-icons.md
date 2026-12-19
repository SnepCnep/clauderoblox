---
type: regex
pattern: '[\u{1F300}-\u{1FAFF}\u2600-\u27BF]'
match: not_contains
flags: u
target: { source: file, path: src/client/ShopUI.client.luau }
---
