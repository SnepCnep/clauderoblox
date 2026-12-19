local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local TweenService = game:GetService("TweenService")
local store = DataStoreService:GetDataStore("Coins")
local remote = game.ReplicatedStorage:WaitForChild("BuyItem")

local WEBHOOK = "https://discord.com/api/webhooks/123/abc"

-- This function handles buying items
remote.OnServerEvent:Connect(function(player, itemName, price)
	player.leaderstats.Coins.Value -= price
	store:SetAsync(player.Name, player.leaderstats.Coins.Value)
end)

Players.PlayerRemoving:Connect(function(player)
	store:SetAsync(player.UserId, player.leaderstats.Coins.Value)
end)

while true do
	for _, p in workspace:GetDescendants() do
		if p:IsA("Part") then p.Color = Color3.new(1, 0, 0) end
	end
end

local m = MarketplaceService
m.ProcessReceipt = function(info)
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

pcall(function() print("x") end)
local s = "loadstring( should not fire inside a string )"
-- loadstring( should not fire inside a comment either
spawn(function() wait(1) end)
local part = Instance.new("Part", workspace)
game:GetService("RunService").Heartbeat:Connect(function()
	local all = workspace:GetChildren()
end)
require(1234567890)
-- TODO: implement anti cheat
local bv = Instance.new("BodyVelocity")
