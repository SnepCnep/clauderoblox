local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Players2 = game:GetService("Players")
local TeleportService = game:GetService("TeleportService")
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("x")
local send = ReplicatedStorage.Remotes.SendMessage
local give = ReplicatedStorage.Remotes.GiveCoins
local tp = ReplicatedStorage.Remotes.Teleport

send.OnServerEvent:Connect(function(player, message)
	if typeof(message) ~= "string" then
		return
	end
	send:FireAllClients(player.Name, message)
end)

give.OnServerEvent:Connect(function(player, userId, amount)
	if typeof(userId) ~= "number" then
		return
	end
end)

tp.OnServerEvent:Connect(function(player, placeId)
	if typeof(placeId) == "number" then
		TeleportService:TeleportAsync(placeId, { player })
	end
end)

Players.PlayerAdded:Connect(function(player)
	local coins = Instance.new("IntValue")
	coins.Changed:Connect(function(v)
		pcall(function()
			store:SetAsync(tostring(player.UserId), v)
		end)
	end)
end)

while true do
	Players2:GetPlayers()
	task.wait()
end
