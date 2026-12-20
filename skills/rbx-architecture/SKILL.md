---
name: rbx-architecture
description: Plan the structure of a Roblox game or a large feature - folders, services/controllers, module boundaries, remotes, data shape, build order. Use for "hoe zet ik mijn game op", "plan a tycoon/simulator/round-based game", "my code is a mess, how should I structure it", or before any feature that spans several systems.
---

# Architecture

Plan only as much structure as the game needs. A small obby doesn't need a framework; a simulator with trading does need clear ownership of data.

## Default layout

Roblox's own advice (`https://create.roblox.com/docs/scripting/locations`): one Server Script in ServerScriptService, one Client Script in ReplicatedStorage, everything else in ModuleScripts. Use the variant for the project's workflow (`rbx-tooling` sets either up):

**Studio Script Sync**: one sync directory per Studio folder, named after its Studio path.

```
ServerScriptService/Server/
  Main.server.luau        Script, RunContext Server: requires and starts the services
  Services/ShopService.luau ...
ReplicatedStorage/Client/
  Main.client.luau        Script, RunContext Client: runs once per player, starts the controllers
  Controllers/ShopController.luau ...
ReplicatedStorage/Shared/ types, config, pure helpers, Guard, Theme, Remotes.luau
ServerStorage/Modules/    server-only modules (scripts never run here)
```

- Remotes do not sync, so `Shared/Remotes.luau` lists the remote names; the server creates them at start-up in a `ReplicatedStorage.Remotes` folder of its own (not inside a synced folder) and the client waits for them.
- ScreenGuis do not sync: build UI in code (`rbx-make-gui`) or keep it in StarterGui outside the synced folders.
- A `.client.luau` in StarterPlayerScripts runs twice; use `.local.luau` (LocalScript) if a Starter container is really needed.

**Rojo**: the same files under `src/`, placed by the project file. With `"emitLegacyScripts": false`, `.server`/`.client` files become Server and Client Scripts, so the advice maps one to one:

```json
{
  "name": "my-game",
  "emitLegacyScripts": false,
  "tree": {
    "$className": "DataModel",
    "ServerScriptService": { "Server": { "$path": "src/server" } },
    "ReplicatedStorage": {
      "Client": { "$path": "src/client" },
      "Shared": { "$path": "src/shared" },
      "Remotes": { "$className": "Folder", "BuyItem": { "$className": "RemoteEvent" } }
    },
    "ServerStorage": { "Modules": { "$path": "src/serverStorage" } }
  }
}
```

- Remotes can live in the project file, as above, or in `.model.json` files: no start-up code needed.
- Projects on the default `emitLegacyScripts` (the plugin's template) keep client code as LocalScripts in StarterPlayerScripts; that is fine too. Do not switch an existing project's setting without asking: every `.client.luau` changes kind.

- **One entry point per side** that requires and starts modules in a known order. Avoid dozens of independent Scripts racing each other.
- **Services (server)** own state and rules: `DataService`, `ShopService`, `CombatService`, `RoundService`. **Controllers (client)** own input, UI and effects. A system = one service + one controller + its remotes + its shared types.
- **Data ownership**: exactly one module writes player data. Others ask it.
- **Communication**: services call each other directly (require) or through a few signals; client <-> server only through declared remotes (see `rbx-networking`).
- **Config as data**: items, levels, prices in shared/server config modules, frozen tables.
- Use an existing framework only if the project already has one or the user asks.

`rbx_lint.py` checks, for Script Sync and Rojo alike, that each script sits in a container where it runs once (rules RBX-L001 to L003).

## Restructuring an existing codebase

Start from facts: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_graph.py" .` shows require cycles (break them by extracting the shared part into a third module, or by passing a dependency in at start-up instead of requiring it), client or shared code that requires server modules (logic on the wrong side), modules nothing requires, and the modules everything depends on (change those last, with the most care).

## Engine modes that shape the architecture

Decide these early; switching later is a migration: **StreamingEnabled** (clients may not have instances: no global `WaitForChild` chains, tag-based set-up), **SignalBehavior Deferred** (handlers run later in the frame, not inline), **Server Authority** (gameplay in `BindToSimulation` modules shared by client and server; see `rbx-server-authority`).

## Output of a plan

1. Core loop in one sentence.
2. Systems table: name, server responsibility, client responsibility, remotes (name + payload + validation), data fields.
3. Data shape (typed) and DataStore strategy.
4. Build order in vertical slices - something playable after the first slice.
5. Risks: exploits (where does the client try to cheat?), performance hotspots, data migrations.

Keep the plan to one screen where possible. For big games, use the `rbx-architect` agent to produce it, then confirm with the user before building. If the user has a Whiteboard or Docs artifact preference, offer to put the plan there.

Check `../rbx-write-code/references/anti-slop.md` (fake generality is the architecture version of slop).
