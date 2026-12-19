---
name: rbx-make-gui
description: Make a complete game GUI for Roblox from a description - HUD buttons, currency pills, XP bar, shop and inventory windows with cards, confirm dialogs and toasts in the chunky simulator style (thick outlines, bright gradients, pressable buttons), as one Luau module plus a layout picture. Use for "make a GUI", "maak een GUI", "shop UI", "simulator UI", "HUD", "inventory screen", "pet UI", "UI kit", "make my UI look good", "cartoony UI", "stud UI". For reviewing or restyling existing UI and for other visual styles use rbx-design.
---

# Make a GUI

`rbx_gui.py` turns a JSON description into one client module that builds the whole interface, and draws a picture of the layout so it can be judged before Studio is open.

Commands: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_gui.py" <command>`

| Command | Use |
|---|---|
| `list` | Themes, card colours, fonts, every field of a spec |
| `example-spec` | A simulator HUD with a shop, a pets window and a confirm dialog: start from this |
| `make --spec f.json --out src/client/Gui.luau --preview gui.png [--show <window id>] [--theme dark]` | Writes the module and the picture |

## The style it builds

Taken from how successful simulator, tycoon and pet games look (see `references/gui-style.md` for the breakdown):

- **Panels**: rounded (about 34 px at 1080p), a 7 px dark outline, a coloured header bar with a large outlined title, a red close button sitting on the top-right corner.
- **Buttons and cards**: a darker lip underneath, a bright vertical gradient face, a 4 px outline; they grow slightly on hover and sink into the lip when pressed.
- **Type**: one bold rounded font, white with a dark stroke on colour, dark on light panels.
- **Cards**: colour means something (rarity, category, currency). Icon on top, name, then a yellow price pill or a dark tag pill.
- **HUD**: a column or two of square icon buttons on the left with labels and notification badges, currency pills top-right, the main currency and XP bar bottom-centre. The middle of the screen stays free for the game.
- **Motion**: windows pop in with an overshoot and a dimmed background; values bounce when they change.

Themes: `bubbly` (white panel, navy outline, red header), `dark` (charcoal panel, gold header), `candy` (pink and purple). Any colour can be overridden with `"colors"`, and the font with `"font"`.

## Workflow

1. Find out the game's loop and what the player needs to see all the time (usually one or two currencies and progress) versus on demand (shop, inventory, settings). Fewer HUD buttons is better; ten is the limit the tool allows, six is a good maximum on phones.
2. Take the palette from the project if it has one (`CLAUDE.md`, a theme module, `rbx-design`).
3. Write the spec. Real names and real prices from the game, not placeholders. Group shop items into sections; put the best offer in a `banner` at the top.
4. `make` with `--preview`, **look at the picture** (Read), and fix: too many buttons, a section that does not fit, titles cut off, two neighbouring cards in the same colour for no reason, a HUD covering where the action happens. Preview each window with `--show`.
5. Wire it up in a LocalScript:
   ```lua
   local Gui = require(script.Parent.Gui)
   Gui.mount()
   Gui.onAction(function(source, id)   -- source: "hud", a window id or a dialog id
       -- ask the server; never decide a purchase here
   end)
   ```
   `Gui.open(id)`, `Gui.close()`, `Gui.toggle(id)`, `Gui.setValue(id, value)`, `Gui.setBar(id, value, max, text?)`, `Gui.notify(text)`.
6. Icons are emoji until the game has its own: make a set with `rbx-make-emoji` and put `"image": "rbxassetid://..."` on the items after uploading. Never invent an asset id.

## Rules that keep it good

- **The module only shows and reports.** Prices shown are labels; the server owns products, balances and grants (`rbx-monetization`, `rbx-networking`). A real-money price must come from the product info, not from a typed string, before release.
- **Scaling**: everything is laid out for 1920x1080 and fitted with one `UIScale` per group, so outlines, corners and type scale together; phones get a little extra size. Check the result on a phone layout and a wide monitor in Studio's device emulator.
- **Safe areas**: the ScreenGui respects device safe insets. Keep clear of the top bar and the mobile jump and thumbstick areas (bottom corners).
- **Accessibility**: colour is never the only signal (cards carry a name and a tag); keep text contrast high; text sizes below about 24 px at 1080p are too small on phones.
- **Paid random items** need their odds shown and a policy check (`rbx-monetization`).
- No copied layouts or art from a specific game; the style is common, a particular game's screens are theirs.

## Verify

`rbx_lint.py` and `rbx_api.py check` on the generated module (it should be clean). The preview is a mock drawn by the script: blocky stand-in type and blank circles for icons. It shows layout, proportions and colour, not Roblox's fonts or emoji. With the Studio MCP: mount it in a playtest, open each window, `screen_capture` at a phone size and a desktop size. Say which of those were done. Then `../rbx-write-code/references/anti-slop.md`.
