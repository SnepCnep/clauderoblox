---
name: rbx-audio
description: Sound in Roblox - music, UI sounds, 3D positional audio, the modular Audio API (AudioPlayer, AudioEmitter, AudioListener, Wire, effects), legacy Sound objects, volume settings, voice. Use for "geluid", "background music", "3D sound", "sound plays for everyone / only for me", "AudioPlayer vs Sound", "footsteps", "volume slider".
---

# Audio

Roblox has two audio systems. Both work; do not mix them for the same sound.

| | Legacy `Sound` | Modular Audio API |
|---|---|---|
| Setup | One instance: file player, 3D emitter and output in one. Under a part = 3D, under SoundService or a GUI = 2D | Separate pieces connected with `Wire`s |
| Good for | Simple cases, existing projects | Routing, effects chains, several emitters for one source, treating voice like any other source, per-listener control |

Follow what the project already uses. For new, non-trivial audio prefer the modular API; read the current guide first: `https://create.roblox.com/docs/audio/objects`.

## Modular API in one picture

`AudioPlayer` (plays an asset) -> `Wire` -> `AudioEmitter` (a speaker in the world, parented to a part, attachment or model) ... the world ... `AudioListener` (a microphone, usually on the camera or character) -> `Wire` -> `AudioDeviceOutput` (the player's speakers).

- 2D sound (music, UI): wire the `AudioPlayer` straight to an `AudioDeviceOutput`; no emitter or listener.
- A `Wire` has `SourceInstance` and `TargetInstance`. Effects (`AudioFader`, `AudioReverb`, `AudioEqualizer` ...) sit between source and target.
- The asset goes in `AudioPlayer.Asset` (older posts say `AssetId`, which is deprecated).
- Nothing is audible without a listener wired to an output. Check whether the place creates the default listener or whether you must.
- One player can feed several emitters; one emitter can take several players.

## Rules (both systems)

- **Play cosmetic sound on the client.** UI clicks, footsteps, hit sounds and music belong in LocalScripts, triggered by a remote or an attribute change. A sound the server plays replicates to everyone and arrives late.
- **Preload what must be instant** (`ContentProvider:PreloadAsync` with a short list); let the rest stream.
- **Pool one-shot sounds**: reuse a few players/Sounds per effect instead of creating and destroying one per shot.
- **Mix with groups**: music, effects, UI and voice each on their own fader (`AudioFader`, or `SoundGroup` in the legacy system) and give players volume sliders that save with their settings.
- **3D sounds need sane distances**: set roll-off so the sound is silent before it is far away; hundreds of always-audible 3D sounds cost CPU.
- **Rights and moderation**: audio must be owned by, or shared with, the experience's creator; private audio from another account will not play. That is the usual cause of "works in Studio for me, silent in the game".
- **Voice** and text-to-speech have their own policies and eligibility: look up the current rules before building features on them.

## Verify

Confirm class and member names with `rbx_api.py lookup AudioPlayer` (the API is young and has changed). Playtest with the Studio MCP and listen; Claude cannot hear, so say that the mix was not verified and ask the user to check levels on a phone speaker and headphones. Then `../rbx-write-code/references/anti-slop.md`.

Need the sound files themselves? `rbx-make-sfx` synthesises UI, pickup, hit and retro-style effects as WAV files.
