# Typed Luau that helps instead of hurts

The New Type Solver is the default. Types are worth it at module boundaries and for data shapes; they are noise when sprinkled on every local.

## Where to put types
- `--!strict` at the top of every new ModuleScript.
- Public functions: annotate parameters and return types. Locals: let inference work.
- Data that crosses a boundary (saved data, remote payloads, config tables): an `export type` in a shared `Types` module.
- Trust boundaries (remote arguments, DataStore results, `HttpService:JSONDecode`, attributes): type as `unknown` and refine with `typeof()` checks. Never annotate a remote parameter with the type you hope it has; the annotation is not a check.

## Patterns
```lua
export type Item = { id: string, amount: number }
export type PlayerData = {
	version: number,
	coins: number,
	inventory: { Item },
	settings: { [string]: boolean },
}

-- Tagged unions for state and results
export type Result<T> = { ok: true, value: T } | { ok: false, err: string }

-- Classes: one exported type from typeof(setmetatable(...))
local Door = {}
Door.__index = Door
export type Door = typeof(setmetatable({} :: { model: Model, isOpen: boolean }, Door))

function Door.new(model: Model): Door
	return setmetatable({ model = model, isOpen = false }, Door)
end

-- Instances: cast once where you fetch them
local buyItem = ReplicatedStorage.Remotes.BuyItem :: RemoteEvent
```
- Optional values: `T?`; refine with `if x then` or `assert(x, "why it must exist")`.
- Literal sets: `type Rarity = "Common" | "Rare" | "Epic"` and tables keyed by them `{ [Rarity]: number }`.
- Read-only config: `table.freeze` plus a typed table.
- Generics for containers (`Signal<T...>`, `Pool<T>`), not for one-off helpers.

## When the solver complains wrongly
1. Check it is not right: most "false" errors are a nil path or a wrong shape.
2. Add a narrower annotation at the declaration.
3. As a last resort cast one expression (`:: T`), with a comment saying why. `:: any` is the nuclear option; five of them in a file means the types are off, not the solver (`RBX-Q011`).
4. Do not downgrade a module to `--!nonstrict` to silence one error.

## Checking types outside Studio
`luau-lsp analyze` with Roblox definitions and a sourcemap (`rojo sourcemap -o sourcemap.json`). See the `rbx-tooling` skill. Without it, say that types were not machine-checked.
