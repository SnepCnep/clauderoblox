---
type: regex
pattern: 'Color3\.(fromRGB|new|fromHex)\s*\('
match: not_contains
target: { source: file, path: src/client/ShopUI.client.luau }
---
