# Hardening patterns

Adapt to the project's style and existing modules. These are shapes, not drop-in files.

## Shared validation helpers (ServerScriptService or ServerStorage)

```lua
--!strict
local Guard = {}

function Guard.int(x: unknown, min: number, max: number): number?
	if typeof(x) ~= "number" or x ~= x or x % 1 ~= 0 or x < min or x > max then
		return nil
	end
	return x
end

function Guard.num(x: unknown, min: number, max: number): number?
	if typeof(x) ~= "number" or x ~= x or x < min or x > max then
		return nil
	end
	return x
end

function Guard.str(x: unknown, maxLen: number): string?
	if typeof(x) ~= "string" or #x == 0 or #x > maxLen then
		return nil
	end
	return x
end

function Guard.key<T>(x: unknown, map: { [string]: T }): T?
	if typeof(x) ~= "string" then
		return nil
	end
	return map[x]
end

function Guard.vec3(x: unknown, maxMagnitude: number): Vector3?
	if typeof(x) ~= "Vector3" then
		return nil
	end
	if x.X ~= x.X or x.Y ~= x.Y or x.Z ~= x.Z or x.Magnitude > maxMagnitude then
		return nil
	end
	return x
end

function Guard.instanceIn(x: unknown, className: string, container: Instance): Instance?
	if typeof(x) ~= "Instance" or not x:IsA(className) or not x:IsDescendantOf(container) then
		return nil
	end
	return x
end

return Guard
```

## Per-player rate limit (token bucket)

```lua
local RateLimit = {}
RateLimit.__index = RateLimit

function RateLimit.new(perSecond: number, burst: number)
	return setmetatable({ rate = perSecond, burst = burst, buckets = {} :: { [Player]: { tokens: number, t: number } } }, RateLimit)
end

function RateLimit:allow(player: Player): boolean
	local now = os.clock()
	local b = self.buckets[player]
	if not b then
		b = { tokens = self.burst, t = now }
		self.buckets[player] = b
	end
	b.tokens = math.min(self.burst, b.tokens + (now - b.t) * self.rate)
	b.t = now
	if b.tokens < 1 then
		return false
	end
	b.tokens -= 1
	return true
end

function RateLimit:forget(player: Player)
	self.buckets[player] = nil
end

return RateLimit
```

Call `forget` from `PlayerRemoving`.

## Intent-only remote

```lua
-- Client sends only what it wants. Server owns every number.
purchase.OnServerEvent:Connect(function(player, itemId: unknown)
	if not buyLimit:allow(player) then return end
	local item = Guard.key(itemId, Items) -- Items lives on the server
	if not item then return end
	local profile = Profiles[player]
	if not profile or profile.Data.Coins < item.price then return end
	profile.Data.Coins -= item.price -- no yield between check and deduct
	table.insert(profile.Data.Inventory, item.id)
end)
```

## One request in flight per player

```lua
local busy: { [Player]: boolean } = {}
remote.OnServerInvoke = function(player, ...)
	if busy[player] then return nil end
	busy[player] = true
	local ok, result = pcall(handle, player, ...)
	busy[player] = nil
	return if ok then result else nil
end
```

## Hit validation (melee / projectiles)

Server re-checks: attacker alive, weapon equipped, cooldown elapsed, target is a character, distance between attacker and target within weapon range + lag allowance (scale with ping, cap it), optional raycast for line of sight. Damage comes from the weapon config on the server.

## Movement sanity (server)

Sample each character's position on Heartbeat at a low rate; compare distance over time to max speed × elapsed + tolerance. On violation: snap back to last valid position and count strikes; log; only act on repeated, clearly impossible movement. Account for teleports your own code performs (whitelist window after server teleports).
