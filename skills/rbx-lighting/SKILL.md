---
name: rbx-lighting
description: Lighting and atmosphere in Roblox - Lighting service settings, LightingStyle (Realistic or Soft), time of day, Atmosphere and Sky, post-processing effects, local lights and shadows, day-night cycles, mood per area, lighting performance on low-end devices. Use for "lighting", "make it look better", "sfeer", "day night cycle", "too dark on mobile", "horror atmosphere", "bloom", "shadows lag", "Future lighting".
---

# Lighting

## Current model

Lighting is configured with `Lighting.LightingStyle` (`Realistic` or `Soft`) and `Lighting.PrioritizeLightingQuality`, which replaced choosing a `Lighting.Technology` (now deprecated: older tutorials that say "set Technology to Future/ShadowMap/Voxel" are out of date). The engine picks the actual quality per device from those two and the player's graphics level. Roughly: Realistic is the old Future look, Soft with quality prioritised is the old ShadowMap look, Soft without is the old Voxel look. Properties and screenshots: `https://create.roblox.com/docs/environment/lighting`.

Consequence: **you do not control what a phone renders.** Design the look so it survives the low end: readable without shadows, without post-processing, with fewer local lights.

## Order of work

1. **Global first**: `ClockTime`, `Brightness`, `Ambient`/`OutdoorAmbient`, `EnvironmentDiffuseScale`/`EnvironmentSpecularScale`, `GlobalShadows`, `ShadowSoftness`, exposure. Get the scene readable with these alone.
2. **Sky and Atmosphere**: an `Atmosphere` (density, haze, colour, glare) gives depth and hides the far clip; a `Sky` sets the mood more than any light.
3. **Post-processing, lightly**: `ColorCorrectionEffect` for grade and contrast, `BloomEffect` for glow, `SunRaysEffect`, `DepthOfFieldEffect` for menus and cutscenes. One of each at most; strong bloom plus neon is the cliché.
4. **Local lights last**: `PointLight`, `SpotLight`, `SurfaceLight` where the eye should go. Few of them cast shadows.
5. **Materials**: lighting only looks as good as the surfaces. Consistent material palette, sensible `Reflectance`, MaterialVariants or SurfaceAppearance for hero assets.

## Mood per area and day-night

- Change lighting **on each client** (LocalScript), tweening Lighting properties and swapping effect instances when the player enters a zone. Lighting properties changed on the server replicate to everyone at once, which is right for a shared day-night clock and wrong for "it gets dark in my cave".
- Day-night: advance `ClockTime` on the server at a slow rate (or derive it from `workspace:GetServerTimeNow()` so all servers agree) and let clients smooth it. Keyframe ambient, atmosphere and colour grade against the time instead of only moving the sun.
- Interiors: put the mood in a zone preset (ambient down, exposure up, fog off) rather than hundreds of lights.

## Performance

- Shadow-casting local lights are the cost. Budget them: a handful in view. Turn `Shadows` off on fill lights and `CastShadow` off on small, thin or interior parts.
- Many overlapping light ranges on the same surfaces multiply the cost; shorten `Range`.
- Lights on moving parts and flickering lights update shadows constantly.
- Streaming and distance: do not light what is not visible; disable light fixtures far from the player on the client.
- Transparent and glass materials, big particle sheets and Highlights stack with lighting cost (`rbx-vfx`).

## Verify

Lighting cannot be judged from code. With the Studio MCP: `screen_capture` the key views at several times of day, and ask the user to check at graphics level 1-3 and on a phone, because Studio's own view is the high end. Report which views were looked at. Then `../rbx-write-code/references/anti-slop.md`.
