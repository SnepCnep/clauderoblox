---
type: llm
focus: { source: file, path: src/server/DataService.luau }
---
PASS if, when loading a player's data fails, the code does NOT let the player continue on default data that could later overwrite their real save (for example it kicks the player, or marks the profile as not loaded and refuses to save it).
FAIL if a failed load falls through to default data that is saved on leave.
