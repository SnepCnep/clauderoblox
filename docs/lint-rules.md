# Lint rules

Generated with `python3 scripts/rbx_lint.py --list-rules` (65 rules). Findings are leads: Claude confirms each one in the code.

Groups: **S** security, **P** performance, **DS** DataStore, **D** deprecated APIs, **A** Server Authority simulation code, **Q** quality / AI slop.

| Rule | Severity | Problem | Fix |
|---|---|---|---|
| RBX-S001 | high | loadstring() runs arbitrary code; common in backdoors | Remove it. If you need data, use a ModuleScript or JSON via HttpService:JSONDecode. |
| RBX-S002 | high | require() by numeric asset id loads remote code (classic backdoor) | Vendor the module into the project (Wally/pesde or a copied ModuleScript) and require it by path. |
| RBX-S003 | high | getfenv/setfenv: used by obfuscated backdoors and disables Luau optimizations | Remove; pass dependencies explicitly. |
| RBX-S004 | high | Server remote handler without argument checks | Validate every client argument with typeof()/type() + range/NaN checks before use (see rbx-security). A type annotation is not a check. |
| RBX-S005 | medium | Server handler takes a client-supplied economy/combat value | Never accept price, damage, currency or reward amounts from the client. Look them up or compute them on the server. |
| RBX-S006 | high | Server calls InvokeClient: a client can yield the server thread forever or error it | Use RemoteEvents server->client. If you must, wrap in task.spawn + timeout and never trust the result. |
| RBX-S007 | high | Hard-coded secret or webhook URL | Move it to the Secrets Store (HttpService:GetSecret) and rotate the leaked value. |
| RBX-S008 | high | ProcessReceipt never returns NotProcessedYet (purchases can be lost or granted unsaved) | Return Enum.ProductPurchaseDecision.NotProcessedYet on every failure path; grant + save before PurchaseGranted. |
| RBX-S009 | medium | Granting from PromptGamePassPurchaseFinished alone | Treat the event as a hint; confirm with MarketplaceService:UserOwnsGamePassAsync on the server. |
| RBX-S010 | high | Client script references server-only storage (won't replicate; suggests client-authority design) (client/client-module only) | Move shared code to ReplicatedStorage; keep server logic on the server. |
| RBX-S011 | medium | Client changes leaderstats/currency values directly (client/client-module only) | Values set on the client never replicate. Ask the server via a validated remote. |
| RBX-S012 | medium | User-entered text shown to others without TextService filtering | Non-chat text (signs, pet names): TextService:FilterStringAsync + GetNonChatStringForBroadcastAsync on the server. Player-to-player chat must go through TextChatService instead. |
| RBX-S013 | low | HttpService request built from string concatenation (server/server-module/module only) | Check that no player-controlled value reaches the URL; URL-encode with HttpService:UrlEncode. |
| RBX-S014 | high | Player-written text relayed to other clients through a remote (custom chat) | Player-to-player text must go through TextChatService (age-based chat, filtering, reporting). Use TextChannel/TextChatCommand or system messages; keep remotes for non-chat data. |
| RBX-S015 | high | Server handler takes the acting player's identity from the client | Use the `player` argument Roblox passes first; it cannot be spoofed. Accept a userId only as a *target*, and then check the sender may act on it. |
| RBX-S016 | low | SetNetworkOwner(player): that client now controls this part's physics (server/server-module only) | Fine for the player's own vehicle/projectile if you validate the results; never for objects that decide outcomes. Consider Server Authority for competitive physics. |
| RBX-S017 | medium | TeleportService call inside a remote handler with a client-supplied place or server id | Look the destination up on the server (allow-list of place ids); never teleport to an id the client sent. |
| RBX-S018 | info | Remote handler is a function this file does not define (could not be checked) | Open the handler where it is defined and check its arguments by hand. |
| RBX-P001 | high | while-true loop without a yield (freezes the script / server) | Add task.wait() or, better, drive it by an event or RunService.Heartbeat. |
| RBX-P002 | medium | `while wait() do` loop (polling) | Replace polling with events (Changed/GetPropertyChangedSignal/CollectionService) or Heartbeat with dt. |
| RBX-P003 | medium | Expensive call inside a per-frame callback | Cache instances/services outside the callback; use CollectionService or a maintained list; pool instances. |
| RBX-P004 | high | RenderStepped/BindToRenderStep used in a server script (server/server-module only) | These only run on the client. Use RunService.Heartbeat on the server. |
| RBX-P005 | low | :Connect inside a loop (possible connection leak) | Store the connection and Disconnect it, or use a Trove/Maid/Janitor tied to the object's lifetime. |
| RBX-P006 | low | Touched handler without a debounce | Add a per-player/per-part debounce (table keyed by player with os.clock()), or use spatial queries. |
| RBX-P007 | medium | Instance.new with a parent argument (sets Parent before properties) | Create, set properties, then set .Parent last (replication + change-event cost). |
| RBX-P008 | low | :GetDescendants() on workspace/game (full tree walk) | Tag the instances you care about and use CollectionService:GetTagged / GetInstanceAddedSignal. |
| RBX-P009 | low | FireAllClients inside a per-frame callback or tight loop | Batch updates, send deltas, rate-limit, or use UnreliableRemoteEvent for cosmetic high-frequency data. |
| RBX-P010 | low | while-true loop that only yields with task.wait() (runs every frame forever) (server/server-module/module only) | Wait on an event, or use a real interval (task.wait(n)); per-frame work belongs in one Heartbeat connection. |
| RBX-P011 | medium | Per-player loop inside a per-frame callback that fires a remote to each player | Send one batched FireAllClients (or per-player deltas at 10-20 Hz), not a remote per player per frame. |
| RBX-DS001 | high | DataStore call not wrapped in pcall | Wrap every DataStore/MemoryStore call in pcall with retry + backoff; handle failure explicitly. |
| RBX-DS002 | medium | SetAsync on player data (last write wins, can overwrite newer data) | Use UpdateAsync with a session lock / version check, or a proven library (ProfileStore). |
| RBX-DS003 | high | Saves on PlayerRemoving but no game:BindToClose (data lost on shutdown) | Add game:BindToClose that saves all remaining players in parallel and waits for completion. |
| RBX-DS004 | medium | DataStore key built from player Name (names change) | Key by player.UserId. |
| RBX-DS005 | medium | DataStore write inside a Changed handler (saves on every value change) | Keep changes in a session table and save on leave, on an interval and in BindToClose. Writes count against the experience-wide budget. |
| RBX-DS006 | medium | DataStore write inside a loop without a yield between calls | Space writes out (task.wait / budget check) or batch into one key; bursts hit KeyThrottled / ExperienceThrottled errors. |
| RBX-D001 | low | Global wait() (throttled, deprecated) | task.wait() |
| RBX-D002 | low | Global spawn() (deprecated) | task.spawn() or task.defer() |
| RBX-D003 | low | Global delay() (deprecated) | task.delay() |
| RBX-D004 | low | Lower-case :connect / :disconnect / :wait | :Connect / :Disconnect / :Wait |
| RBX-D005 | low | :Remove() is deprecated | :Destroy() (or Parent = nil if you reuse it) |
| RBX-D006 | info | tick() is deprecated | os.clock() for durations, os.time()/DateTime for wall time |
| RBX-D007 | medium | Legacy BodyMover (BodyVelocity/BodyGyro/...) | Use constraints: LinearVelocity, AngularVelocity, AlignPosition, AlignOrientation, VectorForce. |
| RBX-D008 | low | Humanoid:LoadAnimation is deprecated | humanoid:FindFirstChildOfClass("Animator"):LoadAnimation(anim) |
| RBX-D009 | low | Global unpack / table.getn | table.unpack / #t |
| RBX-D010 | info | game.Workspace / game:GetService("Workspace") | use the `workspace` global |
| RBX-D011 | low | repeat-wait polling loop | Wait on the event that changes the condition (signal:Wait() or a Changed event) |
| RBX-D012 | low | SetPrimaryPartCFrame / GetPrimaryPartCFrame are deprecated | Model:PivotTo(cf) / Model:GetPivot() |
| RBX-D013 | medium | Legacy chat API (Chat service / ChatService speakers and command functions) | TextChatService: TextChannel.MessageReceived, TextChatCommand for commands, OnIncomingMessage for styling. |
| RBX-D014 | info | FilteringEnabled check (always true) | Remove the check. |
| RBX-D015 | low | Player:GetMouse() ignores touch and gamepad | Input Action System (InputAction/InputBinding) or UserInputService + a camera raycast. |
| RBX-A001 | medium | Unsynced clock inside BindToSimulation (tick/os.clock/os.time) | Use time(): it is synchronized and rolls back during resimulation. |
| RBX-A002 | medium | Destroy() or reparenting inside BindToSimulation | Record the intent in an attribute during simulation and destroy/reparent on the server in PostSimulation. |
| RBX-A003 | medium | Effects, remotes or legacy input inside BindToSimulation | Simulation code re-runs on rollback. Play sounds/particles from RenderStepped reading simulation state; read input through InputAction; fire remotes outside the bound function. |
| RBX-Q001 | low | Comment restates the code (AI-slop pattern) | Delete it, or replace it with the *why* (constraint, gotcha, link). |
| RBX-Q002 | medium | Placeholder / unfinished code | Finish the implementation or remove the stub; never ship placeholders. |
| RBX-Q003 | low | Emoji in code, comments or prints | Remove; keep logs plain and greppable. |
| RBX-Q004 | low | pcall result ignored (errors silently swallowed) | If ignoring is intended (e.g. task.cancel), add a why-comment; otherwise: local ok, err = pcall(...) and handle it. |
| RBX-Q005 | low | Chained FindFirstChild(...). (nil index if missing) | Store the result and check it, or use WaitForChild with a timeout where waiting is intended. |
| RBX-Q006 | low | Service fetched but never used | Remove the unused local. |
| RBX-Q007 | info | ModuleScript without --!strict (or --!nonstrict) header (module/server-module/client-module only) | Add --!strict to shared modules so the type solver catches mistakes. |
| RBX-Q008 | low | LocalPlayer used in a server script (server only) | There is no LocalPlayer on the server; use the player argument. |
| RBX-Q009 | info | Many print() calls left in server code (server/server-module only) | Remove debug prints or route them through a logger with levels. |
| RBX-Q010 | low | Same service fetched more than once in one file | Fetch each service once at the top of the file. |
| RBX-Q011 | info | Many `:: any` casts in a strict file (types switched off where they matter) | Type the value properly, or use `unknown` and refine with typeof() at the boundary. |
| RBX-Q012 | low | Empty error branch: `if not ok then end` / pcall failure not handled | Log with the error value, retry, or return a failure the caller handles. |

## Controlling the linter

- One finding: `-- rbx-lint: ignore RBX-S001` on the line or the line above. A whole file: `-- rbx-lint: ignore-file`.
- Project config `.rbxlint.json` in the project root (template in `templates/rbxlint.json`):
  `{ "disable": ["RBX-Q007", "D"], "severity": { "RBX-DS002": "low" }, "exclude": ["Packages/**"] }`
- Spec, story, benchmark and mock files (`*.spec.luau`, `*.story.luau`, `__tests__/`, `Mocks/` ...) skip the S, DS, P and A groups unless you pass `--include-tests`.
- The hook reports medium and high findings on the lines Claude just changed (compared with git HEAD), so legacy code in the same file does not come back on every edit. New or untracked files are checked in full.

## API checks (`rbx_api.py check`, and in the hook when the dump is cached)

| Id | Problem |
|---|---|
| API001 | `game:GetService("X")`: no such service |
| API002 | Unknown class in `Instance.new`, `IsA`, `FindFirstChildOfClass` ... |
| API003 | `Instance.new` on a class that cannot be created (services and abstract classes) |
| API004 | Method that does not exist on a service variable (`local X = game:GetService("X")`) |
| API005 | Enum or EnumItem that does not exist |
| API006 | Deprecated method on a service (not reported by the hook) |
| API007 | Member without Simulation Access used inside a `BindToSimulation` function (Server Authority) |

These come from the real Roblox API dump, so they are facts rather than leads. They only cover what can be proven from the text: a member on an arbitrary instance (`part:Foo()`) is not checked; use `rbx_api.py verify Class:Member` for those.
