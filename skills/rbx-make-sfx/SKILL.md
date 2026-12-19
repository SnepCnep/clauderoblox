---
name: rbx-make-sfx
description: Make sound effects for a Roblox game from a description - synthesised WAV files for UI clicks, coins, pickups, jumps, hits, lasers, explosions, power-ups, footsteps, level-up jingles, with variations. Use for "make a sound", "maak een geluid", "I need a coin sound", "sound effect for my button", "sfx maker", "8-bit sounds", "generate sound effects". For playing sounds in the game use rbx-audio.
---

# Make sound effects

`rbx_sfx.py` synthesises short effects from oscillators and noise. Be clear about what that is: UI, pickup, hit, jump and retro-style sounds. It cannot make recordings (a real door, a voice, rain) or music; for those the user needs a sound library they have the rights to, or the Creator Store.

**Claude cannot hear.** The script reports duration, peak, loudness and a rough pitch, which catches silence and wrong length, not a bad sound. Always say the user has to listen before uploading, and offer two or three variants to choose from.

## Workflow

1. Ask what the sound is for and what it should feel like, only if the request does not say (a "coin" is enough to start).
2. Start from a preset close to it:
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_sfx.py" list`
   `... rbx_sfx.py make coin hit --out assets/sfx`
3. For anything specific, write a spec (start from `rbx_sfx.py example-spec`) and run `make --spec file.json`. Each layer has: `wave` (sine, square, triangle, saw, noise), `freq` and `freq_end` (pitch slide), `duration`, `delay`, `attack`, `hold`, `curve` (how fast it dies away), `duty`, `vibrato_depth`/`vibrato_rate`, `jump_at`/`jump_mult` (pitch jump), `lowpass`/`lowpass_end`, `volume`.
4. Sounds that play often (hits, footsteps) need variation or they grate: `make hit --variations 4` writes four slightly different files; also vary `PlaybackSpeed` a little in code.
5. `rbx_sfx.py info <files>` shows the numbers and whether a file breaks an upload rule.

## Shaping a sound

| Want | Do |
|---|---|
| Higher or lower | change `freq` (double = one octave up) |
| Rising = positive, falling = negative or heavy | `freq_end` above or below `freq` |
| Snappier | shorter `duration`, higher `curve` |
| Softer, less harsh | `sine` or `triangle` instead of `square`/`saw`; add `lowpass` |
| Impact | a short `noise` layer plus a low `sine` that slides down |
| Reward | two or three notes with `delay`, each higher (major chord: x1, x1.26, x1.5) |
| Retro | `square` with `duty` 0.25-0.5, `jump_at` for the coin effect |

## Into Roblox

- Upload through the Asset Manager or the Creator Dashboard. Requirements and the monthly upload quota are on `https://create.roblox.com/docs/audio/assets`; at the time of writing: mp3, ogg, wav or flac, under 20 MB, under 7 minutes, sample rate at most 48 kHz. If a WAV is refused, convert it to ogg or mp3 and try again. Every upload is moderated.
- The user needs the rights to what they upload; these files are generated from scratch, so they are theirs.
- Play it with the patterns in `rbx-audio` (`AudioPlayer.Asset` or a `Sound`), UI sounds on the client.
- Never put an asset id in code that you did not get from the user or from an upload result.

## Output

The files written, what each is for, the numbers from `info`, and the sentence that nobody has listened to them yet. Then `../rbx-write-code/references/anti-slop.md`.
