# Makers: sounds, emoji, effects, 3D

Four scripts that produce asset files from a description. Claude writes a small JSON spec, runs the script, looks at or measures the result, and adjusts. Uploading to Roblox stays a step for you: every asset is moderated and asset ids only exist after an upload.

| You ask | Skill | Script | You get |
|---|---|---|---|
| "a coin sound", "hit sounds with variation" | `rbx-make-sfx` | `rbx_sfx.py` | `.wav` files |
| "emoji for reactions in my colours", "an icon for this button" | `rbx-make-emoji` | `rbx_emoji.py` | `.png` files, a sprite sheet, `Emoji.luau` |
| "an explosion", "level-up effect" | `rbx-vfx` | `rbx_vfx.py` | `Effects.luau`, particle textures |
| "an oak tree", "a studded pet egg", "a sports car", "a campsite scene" | `rbx-make-3d` | `rbx_mesh.py` | `.glb` with baked colours + `.parts.json`, a preview picture |

| "a shop and HUD for my simulator" | `rbx-make-gui` | `rbx_gui.py` | `Gui.luau`, a layout picture |

Every script has `list` (presets), `example-spec` (a spec to start from) and `make`.

## What Claude can and cannot check

| | Checked by the script | Looked at by Claude | Needs you |
|---|---|---|---|
| Sounds | length, loudness, silence, upload rules | no: Claude cannot hear | listen and pick |
| Emoji and icons | size, format, not empty | yes, the PNG | taste; the upload |
| Effects | property names, sequence format, particle count | no: needs a running game | watch it in Studio and tune |
| 3D models | triangles per mesh, closed surfaces, size | yes, a shaded preview from several sides | the look in Studio lighting; colours after import |

## Limits, plainly

- Sounds are synthesised: UI, pickup, hit, jump, retro. No recordings, voices or music.
- Emoji are flat vector-style drawings. They cannot be shown inside chat messages (chat goes through TextChatService); use them for reactions, stickers and UI.
- Models are procedural: detailed props, plants, buildings, vehicles, simple creatures and scenes, coloured per vertex. No UV maps or image textures, no rigs, no realistic characters.
- Effects are a first version with reasonable numbers, not a tuned effect.
- All designs are original. The makers are not for copying another game's or platform's emoji, sounds or models.

## Spec fields

**Sound layer**: `wave` (sine, square, triangle, saw, noise), `freq`, `freq_end`, `duration`, `delay`, `volume`, `attack`, `hold`, `curve`, `duty`, `vibrato_depth`, `vibrato_rate`, `jump_at`, `jump_mult`, `lowpass`, `lowpass_end`.

**Emoji shape** (coordinates 0 to 1, top-left origin): `circle` (cx, cy, r), `ellipse` (cx, cy, rx, ry, rotate), `rect` (cx, cy, w, h, radius, rotate), `polygon` (points), `line` (points, width), `arc` (cx, cy, rx, ry or r, start, end, width). Paint: `fill`, `fill2` (vertical gradient), `outline` + `outline_width`, `soft` (fade the edge). Colours are `#RRGGBB` or `#RRGGBBAA`.

**Model**: run `rbx_mesh.py shapes` for every shape, modifier and field, and `rbx_mesh.py spec <name>` for a worked example. Recipes: `skills/rbx-make-3d/references/modeling.md`.

**Effect**: `life`, `emitters`: each with `burst` or `rate`, `texture` (soft, spark, ring, puff, square) and `props`. Run `rbx_vfx.py list` for the properties.
