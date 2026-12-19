# What good Roblox game GUIs have in common

Notes from looking at shop and HUD designs sold and shown for Roblox simulator games (December 2026), and from Roblox's own UI guidance (`https://create.roblox.com/docs/production/game-design/ui-ux-design`, `https://devforum.roblox.com/t/3074034`).

## Three recurring looks

| Look | Panel | Header | Cards | Where it fits |
|---|---|---|---|---|
| Bubbly | white, navy outline, large radius | solid red or blue bar, white title, X on the corner | saturated gradients, sometimes a faint checker pattern, yellow price pill | pet, clicker and collecting simulators |
| Dark premium | charcoal, near-black outline | gold bar with icon and title, currency pill beside it | big green, blue, orange and purple gradient tiles, green buy buttons | tycoons, shooters, "deluxe" shops |
| Retro stud | wood or stud-textured frame, square corners | bright gradient strip per category | pixel type, one gradient row per item, coin icon on the price | stud-style and classic-themed games |

`rbx_gui.py` builds the first two (themes `bubbly`, `candy`, `dark`). The retro look needs image assets (textures, pixel font) and is a job for `rbx-design` with the user's art.

## Layout patterns

- HUD: icon buttons in a grid on the left edge, vertically centred; a timer or badge on the button that needs attention; main currency bottom-centre with level and XP under it; other currencies top-right; a help or settings icon in a corner.
- Shop: best offer as a wide banner on top, then sections with a divider and a row of three cards, then another banner. Scrolls vertically; the scrollbar takes the header colour.
- Inventory: grid of square cards coloured by rarity, tag pill with the rarity name, equipped count in the section title.
- Dialogs: short question, two buttons, the positive one green.
- Offers appear on top of the game with the background dimmed; one window at a time.

## Details that make it look finished

- Every pressable thing has the same construction (lip, face, outline), so players learn it once.
- Outline thickness has two or three steps: panels thickest, buttons medium, pills and text thinnest.
- Gradients run top (lighter) to bottom (darker) everywhere, so the light seems to come from one place.
- White outlined text on colour; never thin fonts with a thick stroke (the stroke swallows the letters).
- Icons overlap their card slightly or are large enough to dominate it.
- Numbers get short forms (1.2K, 3.4M) and bounce when they change.
- Spacing is consistent: one gap size between cards, one padding inside panels.

## Mistakes seen in weak GUIs

Too many HUD buttons; every card a different unrelated colour; tiny type on phones; windows built in offset pixels that fall off small screens; strokes that do not scale; flat buttons with no pressed state; UI covering the jump button; purchase prompts that open on join.
