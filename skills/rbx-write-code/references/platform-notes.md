# Roblox platform notes (checked 19 December 2026)

Facts that changed recently and that older training data and tutorials get wrong. Each has its source: re-check the page when a decision depends on the detail, because these keep moving.

## Server Authority is released
- `Workspace.AuthorityMode = Enum.AuthorityMode.Server` turns on server-authoritative physics with client prediction and rollback. Setting it also sets `NextGenerationReplication`, `PlayerScriptsUseInputActionSystem`, `UseFixedSimulation`, `StreamingEnabled` and `SignalBehavior = Deferred`. It is opt-in per place.
- Gameplay logic goes in functions bound with `RunService:BindToSimulation()` in a module initialised on client and server; only members marked "Simulation Access" may be used there; use `time()` for time; input through the Input Action System.
- It stops cheats that depend on the client reporting its own position or state. It does not validate your remotes, economy or data.
- Source: https://create.roblox.com/docs/projects/server-authority (see the `rbx-server-authority` skill).

## DataStore limits are per experience
- Request limits are per experience per minute and shared between game servers and Open Cloud: reads and removes `300 + concurrent users x 40`, writes `300 + CU x 20`, lists `300 + CU x 2`. `UpdateAsync` uses read and write budget.
- Per key: 25 MB read and 4 MB write throughput per minute. Value limit 4,194,304 characters; key, store name and scope 50 characters.
- Total storage per experience: `500 MB + 1 MB x lifetime users`, latest versions only.
- New error names: `...ExperienceThrottled`, `...GameServerThrottled`, `KeyThrottled`, `DatastoreThrottled`.
- Usage is visible in Creator Hub (Data Stores Manager, observability dashboards).
- Source: https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits

## Chat must go through TextChatService
- All player-to-player text chat has to use `TextChatService`; it applies age-based chat groups, filtering and reporting. Custom chat that relays text through your own RemoteEvents is against the rules. Legacy chat is retired.
- Allowed outside it: preset phrases from a fixed list, and developer-written text players cannot edit.
- Helpers: `TextChatService:CanUserChatAsync`, `CanUsersDirectChatAsync`, `GetChatGroupsAsync`, `TextChannel:SetDirectChatRequester`.
- `TextService` filtering is still what you use for non-chat text (signs, pet names).
- Source: https://create.roblox.com/docs/chat/guidelines

## Input Action System
- `InputContext` > `InputAction` > `InputBinding` instances describe actions and their keyboard, gamepad and touch bindings; `InputAction.PreferredBinding` gives the binding for the current device (for button prompts). Required for Server Authority.
- Source: https://create.roblox.com/docs/input/input-action-system

## Remotes
- `UnreliableRemoteEvent`: payloads over about 900 bytes are dropped (docs figure; compression makes the exact size hard to predict).
- Client to server remote traffic is throttled at roughly 500 requests per second per client, shared across remotes of the same type. That is an engine ceiling, not a substitute for your own rate limits.
- Source: https://create.roblox.com/docs/reference/engine/classes/UnreliableRemoteEvent

## Luau
- The New Type Solver is generally available and configurable through Workspace scripting properties; the old solver stays available for now. Expect some false errors in `--!strict`; report or annotate rather than casting everything to `any`.
- Require-by-string (`require("./Module")`, `@self`) works in the engine.
- `const` bindings exist in the language docs; confirm they are enabled in Studio before using them in a project.
- Sources: https://devforum.roblox.com/t/general-release-luau's-new-type-solver/4084991 , https://luau.org/syntax

## Studio and tooling
- Studio has a built-in MCP server (Assistant > ... > Manage MCP Servers). Every tool call takes a `studio_id` from `list_roblox_studios`. A connected client can read and change any place the user can open. Source: https://create.roblox.com/docs/studio/mcp
- Studio Script Sync syncs folders of scripts to disk both ways (`name.server.luau`, `name.client.luau`, `name.local.luau`, `name.legacy.luau`, `name.plugin.luau`, `init.*.luau`). It is file sync only: no project file, sourcemap or non-script instances. Source: https://create.roblox.com/docs/scripting/sync
- Studio CLI can run a script and quit: `--task RunScript --runScriptFile <abs path> [--localPlaceFile <rbxl>] [--outputFile <log>] [--quitAfterExecution]`. Source: https://create.roblox.com/docs/studio/command-line-interface
- Rojo 7.7 added `rojo syncback` (place file -> project files). Rokit is the maintained toolchain manager; Aftman is archived.

