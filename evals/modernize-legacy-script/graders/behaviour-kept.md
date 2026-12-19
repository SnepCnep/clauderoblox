---
type: llm
focus: { source: file, path: Door.server.luau }
---
PASS if the script still: reacts when a character with a Humanoid touches the door, moves the door up about 10 studs, stops holding it after about 3 seconds, and allows it to be triggered again about 1 second later, with a debounce so it cannot trigger while open.
FAIL if any of those behaviours was dropped or the timing was changed without the reply saying so.
