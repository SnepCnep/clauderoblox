# UI system structure

## Theme module

```lua
--!strict
local Theme = {}

Theme.Color = {
	Background = Color3.fromRGB(18, 20, 28),
	Surface = Color3.fromRGB(30, 34, 46),
	SurfaceRaised = Color3.fromRGB(42, 47, 63),
	Primary = Color3.fromRGB(255, 196, 61),
	Accent = Color3.fromRGB(92, 200, 255),
	Success = Color3.fromRGB(102, 214, 128),
	Danger = Color3.fromRGB(240, 88, 88),
	Text = Color3.fromRGB(240, 242, 248),
	TextMuted = Color3.fromRGB(150, 158, 178),
}

Theme.Font = {
	Body = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Medium),
	Heading = Font.new("rbxasset://fonts/families/BuilderSans.json", Enum.FontWeight.Bold),
}

Theme.TextSize = { Caption = 14, Body = 18, Title = 24, Display = 36 }
Theme.Space = { XS = 4, S = 8, M = 12, L = 16, XL = 24, XXL = 32 }
Theme.Radius = { Small = UDim.new(0, 6), Large = UDim.new(0, 12) }

Theme.Tween = {
	Fast = TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	Normal = TweenInfo.new(0.22, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
}

return table.freeze(Theme)
```

The palette above is a placeholder for structure. Derive the real one from the game's art direction (environment colors, brand color, genre conventions) and state why.

## Rules

1. **One source of truth.** No `Color3.fromRGB` or pixel numbers inside screens except via Theme.
2. **Hierarchy through size, weight and contrast**, not through more colors. One primary action per screen in the Primary color.
3. **Spacing from the scale only.** Mixed 7px/10px/13px gaps are the most visible sign of generated UI.
4. **Few corner radii.** One for small controls, one for panels. Not every element needs a stroke *and* a gradient *and* a shadow.
5. **Grids.** Align edges. Cards in a grid have equal sizes; text baselines line up.
6. **States.** Every button: default, hover/selected, pressed, disabled. Every list: loading, empty, error.
7. **Numbers.** Format with separators/abbreviations (1.2K, 3.4M) via one helper; tabular-looking alignment in lists.
8. **Motion with purpose.** Open/close panels (0.15-0.25 s), confirm actions, draw attention to rewards. No idle wobble on everything.
9. **Performance.** Build screens once and toggle `Visible`/`Enabled`; update only changed values; avoid many CanvasGroups.

## Component shopping list (build only what the game needs)

Button (primary/secondary/icon), Panel/Window with header + close, Tab bar, Item card, Currency display, Progress bar, Toast/notification, Modal confirm, Tooltip (PC) / long-press info (touch), List with empty state.