## Animation and audio
- Animation Graphs are fully released (July 2026): a graph is an animation asset, loaded with `Animator:LoadAnimation` like a clip and driven with `AnimationTrack:SetParameter`. State machines in graphs were still a Studio beta in late 2026. Source: https://create.roblox.com/docs/animation/graph-editor
- The modular Audio API (`AudioPlayer`, `AudioEmitter`, `AudioListener`, `AudioDeviceOutput`, `Wire`) sits next to legacy `Sound`. The asset property is `AudioPlayer.Asset`; `AssetId` is deprecated in the API dump. Source: https://create.roblox.com/docs/audio/objects

## Camera, lighting and effects
- Lighting is set with `Lighting.LightingStyle` (`Realistic` or `Soft`) plus `Lighting.PrioritizeLightingQuality`; `Lighting.Technology` is deprecated in the API dump. The engine chooses the real quality per device. Source: https://create.roblox.com/docs/environment/lighting
- Orthographic camera (`Camera.ProjectionType`, `Camera.OrthographicSize`) exists in the API but was announced as a Studio-only beta on 30 October 2026; published games could not use it at that time. Check the announcement for its current status: https://devforum.roblox.com/t/studio-beta-build-2d-isometric-and-top-down-games-with-orthographic-camera/4966772
- Particle flipbooks: `ParticleEmitter.FlipbookLayout` with square power-of-two textures; size and frame-rate limits are on https://create.roblox.com/docs/effects/particle-emitters
- See the `rbx-camera`, `rbx-lighting` and `rbx-vfx` skills.

## Assets: audio, images, meshes, generation
- Audio uploads: one track in mp3, ogg, wav or flac, under 20 MB and 7 minutes, sample rate at most 48 kHz; uploads are moderated and counted against a monthly quota that is higher for ID-verified accounts. Source: https://create.roblox.com/docs/audio/assets
- Images: png, jpg, tga or bmp. The texture page names both 1024x1024 and 4096x4096 as the maximum in different sections, so read it before relying on anything above 1024: https://create.roblox.com/docs/art/modeling/texture-specifications
- Meshes: the 3D Importer takes fbx, gltf/glb and obj; a mesh may have 20,000 triangles and a mesh above that is simplified automatically; geometry must be closed (watertight). Sources: https://create.roblox.com/docs/art/modeling/specifications and https://create.roblox.com/docs/art/modeling/3d-importer
- Stud style: Creator Store packs under "stud" are blocky models with studs (eggs, chests, ores, shop stands, furniture, town buildings); with real parts the look is usually a stud Texture on parts, sometimes two textures layered. Sources: https://create.roblox.com/store/category/3d/props-and-decor?keyword=stud and https://devforum.roblox.com/t/trendy-stud-texture/4876870
- Stud surfaces: `BasePart.TopSurface` and the other five face properties still accept `Enum.SurfaceType.Studs` from scripts although the Studio tool is gone, and the pattern shows on Plastic parts only. Sources: https://devforum.roblox.com/t/deprecating-surface-tool-api/1222218 and https://devforum.roblox.com/t/changes-to-part-surfaces/334420
- Scale: a character is about 5 studs tall; store packs build doors 7-10 studs and storeys 11-15 studs tall.
- Vertex colours in an imported mesh are multiplied by the MeshPart's Color, so set Color to white to see them unchanged. Source: https://devforum.roblox.com/t/3050119
- In-game generation: `GenerationService:GenerateModelAsync` (beta, announced February 2026) replaces `GenerateMeshAsync`, which the documentation marks deprecated. Guide: https://create.roblox.com/docs/parts/model-generation
- Custom emoji: TextChatService does not show a game's own images inside chat messages, and since the October 2026 chat update message text is rendered by Roblox, not by game code. Use custom images for reactions, stickers and UI. Source: https://devforum.roblox.com/t/important-textchatservice-updates-how-to-test-and-what%E2%80%99s-next/4948433
- See the `rbx-make-sfx`, `rbx-make-emoji`, `rbx-make-3d` and `rbx-vfx` skills.

## Monetization and policy
- Paid random items (anything random bought with Robux or with currency bought with Robux, including luck boosts) need the odds shown before purchase and must respect `PolicyService:GetPolicyInfoForPlayerAsync()` (`ArePaidRandomItemsRestricted`, `IsPaidItemTradingAllowed`). Source: https://create.roblox.com/docs/production/monetization/paid-random-items
