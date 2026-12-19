--!strict
local RunService = game:GetService("RunService")
local Simulation = {}

function Simulation.Initialize()
	RunService:BindToSimulation(function(dt: number)
		local now = os.clock()
		for _, ball in workspace.Balls:GetChildren() do
			if ball:GetAttribute("Dead") then
				ball:Destroy()
			end
			ball.Sound:Play()
		end
	end)
end

return Simulation
