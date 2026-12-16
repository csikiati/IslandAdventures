-- Smoke test: build a world, render it, take a snapshot and restore it.
local Json = require("../src/Json")
local World = require("../src/World")
local Worldgen = require("../src/Worldgen")
local Render = require("../src/Render")
local Api = require("../src/Api")

local world = World.new({ seed = 7, scenario = "meadow" })
Worldgen.generate(world, "meadow", 3)
print(Render.summary(world))
print(Render.plain(world, { width = 64, height = 18 }))

local agent = world.agents[world.agentOrder[1]]
local obs = Api.observation(world, agent)
print("sight radius", obs.sight.radius, "visible", #obs.sight.cells, "actions", #obs.actions)
print("first actions:")
for i = 1, math.min(6, #obs.actions) do
	local a = obs.actions[i]
	print(" ", a.action, a.dir or a.item or "", a.hint or "")
end

world:step(20)
local hash = world:hash()
print("hash after 20 ticks", hash)

local json = Json.encode(world:snapshot())
print("snapshot bytes", #json)
local decoded, err = Json.decode(json)
assert(decoded, err)
local restored = World.restore(decoded)
print("restored hash", restored:hash(), restored:hash() == hash and "OK" or "MISMATCH")
print(Render.header(restored))
