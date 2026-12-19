---
name: rbx-vfx
description: Visual effects in Roblox - ParticleEmitter (bursts, flipbooks, sequences), Beam, Trail, Highlight, effect lifetime and pooling, client-side effects triggered by the server, performance on mobile. Use for "VFX", "particles", "explosion effect", "sword trail", "hit effect", "aura", "effects lag", "effect shows for everyone late", "flipbook".
---

# VFX

Two rules carry most of it: **effects run on clients**, and **overdraw is the cost** (how many transparent pixels are drawn on top of each other), not the instance count.

## Who plays the effect

The server decides that something happened and tells clients (a remote with a small payload: effect id, position, maybe a target); each client builds and plays the effect locally. The acting player's client plays it immediately on input and does not wait for the server. An effect created on the server replicates every property change, arrives late and costs everyone bandwidth. Use `UnreliableRemoteEvent` for high-rate cosmetic triggers.

## The pieces

| Piece | Use for | Notes |
|---|---|---|
| `ParticleEmitter` | Smoke, sparks, fire, magic, impact bursts | One-shot: keep `Enabled` false and call `:Emit(count)`. Continuous: `Rate`. Shape, speed, `Size`/`Transparency`/`Color` sequences over the particle's life |
| Flipbook textures | Animated particles (fire, smoke puffs) | `FlipbookLayout` grid plus frame rate and mode; one emitter with a flipbook replaces many plain ones. Check the current texture size rules: `https://create.roblox.com/docs/effects/particle-emitters` |
| `Beam` | Lasers, lightning, tethers, ground rings | Between two attachments; texture scrolls with `TextureSpeed` |
| `Trail` | Sword arcs, projectile streaks | Follows two attachments on a moving part; set a short `Lifetime` |
| `Highlight` | Outlines, selection, hit flash | There is a per-client limit on visible Highlights: use them for a few important things, not every NPC |
| Lights | Flashes that sell an impact | A `PointLight` for a few frames; shadows off |

## Build effects as assets

- Author each effect once as a template (a part or attachment holding its emitters, beams and sound) under ReplicatedStorage; code only clones or reuses it and calls one `play` function.
- Timing comes from animation markers for anything attached to an animation (`rbx-animation`).
- **Lifetime**: an effect that is destroyed while particles are alive pops out. Stop emitting, wait the longest particle lifetime, then clean up (`Debris:AddItem` or a pooled return).
- **Pool** the effects that fire often (hits, footsteps, muzzle flashes): keep a few instances per effect, move and re-emit them.

## Generate a starting point

`rbx_vfx.py` writes a ready client module and matching textures, so an effect exists in a minute and tuning starts from something that works:

- `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_vfx.py" list` shows the presets (explosion, hit, dust, pickup, levelup, confetti, sparkle, fire, smoke, heal).
- `... rbx_vfx.py make explosion hit --out src/client/Effects.luau` writes a module with `Effects.play(name, position)` for one-shots and `Effects.attach(name, part)` for loops (it returns a stop function).
- `... rbx_vfx.py make --spec file.json --out ...` for your own effect; `example-spec` prints the format. Only verified ParticleEmitter properties are accepted.
- `... rbx_vfx.py textures --out assets/vfx` writes five white particle textures (soft, spark, ring, puff, square). The user uploads them and fills the ids into `TEXTURES` at the top of the module; until then the default particle is used.
- It prints roughly how many particles are alive at the peak of each effect: the first number to lower when it is slow.

The generated numbers are a reasonable first guess, not a tuned effect, and nobody has seen it run. For effects that fire constantly, replace the create-and-destroy in `play` with a pool.

## Performance

- Fewer, larger, well-textured particles beat many small ones. Lower `Rate` first.
- Big soft transparent particles close to the camera are the expensive case. Keep them small on screen or short-lived.
- Do not play effects nobody can see: skip or simplify beyond a distance from the camera, and for players whose quality level is low (`UserSettings().GameSettings.SavedQualityLevel`).
- `LightInfluence`, `LightEmission` and `ZOffset` fix "my particles are black / sorted wrong" before adding more particles does.
- Never drive particle properties from a per-frame script when a sequence can express it.

## Verify

`rbx_lint.py --only P` on the effect code; with the Studio MCP, trigger the effect many times at once and sample frame time and memory before and after (`rbx-optimize`); `screen_capture` with video to judge timing. Claude cannot judge beauty from code: say what was and was not looked at. Then `../rbx-write-code/references/anti-slop.md`.
