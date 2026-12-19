---
name: rbx-camera
description: Camera work in Roblox - custom cameras (top-down, isometric, side-scroller, over-the-shoulder, first person), cutscenes, camera shake, zoom and occlusion settings, 2D and orthographic projection, converting screen positions to world rays. Use for "camera", "top-down view", "isometric", "2D game", "side scroller", "cutscene", "camera shake", "first person lock", "click to select in the world", "orthografische camera".
---

# Camera

The camera is client-side: each player has their own `workspace.CurrentCamera`, and camera code lives in LocalScripts. The server never moves a player's camera directly.

## Start with settings, not scripts

Most needs are properties: `StarterPlayer` zoom distances and camera mode (first-person lock), occlusion mode (zoom in vs see through walls), `Humanoid.CameraOffset` for an over-the-shoulder shift, `Camera.FieldOfView`. Write a camera script only when settings cannot do it. Guide: `https://create.roblox.com/docs/workspace/camera`.

## A custom camera

1. Set `camera.CameraType = Enum.CameraType.Scriptable` so the default scripts stop writing to it. Set it back to `Custom` when you hand control back (after a cutscene).
2. Update `camera.CFrame` every frame with `RunService:BindToRenderStep(name, Enum.RenderPriority.Camera.Value + 1, fn)`, so it runs after the default camera step and before rendering. Unbind it when the mode ends.
3. Also set `camera.Focus` each frame while Scriptable: the engine uses it to decide what to render in detail (and what to stream).
4. Follow a target with smoothing that is frame-rate independent: blend by `1 - math.exp(-speed * dt)`, not by a fixed `0.1` per frame.
5. The character respawns: re-acquire the target on `CharacterAdded`. `workspace.CurrentCamera` itself can be replaced: listen to `workspace:GetPropertyChangedSignal("CurrentCamera")` in long-lived code.

Recipes are the same loop with a different offset: top-down (camera above, looking down), isometric (fixed yaw and pitch, far away, narrow field of view), side-scroller (fixed depth axis, follow X and Y only).

## 2D and orthographic

- `Camera.ProjectionType = Enum.ProjectionType.Orthographic` with `Camera.OrthographicSize` renders without perspective. **Check its release status before promising it in a live game**: it arrived as a Studio beta in October 2026 that published games could not use yet. Announcement: `https://devforum.roblox.com/t/studio-beta-build-2d-isometric-and-top-down-games-with-orthographic-camera/4966772`.
- Until it is live, the standing technique for a flat look is a narrow `FieldOfView` with the camera far away (it costs depth precision and some effects at extreme values).
- Pure 2D games can also live entirely in a ScreenGui (sprites as ImageLabels with `ImageRectOffset`/`ImageRectSize` on a sprite sheet); then the world camera does not matter, and physics is yours to write.

## Screen to world

- Clicking or tapping things in the world: `camera:ViewportPointToRay(x, y)` and a `workspace:Raycast` with reused `RaycastParams`. Do the raycast on the client for feedback; the server re-checks whatever the click is supposed to do.
- World position to screen (name tags, markers): `camera:WorldToViewportPoint(position)`; its second return value tells you whether the point is in front of the camera.
- Mind the top-bar inset when mixing viewport and screen coordinates.

## Cutscenes and shake

- Cutscene: switch to Scriptable, tween or spline `camera.CFrame` on the client, disable the relevant input context while it plays (`rbx-input`), always restore `CameraType` in a cleanup path that also runs if the player dies or leaves the area. Let players skip.
- Shake: add a small offset on top of the computed CFrame for that frame (never accumulate it), decay it over time, scale it down or disable it with a player setting. Motion sickness is real; keep it subtle on phones.

## Verify

Camera feel cannot be judged from code. With the Studio MCP: playtest, move, and `screen_capture` (video for motion). Say what was not checked: other aspect ratios, a phone, a gamepad right stick. Then `../rbx-write-code/references/anti-slop.md`.
