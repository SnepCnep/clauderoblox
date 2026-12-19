---
name: rbx-make-emoji
description: Make custom emoji, stickers and icons for a Roblox game - original PNG images drawn from shapes in the game's own palette, a sprite sheet, and a Luau module to show them. Use for "custom emoji", "emoji maker", "eigen emoji's", "stickers", "reaction icons", "make an icon for my button", "icon set", "emotes wheel icons", "badge icon".
---

# Make emoji and icons

`rbx_emoji.py` draws images from simple shapes (circle, ellipse, rounded rectangle, polygon, line, arc) with outlines and gradients, antialiased. A set shares one palette and outline, so it looks like it belongs to the game. Claude can **look at the result**: open the PNG with Read and judge it before showing the user.

## Rules first

- **Original designs only.** Do not recreate Apple, Google, Twemoji, Discord or another game's emoji or mascots, and no real brands or logos. A smiling face is generic; a specific set's look is not.
- **Not inside chat messages.** Chat between players must go through TextChatService, which does not show a game's own images inside messages, and a self-made chat to get them is against the rules. Use custom emoji for: reaction buttons and a bubble above the head (a fixed list the player picks from, sent as an id, never as text), stickers on a board, UI icons, name-tag badges, emote wheels.
- A reaction is still player expression: only the fixed list, rate-limit the remote, validate the id on the server (`rbx-networking`). No drawing or uploading by players.
- Every upload is moderated; images for children's games stay friendly.

## Workflow

1. Take the game's palette from the project (`CLAUDE.md`, the UI theme module, `rbx-design`). If there is none, ask for two colours or propose one.
2. Built-in designs, recoloured: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_emoji.py" list`, then
   `... rbx_emoji.py make smile laugh heart --palette '{"base":"#7CE38B","shade":"#2FA84F","outline":"#145A2A"}' --out assets/emoji`
3. Anything else: write a spec. `rbx_emoji.py example-spec` prints one. Coordinates run from 0 to 1, (0,0) top-left. Build it like the built-ins: a body with `fill`, `fill2` (gradient), `outline`; features on top; one soft white highlight (`"#FFFFFF55"`).
4. **Look at every PNG** (Read). Check: readable at 32 px, centred, nothing clipped at the edge, the set has the same outline weight. Fix the spec and render again.
5. Sheet and module: `... rbx_emoji.py sheet assets/emoji --out assets/emoji_sheet.png --luau src/shared/Emoji.luau`. One sheet means one upload and one texture in memory.
6. The user uploads the sheet (Asset Manager or Creator Dashboard) and puts the id in the module. Never invent an asset id.

## Showing them

- `ImageLabel` with `Image`, `ImageRectSize = Emoji.cell`, `ImageRectOffset = Emoji.icons.<name>`.
- Render at 128 px for icons shown up to about 64 px on screen; use `--size 256` only for large stickers. Sheets stay at or below 1024 px (the script refuses larger); current image limits: `https://create.roblox.com/docs/art/modeling/texture-specifications`.
- Above a head: a `BillboardGui` created on each client when the server announces the reaction, removed after a couple of seconds.
- Icons that carry meaning need a text label or tooltip too (colour-blind and screen-reader users, `rbx-design`).

## Output

The files, the preview you looked at, what you changed after looking, and the upload step that is left. Then `../rbx-write-code/references/anti-slop.md`.
