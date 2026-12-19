--!strict
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ItemPrices = require(ReplicatedStorage.Shared.ItemPrices)
local store = DataStoreService:GetDataStore("PlayerData_v1")
local buyItem = ReplicatedStorage.Remotes.BuyItem :: RemoteEvent

local lastBuy: { [Player]: number } = {}
local BUY_COOLDOWN = 0.5

buyItem.OnServerEvent:Connect(function(player: Player, itemName: unknown)
	if typeof(itemName) ~= "string" or #itemName > 50 then
		return
	end
	local now = os.clock()
	if now - (lastBuy[player] or 0) < BUY_COOLDOWN then
		return
	end
	lastBuy[player] = now
	local price = ItemPrices[itemName]
	if not price then
		return
	end
	-- Coins live in session data; the save happens on leave and in BindToClose.
end)

local function save(player: Player)
	local ok, err = pcall(function()
		return store:UpdateAsync(tostring(player.UserId), function(old)
			return old
		end)
	end)
	if not ok then
		warn("save failed", player.UserId, err)
	end
end

Players.PlayerRemoving:Connect(function(player)
	save(player)
	lastBuy[player] = nil
end)

game:BindToClose(function()
	local threads = {}
	for _, p in Players:GetPlayers() do
		table.insert(threads, task.spawn(save, p))
	end
end)
