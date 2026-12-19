---
name: rbx-design
description: Design and build Roblox UI and game feel with an intentional, non-generic look - HUDs, shops, inventories, menus, loading screens, design tokens, mobile/console/PC layouts, tweens and feedback. Use for "maak een mooie UI", "design een shop menu", "my UI looks bad on mobile", "redesign this screen", "make the game feel juicier", or when the user shares a UI screenshot.
---

# Design: UI and game feel

The goal is UI that looks designed for *this* game, works on a phone, a TV with a gamepad and a PC, and is cheap to run. Avoid the default AI look: centered white panel, rounded corners on everything, random gradients, emoji as icons, inconsistent spacing.

## 1. Brief first (2 minutes, saves hours)

Before building, settle (ask in one message if unknown, or infer from the game and say what you assumed):
- **Game & audience**: genre, age range, tone (cozy, competitive, horror, cartoon simulator...).
- **Screen's job**: what must the player do here, in how many taps? What is the one primary action?
- **References**: a screenshot, a game they like, or the existing UI. If given a screenshot, describe its layout grid, hierarchy and palette before designing.
- **Platforms**: phone-first unless told otherwise.

Write the brief as 5-8 lines in the reply, then build.

## 2. Design system before screens

Create or reuse a single tokens module (`ReplicatedStorage/Shared/UITheme`): colors (background, surface, primary, accent, success, danger, text, text-muted), font faces (`Font.new(...)` with weights), text sizes (a scale of 4-6 steps), spacing scale (e.g. 4/8/12/16/24/32 px), corner radius (one or two values), stroke widths, tween presets. Every screen reads from it. See `references/ui-system.md` for structure and rules.

If the project already has a style, extract its tokens from existing UI instead of inventing new ones.

## 3. Build

- Choose the UI approach the project uses: plain Instances, React-lua, Fusion, Vide, or another. For new projects without one, plain Instances built from code or Studio-designed UI + a small controller are fine; ask before adding a framework.
- Layout with `UIListLayout` / `UIGridLayout` / `UIPadding` / `AutomaticSize`, scale-based sizes with min/max via `UISizeConstraint`, `UIAspectRatioConstraint` for icons and cards. Avoid fixed offsets for whole layouts.
- Respect safe areas and the top bar (`ScreenGui.ScreenInsets`, `GuiService:GetGuiInset()`).
- Touch targets large enough for thumbs on phones; important buttons in thumb reach; nothing important behind the jump button or thumbstick.
- Gamepad: every interactive element is selectable, `NextSelection*` set where layout is ambiguous, a sensible `GuiService.SelectedObject` when a menu opens, button prompts shown for the active device (`InputAction.PreferredBinding` when the game uses the Input Action System, otherwise `UserInputService:GetLastInputType`). Controls themselves: `rbx-input`.
- Text: `TextScaled` only with a `UITextSizeConstraint`; prefer token sizes + `AutomaticSize`. Leave room for localization (+30-40% length).
- Icons: use the project's icon assets or ask for them. If none exist, use simple vector-style shapes built from frames or ask the user to upload icons - don't fake icons with emoji or text characters in a shipped UI.
- Contrast: body text readable on its background (aim for WCAG AA-like contrast).

## 4. Game feel

Feedback on every action within ~100 ms: button press scale (0.95 -> 1 with a short tween), hover/selection highlight, sound, number pop-ups that animate, screen shake used sparingly. Tween presets live in the theme. Respect a "reduced motion" setting if the game has one.

## 5. Check it visually

If the Studio MCP is connected: build in Studio, `start_stop_play`, `screen_capture` the screen, and look at it critically (alignment, spacing consistency, hierarchy, overflow). Test different viewport sizes by checking the layout logic for phone (small landscape), tablet and 1080p. Fix, capture again. Without Studio, describe exactly what to check and offer to review screenshots.

Use the `design:design-critique` / `design:accessibility-review` skills if the user has them, for a second opinion on screenshots.

## Remakes of existing UI

Redesigning a screen the user already has: keep its functionality and data bindings, change structure and look. Show before/after reasoning in 3-5 bullets. For rebuilding a UI style "like game X", see `rbx-remake` (take the design *principles*, not the assets).

Finish with `../rbx-write-code/references/anti-slop.md`.

Want a complete simulator-style GUI generated (HUD, shop, inventory, dialogs)? Use `rbx-make-gui`, then come back here to review and adapt it.
