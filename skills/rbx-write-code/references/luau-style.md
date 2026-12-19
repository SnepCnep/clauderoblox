# Luau style and patterns

Follow the project's existing style first. Where it has none, use this.

## File layout

```lua
--!strict
-- One line on what this module is for, only if the name doesn't say it.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(ReplicatedStorage.Shared.Types)

local MAX_STACK = 99

export type Item = {
	id: string,
	amount: number,
}

local Inventory = {}

function Inventory.add(player: Player, item: Item): boolean
	...
end

return Inventory
```

## Naming

- Services and modules: `PascalCase` locals matching the service/module name.
- Functions and locals: `camelCase`. Constants: `UPPER_SNAKE_CASE`. Types: `PascalCase`.
- Booleans read as questions: `isRunning`, `hasShield`.
- Remotes: verb + noun, `PurchaseItem`, `RequestRespawn`. Not `Event1`, `RemoteEvent`, `Fire`.

## Types at trust boundaries

```lua
remote.OnServerEvent:Connect(function(player: Player, slot: unknown, amount: unknown)
	if typeof(slot) ~= "number" or slot ~= slot or slot % 1 ~= 0 or slot < 1 or slot > MAX_SLOTS then
		return
	end
	if typeof(amount) ~= "number" or amount ~= amount or amount < 1 or amount > MAX_STACK then
		return
	end
	-- slot and amount are now refined to number, integers in range, not NaN
end)
```

`x ~= x` is true only for NaN. `math.huge` passes `> 0` checks: bound both sides.

## Lifetimes

- Per-player state: a table keyed by `Player`, cleared in `PlayerRemoving`.
- Per-object connections: put them in a Trove/Maid/Janitor (or a plain list) and clean up on `Destroying` / `AncestryChanged`.
- Use `:Once()` for one-shot connections.
- `task.delay(t, instance.Destroy, instance)` or `Debris:AddItem` for timed cleanup.

## Yielding

- `WaitForChild` on the client for replicated objects is fine. On the server, objects you created are there: index directly or use `FindFirstChild` + check.
- Pass a timeout to `WaitForChild` when absence is possible; handle `nil`.
- DataStore, HTTP, Marketplace, Teleport: `pcall` + retry with backoff + explicit failure path.

## Collections

- Generalized iteration: `for i, v in t do` (no `ipairs/pairs` needed, but keep the project's habit).
- `table.clear`, `table.clone`, `table.freeze` for config tables.
- `buffer` for packing high-frequency network data.

## Frameworks

Don't introduce Knit, Fusion, React-lua, Vide, ProfileStore, etc. unasked. If the project already uses one, use it the way the project does.
