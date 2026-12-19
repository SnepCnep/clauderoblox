---
name: rbx-animation
description: Character and object animation in Roblox - Animator and AnimationTracks, Animation Graphs (blend trees, parameters, state machines), priorities and blending, animation events, replication, tweens for non-character motion. Use for "animatie werkt niet", "animations not replicating", "blend walk and run", "animation graph", "attack combo animations", "tween a door", "animation plays only for me".
---

# Animation

## Pick the tool

| Need | Use |
|---|---|
| Play clips on a character or rig | `Animator:LoadAnimation(animation)` -> `AnimationTrack` (never `Humanoid:LoadAnimation`, deprecated) |
| Blend several clips by a value (walk/run by speed, aim offset), layered actions, combos | An **Animation Graph**: authored visually in the Animation Graph Editor, published as an animation asset, loaded exactly like a clip |
| Move parts, UI or properties over time | `TweenService` (client-side for cosmetic motion) or constraints for physical motion |
| Procedural posing (look-at, foot placement) | `IKControl` |

Animation Graphs left beta in July 2026 and run in live games. A graph and a clip share the same asset type, so code does not care which one it loaded; drive a graph with `AnimationTrack:SetParameter(name, value)`. State machines inside graphs were still a Studio beta when this was written: check the status before relying on them. Guide: `https://create.roblox.com/docs/animation/graph-editor`.

## Rules

- **One Animator per rig**, under the Humanoid or AnimationController. Create it on the server (or in Studio) so tracks replicate; an Animator created only on a client stays local.
- **Who plays it**: the player's client plays animations on its own character and they replicate. The server plays animations on NPCs. A server script that plays an animation on a player's character adds latency for that player; send a remote and let their client play it, unless the place runs Server Authority.
- **Load once, play many**: load tracks when the character spawns and keep them in a table; do not call `LoadAnimation` on every swing. Characters respawn: reload on `CharacterAdded` and drop the old tracks.
- **Priorities decide who wins**: `Enum.AnimationPriority` Core < Idle < Movement < Action (plus Action2-4). A stuck pose is usually a looping lower-priority track or a higher one never stopped.
- **Timing comes from the animation**: use `GetMarkerReachedSignal("Hit")` for hit frames and footsteps, `Stopped`/`Ended` for cleanup, not `task.wait(0.35)` guesses. Gameplay results (damage) are still decided on the server.
- **Ownership**: an experience can only play animations owned by its creator (user or group) or by Roblox. "Works in Studio, not in the game" is usually this.
- **Parameters replicate**: with the default authority mode, graph parameters set through `SetParameter` replicate to other players; under Server Authority the server runs the whole graph (see `rbx-server-authority`, and do not cache tracks across simulation frames there).
- **Many rigs**: animation is not free. NPC crowds: fewer joints, lower update rates at distance, pause tracks for rigs nobody can see.

## Debug checklist

Animation does not play: asset ownership, no Animator, wrong rig type (R6 clip on R15), priority too low, track loaded on a destroyed character. Plays only for me: Animator was created on the client, or it was played from a LocalScript on a rig the client does not own. Jitter with another track: two tracks of the same priority fighting; set weights or priorities.

## Verify

Confirm unfamiliar members with `rbx_api.py verify AnimationTrack:SetParameter` (or the `rbx_api` tool). With the Studio MCP: playtest and `screen_capture` with video to see blending and timing. Then `../rbx-write-code/references/anti-slop.md`.
