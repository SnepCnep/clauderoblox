---
name: rbx-input
description: Player input and controls that work on keyboard/mouse, touch and gamepad - Input Action System (InputContext, InputAction, InputBinding), rebinding, button prompts per device, mobile buttons, camera and character controls. Use for "controls", "keybinds", "mobile buttons", "gamepad/console support", "sprint/dash key", "works on PC but not on mobile", "input action system".
---

# Input

More than half of Roblox players are on phones, and console needs a gamepad path for everything. Design the action first, then bind it per device.

## Use the Input Action System for gameplay actions

Instances, not code, describe input (check the current guide before building: `https://create.roblox.com/docs/input/input-action-system`):
- `InputContext` groups actions (`PlayContext`, `MenuContext`); enable or disable a whole context when the game state changes; `Priority` and `Sink` decide who gets an input first.
- `InputAction` is one mechanic ("Sprint", "Fire", "Move") with a `Type` (bool, 1D, 2D direction...).
- `InputBinding` maps hardware to the action: one per device family (key, gamepad button or stick, and a `UIButton` for touch).
- React to the action's events/state in a LocalScript; show prompts from `InputAction.PreferredBinding` so the hint matches the device in use.
- It is required for Server Authority (input must be read through actions in the simulation).

Existing projects on `ContextActionService` or `UserInputService` work fine; do not rewrite them unasked. Do not mix systems for the same action. `Player:GetMouse()` is legacy (no touch or gamepad).

## Rules

- **Every action reachable on every supported device.** If the game is marked for phone, each action has a touch control; for console, a gamepad binding and selectable UI.
- **The client reads input, the server decides outcomes.** Input handlers send intent ("use ability 2 at this target"), never results. Cooldowns are enforced on the server.
- **Touch**: thumb-sized targets in the lower corners, away from the default jump button and thumbstick; nothing important under the notch or top bar; hold and double-tap have alternatives.
- **Gamepad**: UI navigation works without a cursor (`GuiService.SelectedObject`, selection order); B/Circle closes menus; no action needs a keyboard.
- **Keyboard**: do not bind keys Roblox uses (Esc, F9, chat `/`, Shift-lock if enabled); allow rebinding if the game has more than a handful of actions, and save bindings per player.
- **Typing**: ignore gameplay input while a TextBox is focused (`gameProcessedEvent`, or contexts with Sink).
- **Feel**: respond on press, not on release; buffer inputs briefly for action games; show feedback within a frame.

## Check on devices

Studio's device emulator covers layout, not feel. With the Studio MCP: `skill` has a device-simulation guide; playtest, `user_keyboard_input` / `user_mouse_input`, and `screen_capture` for button placement. Ask the user to try a real phone and a controller before calling it done, and say that you could not.

Finish with `../rbx-write-code/references/anti-slop.md`.
