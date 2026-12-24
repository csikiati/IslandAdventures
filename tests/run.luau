--!nonstrict
-- Clawfield test suite. Pure Luau, no test framework:
--   luau tests/run.luau        (or: lune run tests/run.luau)
-- Exits with an error when something fails.

local Util = require("../src/Util")
local Json = require("../src/Json")
local Elements = require("../src/Elements")
local World = require("../src/World")
local Worldgen = require("../src/Worldgen")
local Actions = require("../src/Actions")
local Senses = require("../src/Senses")
local Agents = require("../src/Agents")
local Api = require("../src/Api")
local Config = require("../src/Config")

local passed = 0
local failures = {}

local function test(name, fn)
	local ok, err = pcall(fn)
	if ok then
		passed += 1
		print("ok   " .. name)
	else
		failures[#failures + 1] = { name = name, err = err }
		print("FAIL " .. name .. "\n     " .. tostring(err))
	end
end

local function eq(actual, expected, message)
	if actual ~= expected then
		error((message or "value") .. ": expected " .. tostring(expected) .. ", got " .. tostring(actual), 2)
	end
end

local function truthy(value, message)
	if not value then error(message or "expected a truthy value", 2) end
end

local function falsy(value, message)
	if value then error(message or "expected a falsy value", 2) end
end

local function near(actual, expected, tolerance, message)
	if math.abs(actual - expected) > tolerance then
		error((message or "value") .. ": expected " .. tostring(expected) .. " +- " .. tostring(tolerance) .. ", got " .. tostring(actual), 2)
	end
end

-- A flat, controlled 24x24 meadow.
local function blankWorld(seed)
	local world = World.new({ seed = seed or 1, width = 24, height = 24, scenario = "test" })
	for _, cell in ipairs(world.cells) do
		cell.terrain = "grass"
		cell.structure = nil
		cell.items = {}
		cell.moisture = 0.5
		cell.snow = 0
		cell.growth = 0
		cell.fruit = 0
		cell.work = 0
		cell.polish = 0
		cell.trample = 0
		cell.age = 0
		cell.variant = nil
		cell.blueprint = nil
	end
	return world
end

local function cell(world, x, y)
	return world:cell(x, y)
end

--------------------------------------------------------------------------------
-- Registry and serialization
--------------------------------------------------------------------------------

test("element registry is internally consistent", function()
	local problems = Elements.validate()
	eq(#problems, 0, "registry problems: " .. table.concat(problems, "; "))
	eq(#Elements.startingIds, 12, "starting element count (the hollow joined on 18 Dec 2026)")
	for _, id in ipairs(Elements.startingIds) do
		truthy(Elements.get(id), "missing " .. id)
	end
end)

test("json round trips numbers, unicode and nesting", function()
	local value = {
		name = "Ada",
		text = 'quote " slash \\ newline \n tab \t unicode \u{263A}',
		int = 42,
		negative = -3.5,
		flag = true,
		list = { 1, 2, 3, "four" },
		nested = { a = { b = { c = "deep" } } },
		empty = Json.array({}),
		emptyObject = Json.object({}),
	}
	local text = Json.encode(value)
	local decoded, err = Json.decode(text)
	truthy(decoded, err)
	eq(decoded.name, "Ada")
	eq(decoded.text, value.text)
	eq(decoded.int, 42)
	eq(decoded.negative, -3.5)
	eq(decoded.flag, true)
	eq(#decoded.list, 4)
	eq(decoded.list[4], "four")
	eq(decoded.nested.a.b.c, "deep")
	eq(text:find("%[%]") ~= nil, true, "empty array encoded as []")
	eq(text:find("{}", 1, true) ~= nil, true, "empty object encoded as {}")
end)

test("json rejects malformed input", function()
	local value, err = Json.decode("{ nope }")
	eq(value, nil)
	truthy(err, "expected an error message")
end)

--------------------------------------------------------------------------------
-- World generation
--------------------------------------------------------------------------------

test("meadow generation fills the 100x100 board", function()
	local world = World.new({ seed = 7, scenario = "meadow" })
	Worldgen.generate(world, "meadow", 4)
	eq(#world.cells, 10000)
	local water, trees, rocks = 0, 0, 0
	for _, c in ipairs(world.cells) do
		if c.terrain == "water" then water += 1 end
		if c.structure == "tree" then trees += 1 end
		if c.structure == "rock" then rocks += 1 end
	end
	truthy(water > 100, "expected a lake")
	truthy(trees > 50, "expected a wood")
	truthy(rocks > 10, "expected boulders")
	eq(world:agentCount(), 4)
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		truthy(world:isFree(agent.x, agent.y) or world:agentAt(agent.x, agent.y) == agent, "agent spawned on a free cell")
		truthy(world:cell(agent.x, agent.y), "agent inside the board")
	end
end)

test("all scenarios generate without errors", function()
	for _, scenario in ipairs({ "meadow", "island", "village", "arena" }) do
		local world = World.new({ seed = 3, scenario = scenario })
		Worldgen.generate(world, scenario, 2)
		eq(world:agentCount(), 2, scenario .. " agents")
		truthy(world:cell(1, 1), scenario .. " cells")
	end
end)

--------------------------------------------------------------------------------
-- Movement and hands
--------------------------------------------------------------------------------

test("movement is blocked by water, boulders and agents", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	cell(world, 6, 5).terrain = "water"
	cell(world, 5, 6).structure = "rock"
	world:spawnAgent({ name = "B", x = 4, y = 5 })

	local result = world:command(agent.id, "move", { dir = "east" })
	falsy(result.ok)
	truthy(result.message:find("water"), "water message")
	result = world:command(agent.id, "move", { dir = "south" })
	falsy(result.ok)
	truthy(result.message:find("rock"), "rock message")
	result = world:command(agent.id, "move", { dir = "west" })
	falsy(result.ok)
	truthy(result.message:find("B"), "agent message")

	result = world:command(agent.id, "move", { dir = "north" })
	truthy(result.ok, result.message)
	eq(agent.x, 5)
	eq(agent.y, 4)
	eq(world:agentAt(5, 4).id, agent.id)
	eq(world:agentAt(5, 5), nil)
end)

test("walking over grass wears it to soil", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	world:command(agent.id, "move", { dir = "east" })
	world:command(agent.id, "move", { dir = "west" })
	world:command(agent.id, "move", { dir = "east" })
	world:command(agent.id, "move", { dir = "west" })
	world:command(agent.id, "move", { dir = "east" })
	eq(cell(world, 6, 5).terrain, "dirt", "trampled grass becomes dirt")
end)

test("movement actions are walk, run and stay", function()
	local names = {}
	for _, entry in ipairs(Actions.catalog()) do names[entry.name] = entry.cost end
	truthy(names.walk == 1, "walk costs 1")
	truthy(names.run == 2, "run costs 2")
	truthy(names.stay == 0, "stay costs 0")
	eq(names.move, nil, "move is an alias, not a separate action")
	eq(names.wait, nil, "wait is an alias of stay")
	eq(Actions.aliases.move, "walk")
	eq(Actions.aliases.walk, "walk")
	eq(Actions.aliases.sprint, "run")
	eq(Actions.aliases.wait, "stay")
	eq(Actions.aliases.stand, "stay")

	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })

	local walked = world:command(agent.id, "walk", { dir = "east" })
	truthy(walked.ok, walked.message)
	eq(walked.action, "walk")
	eq(walked.data.steps, 1)
	eq(agent.x, 6)
	eq(agent.y, 5)
	eq(agent.facing, "east")
	eq(agent.energy, 99)
	truthy(walked.message:find("walk", 1, true), "walk message")

	local moved = world:command(agent.id, "Move", { dir = "north" })
	truthy(moved.ok, moved.message)
	eq(moved.action, "walk", "Move is still accepted as an alias of walk")
	eq(agent.x, 6)
	eq(agent.y, 4)
	eq(agent.energy, 98)

	local ran = world:command(agent.id, "run", { dir = "west" })
	truthy(ran.ok, ran.message)
	eq(ran.action, "run")
	eq(ran.data.steps, 2)
	eq(agent.x, 4)
	eq(agent.y, 4)
	eq(agent.facing, "west")
	eq(agent.energy, 96, "running two cells costs 2 energy")
	truthy(ran.message:find("two cells", 1, true), "run message")

	local stayed = world:command(agent.id, "stay", { dir = "south" })
	truthy(stayed.ok, stayed.message)
	eq(stayed.action, "stay")
	eq(stayed.data.stayed, true)
	eq(agent.x, 4)
	eq(agent.y, 4)
	eq(agent.facing, "south", "stay can turn in place")
	eq(agent.energy, 96, "stay costs nothing")
	local waited = world:command(agent.id, "wait", {})
	truthy(waited.ok, waited.message)
	eq(waited.action, "stay", "wait is an alias of stay")
	eq(agent.x, 4)
	eq(agent.y, 4)

	-- A run stops after the first cell when the second is blocked.
	cell(world, 2, 4).structure = "rock"
	local energyBefore = agent.energy
	local short = world:command(agent.id, "run", { dir = "west" })
	truthy(short.ok, short.message)
	eq(short.data.steps, 1)
	eq(agent.x, 3)
	truthy(short.message:find("blocked", 1, true), "short run says why it stopped")
	eq(agent.energy, energyBefore - 2, "a short run still costs the full 2 energy")

	-- A blocked first cell refuses the whole run.
	cell(world, 2, 4).structure = nil
	cell(world, 2, 4).terrain = "water"
	energyBefore = agent.energy
	local refused = world:command(agent.id, "run", { dir = "west" })
	falsy(refused.ok)
	truthy(refused.message:find("water", 1, true), "run explains the obstacle")
	eq(agent.x, 3)
	eq(agent.energy, energyBefore, "a refused run costs nothing")

	-- Too tired: both walking and running refuse without moving.
	agent.energy = 1.5
	falsy(world:command(agent.id, "run", { dir = "east" }).ok, "run needs 2 energy")
	eq(agent.x, 3)
	agent.energy = 0.5
	local tired = world:command(agent.id, "walk", { dir = "east" })
	falsy(tired.ok)
	truthy(tired.message:find("tired", 1, true), "tired message")
	eq(agent.x, 3)
end)

test("running wears grass down faster and is louder than walking", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	local ran = world:command(agent.id, "run", { dir = "east" })
	truthy(ran.ok, ran.message)
	eq(agent.x, 7)
	eq(cell(world, 6, 5).trample, 0.5, "running adds 0.5 trample per cell")
	eq(cell(world, 7, 5).trample, 0.5)
	eq(world.events:last("move").loud, 0.6, "running is louder than walking")
	truthy(world:command(agent.id, "run", { dir = "west" }).ok)
	eq(agent.x, 5)
	eq(cell(world, 6, 5).terrain, "dirt", "two runs wear grass to soil")
	truthy(world:command(agent.id, "walk", { dir = "east" }).ok)
	eq(world.events:last("move").loud, 0.25, "walking is quiet")
end)

test("generated NPCs roam on their own", function()
	local world = World.new({ seed = 11, scenario = "meadow" })
	Worldgen.generate(world, "meadow", 3)
	eq(world:agentCount(), 3)
	local start = {}
	for _, id in ipairs(world.agentOrder) do
		local a = world.agents[id]
		truthy(a.wander, a.name .. " is a roaming NPC")
		truthy(a.roamIn >= 2 and a.roamIn <= 12, "roam timer starts within 2-12 ticks")
		start[id] = { x = a.x, y = a.y, actions = a.actions }
	end
	world:step(300)
	local movedAgents = 0
	for _, id in ipairs(world.agentOrder) do
		local a = world.agents[id]
		truthy(a.alive, a.name .. " survives roaming")
		truthy(a.energy > 0 and a.hydration > 0, a.name .. " keeps reserves")
		truthy(a.actions > start[id].actions, a.name .. " took actions")
		if a.x ~= start[id].x or a.y ~= start[id].y then movedAgents += 1 end
		truthy(a.x >= 1 and a.x <= world.width and a.y >= 1 and a.y <= world.height, "inside the board")
		truthy(world:agentAt(a.x, a.y) == a, "occupancy follows the agent")
	end
	truthy(movedAgents >= 2, "NPCs walk away from spawn, moved " .. movedAgents)
	local moves = 0
	for _, ev in ipairs(world.events.items) do
		if ev.kind == "move" and ev.agent and start[ev.agent] then moves += 1 end
	end
	truthy(moves > 0, "roaming NPCs emit move events")
end)

test("roaming is deterministic for the same seed", function()
	local function run()
		local world = World.new({ seed = 31, scenario = "meadow" })
		Worldgen.generate(world, "meadow", 3)
		world:step(250)
		return world:hash()
	end
	eq(run(), run())
end)

test("agents that join from outside stay where they are put", function()
	local world = blankWorld()
	local guest = world:spawnAgent({ name = "Guest", x = 5, y = 5 })
	falsy(guest.wander, "external agents have no autopilot")
	world:step(120)
	eq(guest.x, 5)
	eq(guest.y, 5)
	eq(guest.actions, 0, "an idle guest takes no actions")
	eq(Actions.roam(world, guest), nil, "roam does nothing without wander")
end)

test("roaming autopilot drinks, sleeps and waits on its timer", function()
	local world = blankWorld()
	local npc = world:spawnAgent({ name = "N", x = 5, y = 5, wander = true, roamIn = 0 })
	cell(world, 6, 5).terrain = "water"
	npc.hydration = 30
	local result = Actions.roam(world, npc)
	truthy(result and result.ok, "roam performed an action")
	eq(result.action, "drink", "a thirsty NPC next to water drinks")
	truthy(npc.hydration > 60, "drinking restores hydration")
	truthy(npc.roamIn >= 6 and npc.roamIn <= 16, "the NPC waits 6-16 ticks before acting again")
	local wait = npc.roamIn
	local actionsBefore = npc.actions
	for _ = 1, wait - 1 do world:step(1) end
	eq(npc.actions, actionsBefore, "the NPC is idle until its timer runs out")
	world:step(1)
	truthy(npc.actions > actionsBefore, "the NPC acts again when the timer expires")

	-- Too tired at night: it sleeps instead of wandering off.
	local sleepy = world:spawnAgent({ name = "S", x = 15, y = 15, wander = true, roamIn = 0 })
	sleepy.energy = 20
	world.env.phase = "night"
	local slept = Actions.roam(world, sleepy)
	truthy(slept and slept.ok, "sleepy NPC acted")
	eq(slept.action, "sleep", "a tired NPC sleeps at night")
	eq(sleepy.energy, 30, "sleep restores energy")
end)

test("take, drop and hand limit", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	cell(world, 5, 5).items = { "apple", "seed", "log" }

	truthy(world:command(agent.id, "take", { item = "apple" }).ok)
	truthy(world:command(agent.id, "take", { item = "seed" }).ok)
	falsy(world:command(agent.id, "take", { item = "log" }).ok, "third item exceeds hand limit")
	eq(#agent.hands, 2)
	eq(#cell(world, 5, 5).items, 1)

	truthy(world:command(agent.id, "drop", { item = "apple", dir = "east" }).ok)
	eq(#agent.hands, 1)
	eq(cell(world, 6, 5).items[1], "apple")
end)

--------------------------------------------------------------------------------
-- Transforms
--------------------------------------------------------------------------------

test("axe chops a tree into a stump and a log", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	Agents.handAdd(agent, "axe")
	local tree = cell(world, 5, 4)
	tree.structure = "tree"
	tree.growth = 1
	tree.fruit = 2

	local result = world:command(agent.id, "use", { item = "axe", dir = "north" })
	truthy(result.ok, result.message)
	eq(tree.structure, "tree", "first hit does not fell the tree")
	truthy(result.message:find("1/2"), "progress reported")
	result = world:command(agent.id, "use", { item = "axe", dir = "north" })
	truthy(result.ok, result.message)
	eq(tree.structure, "stump")
	truthy(#tree.items >= 1 or #agent.hands >= 1, "log dropped or held")
	eq(Agents.toolWearLeft(agent, "axe"), 18, "two axe uses consumed")
end)

test("chisel carves a boulder into a sculpture and a stone block", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	Agents.handAdd(agent, "chisel")
	local rock = cell(world, 6, 5)
	rock.structure = "rock"
	for i = 1, 3 do
		local result = world:command(agent.id, "use", { item = "chisel", dir = "east" })
		truthy(result.ok, result.message)
	end
	eq(rock.structure, "sculpture")
	truthy(#rock.items >= 1 or Agents.hasItem(agent, "stone"), "stone block produced")
	local polish = world:command(agent.id, "use", { item = "chisel", dir = "east" })
	truthy(polish.ok, polish.message)
	eq(rock.polish, 1)
end)

test("knife harvests a flower into a seed and cuts grass to soil", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	Agents.handAdd(agent, "knife")
	cell(world, 5, 4).structure = "flower"
	cell(world, 5, 4).growth = 1

	local result = world:command(agent.id, "use", { item = "knife", dir = "north" })
	truthy(result.ok, result.message)
	eq(cell(world, 5, 4).structure, nil)
	truthy(Agents.hasItem(agent, "seed"), "seed harvested")

	cell(world, 6, 5).terrain = "grass"
	local cut = world:command(agent.id, "use", { item = "knife", dir = "east" })
	truthy(cut.ok, cut.message)
	eq(cell(world, 6, 5).terrain, "dirt")
end)

test("planting a seed grows a sprout into a plant", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	Agents.handAdd(agent, "seed")
	local result = world:command(agent.id, "plant", { dir = "east" })
	truthy(result.ok, result.message)
	local target = cell(world, 6, 5)
	eq(target.structure, "sprout")
	truthy(target.variant == "tree" or target.variant == "flower")
	world.env.weather = "sunshine"
	world.env.weatherIntensity = 1
	world.env:refresh()
	for _ = 1, 1600 do
		world:step(1)
		if target.structure == "tree" or target.structure == "flower" then break end
	end
	truthy(target.structure == "tree" or target.structure == "flower", "plant matured, got " .. tostring(target.structure))
end)

test("eating an apple feeds you and leaves a seed", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	agent.energy = 50
	agent.hydration = 50
	Agents.handAdd(agent, "apple")
	local result = world:command(agent.id, "eat", { item = "apple" })
	truthy(result.ok, result.message)
	eq(agent.energy, 64.5)
	truthy(Agents.hasItem(agent, "seed"), "seed left after eating")
	eq(agent.lastMeal.flavor, "sweet")
	eq(#agent.hands, 1)
end)

test("drinking requires adjacent water", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	agent.hydration = 20
	falsy(world:command(agent.id, "drink", {}).ok, "no water nearby")
	cell(world, 5, 6).terrain = "water"
	local result = world:command(agent.id, "drink", {})
	truthy(result.ok, result.message)
	eq(agent.hydration, 60)
end)

--------------------------------------------------------------------------------
-- Multiplayer
--------------------------------------------------------------------------------

test("a house needs two agents and both materials", function()
	local world = blankWorld()
	local a = world:spawnAgent({ name = "Ada", x = 4, y = 5 })
	local b = world:spawnAgent({ name = "Bram", x = 6, y = 5 })
	Agents.handAdd(a, "log")
	Agents.handAdd(b, "stone")
	local site = cell(world, 5, 5)

	local first = world:command(a.id, "build", { dir = "east" })
	truthy(first.ok, first.message)
	eq(site.structure, "scaffold")
	eq(site.blueprint.helpers[a.id], true)
	eq(site.blueprint.wood, 1)
	eq(site.blueprint.stone, 0)

	local second = world:command(b.id, "build", { dir = "west" })
	truthy(second.ok, second.message)
	eq(site.structure, "house", "two helpers finish the house")
	eq(site.blueprint, nil)
	eq(#a.hands, 0)
	eq(#b.hands, 0)
end)

test("one agent cannot build a house alone", function()
	local world = blankWorld()
	local a = world:spawnAgent({ name = "Ada", x = 4, y = 5 })
	Agents.handAdd(a, "log")
	Agents.handAdd(a, "stone")
	local site = cell(world, 5, 5)
	local first = world:command(a.id, "build", { dir = "east" })
	truthy(first.ok, first.message)
	local second = world:command(a.id, "build", { dir = "east" })
	falsy(second.ok, "same agent cannot add the second material")
	eq(site.structure, "scaffold")
end)

test("lifting a boulder needs two agents", function()
	local world = blankWorld()
	local a = world:spawnAgent({ name = "Ada", x = 4, y = 5 })
	local b = world:spawnAgent({ name = "Bram", x = 5, y = 6 })
	local rock = cell(world, 5, 5)
	rock.structure = "rock"

	local first = world:command(a.id, "lift", { dir = "east" })
	truthy(first.ok, first.message)
	truthy(first.data.waiting, "waiting for a partner")
	eq(rock.structure, "rock")

	local second = world:command(b.id, "lift", { dir = "north" })
	truthy(second.ok, second.message)
	eq(cell(world, 6, 5).structure, "rock", "boulder moved east")
	eq(rock.structure, nil)
end)

test("giving transfers an item between adjacent agents", function()
	local world = blankWorld()
	local a = world:spawnAgent({ name = "Ada", x = 5, y = 5 })
	local b = world:spawnAgent({ name = "Bram", x = 5, y = 6 })
	Agents.handAdd(a, "apple")
	local result = world:command(a.id, "give", { to = "Bram", item = "apple" })
	truthy(result.ok, result.message)
	falsy(Agents.hasItem(a, "apple"))
	truthy(Agents.hasItem(b, "apple"))
end)

--------------------------------------------------------------------------------
-- Senses
--------------------------------------------------------------------------------

test("sight is blocked by opaque trees and shrinks at night", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	cell(world, 7, 5).structure = "tree"
	local day = Senses.sight(world, agent)
	eq(day.radius >= 7, true, "daylight radius")
	local seen = {}
	for _, entry in ipairs(day.cells) do seen[entry.x .. "," .. entry.y] = true end
	truthy(seen["6,5"], "cell before the tree is visible")
	falsy(seen["8,5"], "cell behind the tree is hidden")
	truthy(seen["7,5"], "the tree itself is visible")

	world.env.tick = 520
	world.env:refresh()
	local night = Senses.sight(world, agent)
	truthy(night.radius <= 3, "night radius is short, got " .. night.radius)
end)

test("a lit house extends sight at night", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	world.env.tick = 520
	world.env:refresh()
	local outside = Senses.sightRadius(world, agent)
	cell(world, 5, 5).structure = "house"
	local inside = Senses.sightRadius(world, agent)
	truthy(inside > outside, "house light helps: " .. inside .. " vs " .. outside)
end)

test("hearing carries downwind and fades upwind", function()
	local world = blankWorld()
	local listener = world:spawnAgent({ name = "A", x = 20, y = 10 })
	local speaker = world:spawnAgent({ name = "B", x = 1, y = 10 })
	world.env.windDir = "east"
	world.env.windStrength = 1
	world.env:refresh()
	local result = world:command(speaker.id, "speak", { text = "over here", volume = "shout" })
	truthy(result.ok, result.message)
	local sounds = Senses.hearing(world, listener).sounds
	local heard = false
	for _, sound in ipairs(sounds) do
		if sound.kind == "speak" then heard = true end
	end
	truthy(heard, "shout is heard downwind")

	world.env.windDir = "west"
	world.env:refresh()
	local quiet = Senses.hearing(world, listener).sounds
	local heardUpwind = false
	for _, sound in ipairs(quiet) do
		if sound.kind == "speak" then heardUpwind = true end
	end
	falsy(heardUpwind, "the same shout is lost upwind")
end)

test("whisper only reaches a neighbour", function()
	local world = blankWorld()
	world.env.weather = "clear"
	world.env.windStrength = 0
	world.env:refresh()
	local listener = world:spawnAgent({ name = "A", x = 5, y = 5 })
	local speaker = world:spawnAgent({ name = "B", x = 8, y = 5 }) -- 3 cells away: outside the clear radius of 2
	local faraway = world:spawnAgent({ name = "C", x = 15, y = 5 })
	world:command(speaker.id, "speak", { text = "psst", volume = "whisper" })
	local function speechOf(agent)
		for _, sound in ipairs(Senses.hearing(world, agent).sounds) do
			if sound.kind == "speak" then return sound end
		end
		return nil
	end
	local heard = speechOf(listener)
	truthy(heard, "whisper is faintly audible three cells away")
	eq(heard.clarity, "faint")
	eq(heard.text, "indistinct speech")
	falsy(speechOf(faraway), "whisper does not reach across the meadow")
end)

test("shelter raises comfort in rain, exposure lowers it", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	world.env.weather = "rain"
	world.env.weatherIntensity = 1
	world.env.temperature = 8
	world.env:refresh()
	agent.wetness = 1
	local exposed = Senses.comfort(world, agent).target
	cell(world, 5, 5).structure = "house"
	agent.wetness = 0
	local sheltered = Senses.comfort(world, agent).target
	truthy(sheltered > exposed + 20, "shelter is much better: " .. sheltered .. " vs " .. exposed)
end)

test("touch reports texture, temperature and sharpness", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	Agents.handAdd(agent, "knife")
	cell(world, 5, 4).structure = "rock"
	local touch = Senses.touch(world, agent)
	local north
	for _, entry in ipairs(touch.cells) do
		if entry.where == "north" then north = entry end
	end
	truthy(north, "north cell inspected")
	eq(north.structure, "rock")
	eq(north.structureTexture, "rough")
	local knife
	for _, entry in ipairs(touch.hands) do
		if entry.item == "knife" then knife = entry end
	end
	truthy(knife and knife.sharp, "knife is sharp")
end)

--------------------------------------------------------------------------------
-- Snapshot, determinism, theme, API
--------------------------------------------------------------------------------

test("snapshot restores exactly", function()
	local world = World.new({ seed = 11, scenario = "meadow" })
	Worldgen.generate(world, "meadow", 3)
	world:step(40)
	local hash = world:hash()
	local text = Json.encode(world:snapshot())
	local decoded, err = Json.decode(text)
	truthy(decoded, err)
	local restored = World.restore(decoded)
	eq(restored:hash(), hash, "restored state hash")
	restored:step(10)
	world:step(10)
	eq(restored:hash(), world:hash(), "both worlds stay in sync")
end)

test("same seed and commands produce the same world", function()
	local function run()
		local world = World.new({ seed = 21, scenario = "meadow" })
		Worldgen.generate(world, "meadow", 3)
		local a = world.agents[world.agentOrder[1]]
		world:command(a.id, "look", {})
		world:command(a.id, "move", { dir = "north" })
		world:command(a.id, "speak", { text = "hello", volume = "talk" })
		world:step(60)
		return world:hash()
	end
	eq(run(), run())
end)

test("colors can be customized and survive a snapshot", function()
	local world = blankWorld()
	truthy(world:setColor("tree", { fg = "#00ff00", bg = "#000000" }))
	local color = world.theme:get("tree")
	eq(color.fg[2], 255)
	local restored = World.restore(Json.decode(Json.encode(world:snapshot())))
	eq(restored.theme:get("tree").fg[2], 255)
	local ok = world:applyTheme({ palette = "paper" })
	truthy(ok, "palette switch")
end)

test("observation contains senses, actions and a local map", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "Ada", x = 5, y = 5 })
	cell(world, 6, 5).structure = "tree"
	cell(world, 5, 6).items = { "apple" }
	local obs = Api.observation(world, agent)
	eq(obs.you.name, "Ada")
	truthy(obs.sight.ascii:find("@", 1, true), "local map marks the agent")
	truthy(#obs.sight.cells > 0)
	truthy(#obs.actions > 0)
	local hasTake = false
	for _, entry in ipairs(obs.actions) do
		if entry.action == "take" and entry.item == "apple" then hasTake = true end
	end
	truthy(hasTake, "apple is offered as a take action")
	truthy(obs.comfort.factors[1].id == "base")
end)

test("available actions respect hands and tools", function()
	local world = blankWorld()
	local agent = world:spawnAgent({ name = "A", x = 5, y = 5 })
	cell(world, 5, 4).structure = "tree"
	local before = Actions.available(world, agent)
	local chop = false
	local hasStay, walkEast, runEast = false, false, false
	for _, entry in ipairs(before) do
		if entry.action == "use" and entry.item == "axe" then chop = true end
		if entry.action == "stay" then hasStay = true end
		if entry.action == "walk" and entry.dir == "east" then walkEast = true end
		if entry.action == "run" and entry.dir == "east" then runEast = true end
	end
	falsy(chop, "no axe, no chop action")
	truthy(hasStay, "stay is always offered")
	truthy(walkEast, "walking east is offered")
	truthy(runEast, "running east is offered")
	Agents.handAdd(agent, "axe")
	local after = Actions.available(world, agent)
	for _, entry in ipairs(after) do
		if entry.action == "use" and entry.item == "axe" then chop = true end
	end
	truthy(chop, "axe unlocks the chop action")
end)

test("weather changes over a long run", function()
	local world = World.new({ seed = 5, scenario = "meadow" })
	Worldgen.generate(world, "meadow", 0)
	local seen = {}
	for _ = 1, 3000 do
		world:step(1)
		seen[world.env.weather] = true
	end
	local count = 0
	for _ in pairs(seen) do count += 1 end
	truthy(count >= 2, "at least two weather kinds, got " .. count)
	truthy(world.tick > 3000)
end)

--------------------------------------------------------------------------------
-- HTTP protocol (host-agnostic router)
--------------------------------------------------------------------------------

local Server = require("../src/Server")

local function makeServer(opts)
	opts = opts or {}
	local world = opts.world or blankWorld(opts.seed)
	world.name = "testfield"
	if opts.spawn then
		for _, name in ipairs(opts.spawn) do
			world:spawnAgent({ name = name, x = 5, y = 5 })
		end
	end
	return Server.new(world, {
		operatorToken = "op-secret",
		savePath = "memory://save.json",
		tickInterval = 250,
		fs = opts.fs,
	})
end

local function call(server, method, path, opts)
	opts = opts or {}
	local route, queryString = string.match(path, "^([^?]+)%??(.*)$")
	local query = {}
	for key, value in string.gmatch(queryString or "", "([^&=]+)=([^&=]*)") do
		query[key] = value
	end
	for key, value in pairs(opts.query or {}) do query[key] = value end
	local response = server:handle({
		method = method,
		path = route,
		query = query,
		headers = opts.headers or {},
		body = opts.body ~= nil and (type(opts.body) == "string" and opts.body or Json.encode(opts.body)) or nil,
	})
	local decoded = nil
	if response.headers["Content-Type"]:match("json") then decoded = Json.decode(response.body) end
	return response, decoded
end

test("server: join, observe and input round trip", function()
	local server = makeServer()
	local res, body = call(server, "POST", "/join?name=Ada")
	eq(res.status, 200)
	eq(body.ok, true)
	truthy(body.session and #body.session > 8, "a session token is issued")
	eq(body.agent_id, "a1")
	eq(body.name, "Ada")
	local auth = { ["X-Session"] = body.session }

	local obs, seen = call(server, "GET", "/observe", { headers = auth })
	eq(obs.status, 200)
	eq(seen.you.name, "Ada")
	truthy(seen.sight and seen.hearing and seen.actions, "observation has senses and actions")
	truthy(#seen.actions > 0, "actions are listed")

	local startX, startY = body.x, body.y
	cell(server.world, startX + 1, startY).items = { "apple" }
	cell(server.world, startX + 1, startY).structure = nil
	local moved, result = call(server, "POST", "/input", {
		headers = auth,
		body = { type = "Move", data = { dir = "east" } },
	})
	eq(moved.status, 200)
	eq(result.ok, true)
	eq(result.action, "walk", "Move resolves to the walk action")
	eq(result.observation.you.x, startX + 1)

	local picked, got = call(server, "POST", "/input", { headers = auth, body = { type = "take", item = "apple" } })
	eq(picked.status, 200)
	eq(got.ok, true)
	eq(got.observation.you.hands[1].item, "apple")

	local ran, runResult = call(server, "POST", "/input", { headers = auth, body = { type = "run", data = { dir = "east" } } })
	eq(ran.status, 200)
	eq(runResult.ok, true, runResult.message)
	eq(runResult.action, "run")
	eq(runResult.observation.you.x, startX + 3, "run covers two cells in one action")
	eq(runResult.observation.you.y, startY)
	local stayed, stayResult = call(server, "POST", "/input", { headers = auth, body = { type = "stay", data = { dir = "north" } } })
	eq(stayed.status, 200)
	eq(stayResult.ok, true)
	eq(stayResult.action, "stay")
	eq(stayResult.observation.you.x, startX + 3, "stay does not move")
	eq(stayResult.observation.you.facing, "north", "stay can turn to face a direction")

	local bad, failure = call(server, "POST", "/input", { headers = auth, body = { type = "dance" } })
	eq(bad.status, 200)
	eq(failure.ok, false)
	truthy(failure.message:match("unknown action"), "bad actions explain themselves")

	local anon, denied = call(server, "GET", "/observe")
	eq(anon.status, 401)
	eq(denied.ok, false)

	local left = call(server, "POST", "/leave", { headers = auth })
	eq(left.status, 200)
	eq(server.world:agentCount(), 0)
	local gone = call(server, "GET", "/observe", { headers = auth })
	eq(gone.status, 401)
end)

test("server: rejects bad join requests and caps the population", function()
	local server = makeServer({ spawn = { "A", "B" } })
	server.maxAgents = 3
	local noname = call(server, "POST", "/join")
	eq(noname.status, 400)
	local joinedRes, joined = call(server, "POST", "/join", { body = { name = "Cleo" } })
	eq(joinedRes.status, 200)
	local full = call(server, "POST", "/join?name=Dane")
	eq(full.status, 403)
	server.maxAgents = 8
	local secondRes, second = call(server, "POST", "/join?name=Cleo")
	eq(secondRes.status, 200)
	truthy(second.name ~= "Cleo", "duplicate names are made unique: " .. tostring(second.name))
	local garbled = call(server, "POST", "/input", {
		headers = { ["X-Session"] = joined.session },
		body = "{not json",
	})
	eq(garbled.status, 400)
	local empty = call(server, "POST", "/input", {
		headers = { ["X-Session"] = joined.session },
		body = {},
	})
	eq(empty.status, 400)
end)

test("server: operator endpoints are protected", function()
	local server = makeServer({ spawn = { "Ada" } })
	for _, path in ipairs({ "/state", "/snapshot", "/render", "/map.svg", "/events", "/live/data", "/admin/tick" }) do
		local method = path:match("^/admin") and "POST" or "GET"
		local res = call(server, method, path)
		eq(res.status, 401, path .. " needs the operator token")
	end
	local wrong = call(server, "GET", "/state", { headers = { ["X-Operator"] = "nope" } })
	eq(wrong.status, 401)
	local viaHeader, headerBody = call(server, "GET", "/state", { headers = { ["X-Operator"] = "op-secret" } })
	eq(viaHeader.status, 200)
	eq(headerBody.agents[1], Agents.summary(server.world:agentByName("Ada")))
	local viaQuery, queryBody = call(server, "GET", "/state?token=op-secret")
	eq(viaQuery.status, 200)
	eq(queryBody.tick, server.world.tick)
	local viaSession, sessionBody = call(server, "GET", "/state", { headers = { ["X-Session"] = "op-secret" } })
	eq(viaSession.status, 200)
	eq(sessionBody.format, "clawfield/1")
end)

test("server: admin tick, pause, config and events", function()
	local server = makeServer({ spawn = { "Ada" } })
	local op = { ["X-Operator"] = "op-secret" }
	local ticked, tickBody = call(server, "POST", "/admin/tick", { headers = op, body = { n = 5 } })
	eq(ticked.status, 200)
	eq(tickBody.tick, server.world.tick)
	eq(tickBody.steps, 5)
	eq(server.world.tick, 185)
	eq(server.world.env.tick, server.world.tick)
	local pausedRes, paused = call(server, "POST", "/admin/pause", { headers = op })
	eq(pausedRes.status, 200)
	eq(paused.paused, true)
	local resumedRes, resumed = call(server, "POST", "/admin/resume", { headers = op, body = { tickInterval = 100 } })
	eq(resumedRes.status, 200)
	eq(resumed.paused, false)
	eq(resumed.tickInterval, 100)
	local clampedRes, clamped = call(server, "POST", "/admin/config", { headers = op, body = { tickInterval = 1 } })
	eq(clampedRes.status, 200)
	eq(clamped.tickInterval, 10)

	server.world:command("a1", "speak", { text = "hello", volume = "shout" })
	local eventsRes, events = call(server, "GET", "/events?kinds=speak", { headers = op })
	eq(eventsRes.status, 200)
	eq(events.count, 1)
	eq(events.events[1].text, "hello")
	local noneRes, none = call(server, "GET", "/events?kinds=weather", { headers = op })
	eq(noneRes.status, 200)
	eq(none.count, 0)
end)

test("server: theme customization via operator endpoints", function()
	local server = makeServer()
	local op = { ["X-Operator"] = "op-secret" }
	local before = server.world.theme:get("grass")
	local setRes, set = call(server, "POST", "/admin/setcolor", {
		headers = op,
		body = { element = "grass", color = { fg = "#ff0000", bg = "#0000ff" } },
	})
	eq(setRes.status, 200)
	eq(set.color.fg[1], 255)
	eq(set.color.bg[3], 255)
	local unknown = call(server, "POST", "/admin/setcolor", { headers = op, body = { element = "lava", color = "#ff0000" } })
	eq(unknown.status, 400)

	local paletteRes, palette = call(server, "POST", "/admin/theme", { headers = op, body = { palette = "dusk" } })
	eq(paletteRes.status, 200)
	eq(palette.theme.palette, "dusk")
	truthy(server.world.theme:get("grass").fg[2] ~= before.fg[2], "dusk changes the grass color")
	local badPalette = call(server, "POST", "/admin/theme", { headers = op, body = { palette = "neon" } })
	eq(badPalette.status, 400)

	local flatRes, flat = call(server, "POST", "/admin/theme", { headers = op, body = { colors = { water = "#123456" } } })
	eq(flatRes.status, 200)
	eq(flat.theme.overrides.water.fg, "#123456")
	eq(server.world.theme:get("water").bg ~= nil, true)
end)

test("server: render, svg and generated docs", function()
	local server = makeServer({ spawn = { "Ada" } })
	local op = { ["X-Operator"] = "op-secret" }
	local plain = call(server, "GET", "/render?color=none&width=16&height=8&legend=0&agents=0", { headers = op })
	eq(plain.status, 200)
	truthy(plain.headers["Content-Type"]:match("text/plain") ~= nil, "render is text")
	local ansi = call(server, "GET", "/render?color=true&width=12&height=6", { headers = op })
	truthy(ansi.body:find("\27%[", 1) ~= nil, "truecolor output contains ANSI escapes")
	truthy(ansi.body:find("Clawfield") ~= nil, "header is present")
	local bad = call(server, "GET", "/render?color=rainbow", { headers = op })
	eq(bad.status, 400)
	local focused = call(server, "GET", "/render?color=none&agent=Ada&width=12&height=8", { headers = op })
	eq(focused.status, 200)
	truthy(focused.body:find("Ada@", 1, true) ~= nil, "agent summary is listed")

	local svg = call(server, "GET", "/map.svg?cellSize=4", { headers = op })
	eq(svg.status, 200)
	eq(svg.headers["Content-Type"]:match("svg"), "svg")
	eq(svg.body:match("^<svg"), "<svg")
	truthy(svg.body:find("</svg>$") ~= nil, "svg is closed")

	local docs = call(server, "GET", "/api.md")
	eq(docs.status, 200)
	truthy(docs.body:find("Clawfield API", 1, true) ~= nil, "api.md has its title")
	truthy(docs.body:find("| `use` |", 1, true) ~= nil, "api.md lists actions")

	local healthRes, health = call(server, "GET", "/health")
	eq(healthRes.status, 200)
	eq(health.ok, true)
	local rootRes, root = call(server, "GET", "/")
	eq(rootRes.status, 200)
	truthy(#root.endpoints >= 5, "index lists endpoints")
	local missing = call(server, "GET", "/nowhere")
	eq(missing.status, 404)
	local wrongMethod = call(server, "GET", "/join")
	eq(wrongMethod.status, 405)
end)

test("web: live page is self-contained and has every hook the script needs", function()
	local Web = require("../src/Web")
	local page = Web.page()
	eq(page:sub(1, 15), "<!doctype html>", "page starts with a doctype")
	truthy(page:find("<style>", 1, true) ~= nil, "stylesheet is inlined")
	truthy(page:find("<script>", 1, true) ~= nil, "script is inlined")
	falsy(page:find("http://", 1, true) or page:find("https://", 1, true), "no external URLs (works offline)")
	falsy(page:find("@import", 1, true), "no CSS imports")
	falsy(page:find("src=%s*[\"']http", 1) ~= nil, "no remote scripts or images")
	local ids = {
		"livePill", "statusText", "worldLine", "chipTick", "chipTime", "chipWeather", "chipTemp", "chipWind", "chipLight",
		"mapWrap", "mapCanvas", "fxCanvas", "tooltip", "boardLoading", "authPanel", "authForm", "authError", "tokenInput",
		"toast", "selectionLine", "modeEmoji", "modeGlyph", "zoomOut", "zoomIn", "zoomFit", "zoomLabel",
		"btnPause", "btnStep1", "btnStep10", "btnStep60", "btnForget", "speedSelect", "weatherSelect", "paletteSelect",
		"clearPick", "agentsList", "agentCount", "inspector", "eventsList", "eventCount", "legend", "connState",
	}
	for _, id in ipairs(ids) do
		truthy(page:find('id="' .. id .. '"', 1, true) ~= nil, "page has #" .. id)
	end
	local script = Web.script()
	truthy(script:find("function drawBoard", 1, true) ~= nil, "board renderer is part of the script")
	truthy(script:find("function init", 1, true) ~= nil, "init runs on load")
	truthy(#page > #script, "CSS and markup are included alongside the script")
end)

test("web: live data payload is compact, complete and read-only", function()
	local Web = require("../src/Web")
	local Theme = require("../src/Theme")
	local server = makeServer({ spawn = { "Ada" } })
	local world = server.world

	local treeCell = cell(world, 3, 3)
	treeCell.structure = "tree"
	treeCell.growth = 1
	treeCell.fruit = 2
	treeCell.snow = 0.25
	treeCell.items = { "apple", "seed" }
	cell(world, 4, 4).terrain = "water"
	cell(world, 5, 5).terrain = "dirt"
	local frame = cell(world, 6, 6)
	frame.structure = "scaffold"
	frame.blueprint = { wood = 1, stone = 0, helpers = {} }
	world:command("a1", "speak", { text = "hello map", volume = "shout" })
	local before = world:hash()

	local data = Web.data(world, { paused = true, tickInterval = 250, maxAgents = 9 })
	eq(world:hash(), before, "building the payload does not mutate the world")

	local raw = Json.encode(data)
	local round = Json.decode(raw)
	truthy(round, "payload survives a JSON round trip")
	eq(round.ok, true)
	eq(round.name, "testfield")
	eq(round.width, 24)
	eq(round.height, 24)
	eq(round.paused, true)
	eq(round.tickInterval, 250)
	eq(round.maxAgents, 9)
	eq(#round.terrain, 24 * 24)
	eq(round.terrain:sub(world:index(1, 1), world:index(1, 1)), "g")
	eq(round.terrain:sub(world:index(4, 4), world:index(4, 4)), "w")
	eq(round.terrain:sub(world:index(5, 5), world:index(5, 5)), "d")

	local byIndex = {}
	for _, rec in ipairs(round.records) do byIndex[rec.i] = rec end
	local treeRec = byIndex[world:index(3, 3) - 1]
	truthy(treeRec, "the tree cell has a record")
	eq(treeRec.s, "tree")
	eq(treeRec.fruit, 2)
	eq(treeRec.snow, 0.25)
	eq(treeRec.items[1], "apple")
	eq(treeRec.items[2], "seed")
	local frameRec = byIndex[world:index(6, 6) - 1]
	eq(frameRec.s, "scaffold")
	eq(frameRec.blueprint, "house")
	falsy(byIndex[0], "plain grass cells are omitted")

	eq(#round.agents, 1)
	eq(round.agents[1].name, "Ada")
	eq(round.agents[1].alive, true)
	truthy(raw:find('"hands":[]', 1, true) ~= nil, "empty hands encode as [] not {}")

	eq(#round.order, #Elements.list + 1, "the elements and a burning cell (fire)")
	eq(round.order[#round.order], "fire")
	eq(round.order[1], "grass")
	eq(round.elements.grass.icon, "🌿")
	eq(round.elements.house.icon, "🏠")
	eq(round.elements.rock.name, Elements.name("rock"))
	truthy(type(round.elements.tree.layers) == "table" and #round.elements.tree.layers >= 1, "elements list their layers")
	truthy(#round.palettes >= 5, "palettes are listed")

	eq(round.theme.palette, "meadow")
	eq(round.theme.elements.grass.fg, Theme.hex(world.theme:get("grass").fg))
	eq(round.theme.elements.water.bg, Theme.hex(world.theme:get("water").bg))
	truthy(#round.theme.agents >= 4, "agent token colors are included")
	truthy(type(round.theme.ui.night) == "string", "ui colors are included")

	local last = round.events[#round.events]
	eq(last.kind, "speak")
	eq(last.text, "hello map")
	eq(last.agent, "a1")
	truthy(round.counts.terrain.grass > 0 and round.counts.structures.tree == 1, "counts are included")

	-- Every element has an icon so neither display mode can fall back to '?'.
	for _, id in ipairs(Elements.list) do
		truthy(Web.emoji[id] ~= nil, "emoji icon for " .. id)
		eq(round.elements[id].icon, Web.emoji[id])
	end
end)

test("server: live map routes, auth and content negotiation", function()
	local server = makeServer({ spawn = { "Ada" } })
	local op = { ["X-Operator"] = "op-secret" }

	local pageRes = call(server, "GET", "/live")
	eq(pageRes.status, 200)
	truthy(pageRes.headers["Content-Type"]:find("text/html", 1, true) ~= nil, "GET /live is HTML")
	truthy(pageRes.headers["Cache-Control"] == "no-store", "live page is not cached")
	truthy(pageRes.body:find('id="mapCanvas"', 1, true) ~= nil, "live page contains the board canvas")
	local wrongMethod = call(server, "POST", "/live")
	eq(wrongMethod.status, 405)

	local browserRoot = call(server, "GET", "/", { headers = { ["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" } })
	eq(browserRoot.status, 200)
	truthy(browserRoot.headers["Content-Type"]:find("text/html", 1, true) ~= nil, "browsers get the live map at /")
	eq(browserRoot.body, pageRes.body)
	local apiRoot = call(server, "GET", "/", { headers = { ["Accept"] = "application/json" } })
	eq(apiRoot.status, 200)
	truthy(apiRoot.headers["Content-Type"]:find("application/json", 1, true) ~= nil, "API clients still get JSON at /")
	local index = Json.decode(apiRoot.body)
	eq(index.ok, true)
	eq(index.live, "/live")
	truthy(#index.endpoints >= 7, "index lists the live endpoints")

	local unauth = call(server, "GET", "/live/data")
	eq(unauth.status, 401)
	local wrong = call(server, "GET", "/live/data", { headers = { ["X-Operator"] = "nope" } })
	eq(wrong.status, 401)

	local dataRes, data = call(server, "GET", "/live/data", { headers = op })
	eq(dataRes.status, 200)
	eq(data.ok, true)
	eq(data.width, 24)
	eq(#data.terrain, 24 * 24)
	eq(data.tickInterval, 250)
	eq(data.maxAgents, 16)
	eq(#data.agents, 1)
	eq(data.agents[1].name, "Ada")
	eq(data.paused, false)
	local viaQuery, queryData = call(server, "GET", "/live/data?token=op-secret")
	eq(viaQuery.status, 200)
	eq(queryData.tick, server.world.tick)
	call(server, "POST", "/admin/pause", { headers = op })
	call(server, "POST", "/admin/config", { headers = op, body = { tickInterval = 123, maxAgents = 5 } })
	local themed = call(server, "POST", "/admin/theme", { headers = op, body = { palette = "dusk" } })
	eq(themed.status, 200)
	local afterRes, after = call(server, "GET", "/live/data", { headers = op })
	eq(afterRes.status, 200)
	eq(after.paused, true, "payload reports the paused state")
	eq(after.tickInterval, 123, "payload reports the tick interval")
	eq(after.maxAgents, 5, "payload reports the agent cap")
	eq(after.theme.palette, "dusk", "payload reports the active palette")
	eq(after.tick, server.world.tick)
end)

test("server: snapshot, save, load and reset", function()
	local files = {}
	local fsBridge = {
		write = function(path, contents)
			files[path] = contents
			return true
		end,
		read = function(path)
			return files[path]
		end,
	}
	local server = makeServer({ spawn = { "Ada" }, fs = fsBridge })
	local op = { ["X-Operator"] = "op-secret" }
	call(server, "POST", "/join?name=Bram")
	call(server, "POST", "/admin/tick", { headers = op, body = { n = 3 } })
	local before = server.world:hash()

	local savedRes, saved = call(server, "POST", "/admin/save", { headers = op })
	eq(savedRes.status, 200)
	eq(saved.path, "memory://save.json")
	eq(saved.hash, before)
	truthy(files["memory://save.json"] ~= nil, "save wrote the file")

	local snapRes = call(server, "GET", "/snapshot", { headers = op })
	eq(snapRes.status, 200)
	local snap = Json.decode(snapRes.body)
	eq(snap.format, "clawfield/1")
	eq(Json.encode(snap), Json.encode(server.world:snapshot()))

	-- Advance, then load the saved copy back: the world is exactly restored.
	call(server, "POST", "/admin/tick", { headers = op, body = { n = 50 } })
	truthy(server.world:hash() ~= before, "ticking changes the world")
	local loadedRes, loaded = call(server, "POST", "/admin/load", { headers = op, body = { path = "memory://save.json" } })
	eq(loadedRes.status, 200)
	eq(loaded.hash, before)
	eq(server.world:hash(), before)
	eq(server.world:agentCount(), 2)

	local inlineRes, inline = call(server, "POST", "/admin/load", { headers = op, body = snap })
	eq(inlineRes.status, 200)
	eq(inline.hash, before)
	local bad = call(server, "POST", "/admin/load", { headers = op, body = { format = "other/9" } })
	eq(bad.status, 400)
	local unreadable = call(server, "POST", "/admin/load", { headers = op, body = { path = "memory://missing.json" } })
	eq(unreadable.status, 400)

	local resetRes, reset = call(server, "POST", "/admin/reset", {
		headers = op,
		body = { seed = 9, scenario = "village", agents = 2, tick = 200 },
	})
	eq(resetRes.status, 200)
	eq(reset.scenario, "village")
	eq(reset.agents, 2)
	eq(reset.seed, 9)
	eq(server.world:agentCount(), 2)
	eq(server.world.scenario, "village")
	local badScenario = call(server, "POST", "/admin/reset", { headers = op, body = { scenario = "moon" } })
	eq(badScenario.status, 400)

	local kickedRes, kicked = call(server, "POST", "/admin/kick", { headers = op, body = { name = "Ada" } })
	eq(kickedRes.status, 200)
	eq(kicked.agents, 1)
end)

test("server: weather can be forced by the operator", function()
	local server = makeServer({ spawn = { "Ada" } })
	local op = { ["X-Operator"] = "op-secret" }
	local rainRes, rain = call(server, "POST", "/admin/weather", {
		headers = op,
		body = { weather = "rain", intensity = 1, windDir = "west", windStrength = 0.8, tick = 300 },
	})
	eq(rainRes.status, 200)
	eq(rain.time.weather.kind, "rain")
	eq(rain.time.wind.dir, "west")
	eq(server.world.env.weather, "rain")
	eq(server.world.tick, 300)
	eq(server.world.env.tick, 300)
	local badWeather = call(server, "POST", "/admin/weather", { headers = op, body = { weather = "lava" } })
	eq(badWeather.status, 400)
	local badWind = call(server, "POST", "/admin/weather", { headers = op, body = { windDir = "sideways" } })
	eq(badWind.status, 400)
end)

test("config parser reads the TOML subset used by world.toml", function()
	local parsed, err = Config.parseToml([[
# comment
[server]
host = "127.0.0.1"
port = 4780
quiet = false
tick_ms = 500
[world]
seed = 3
scenario = 'island'
palette = "dusk"
tick = 180
[theme.colors]
water = "#59c7f0"
tree = { fg = "#2f8f4e", bg = "#1d3a1c" }
list = [1, 2, 3]
]])
	truthy(parsed, err)
	eq(parsed.server.host, "127.0.0.1")
	eq(parsed.server.port, 4780)
	eq(parsed.server.quiet, false)
	eq(parsed.server.tick_ms, 500)
	eq(parsed.world.seed, 3)
	eq(parsed.world.scenario, "island")
	eq(parsed.theme.colors.water, "#59c7f0")
	eq(parsed.theme.colors.tree.fg, "#2f8f4e")
	eq(parsed.theme.colors.tree.bg, "#1d3a1c")
	eq(parsed.theme.colors.list[3], 3)
	truthy(Config.validColor("#59c7f0"))
	truthy(Config.validColor({ fg = "#fff", bg = "#000000" }))
	falsy(Config.validColor("blue"))
	falsy(Config.validColor({ fg = "nope" }))
	local bad, problem = Config.parseToml("[server]\nport = \n")
	falsy(bad)
	truthy(type(problem) == "string" and problem:find("line 2", 1, true) ~= nil, "error names the line")
end)

test("starting clock tick drives the environment and the hash", function()
	local world = World.new({ seed = 5, tick = 300 })
	eq(world.tick, 300)
	eq(world.env.tick, 300)
	eq(world.env.phase, "day")
	world:step(1)
	eq(world.tick, 301)
	eq(world.env.tick, 301)
	local restored = World.restore(world:snapshot())
	eq(restored.tick, 301)
	eq(restored.env.tick, 301)
	eq(restored:hash(), world:hash())
end)


--------------------------------------------------------------------------------
-- The physical view (profile "physical"): quantities only, no words
--------------------------------------------------------------------------------

local Physical = require("../src/Physical")

local function lowerJson(value)
	return string.lower(Json.encode(value))
end

test("physical: an observation names nothing (elements, agents, events, feelings)", function()
	local world = World.new({ seed = 3, width = 100, height = 100, scenario = "meadow" })
	Worldgen.generate(world, "meadow", 3)
	local body = world:spawnAgent({ name = "Zephyr", x = 50, y = 50, profile = "physical" })
	-- make sure there is plenty around it, of every kind: a tree with apples, a rock, a house, loose items
	cell(world, 51, 49).structure, cell(world, 51, 49).fruit = "tree", 2
	cell(world, 49, 51).structure = "rock"
	cell(world, 52, 52).structure = "house"
	cell(world, 50, 51).items = { "seed", "axe", "log" }
	local npcs = 0
	for _, a in pairs(world.agents) do if a.id ~= body.id then npcs += 1 end end
	eq(npcs, 3, "three generated agents roam the meadow")
	eq(body.profile, "physical")
	-- give it a world full of things to sense: hands, a meal, speech and noise from others, weather
	world.env.rain, world.env.windStrength = 0.6, 0.7
	world:step(3)
	body.hands = { "apple", "knife" }
	world:command(body.id, "eat", { item = "apple" })
	for _, id in ipairs(world.agentOrder) do
		if id ~= body.id then world:command(id, "speak", { text = "bramble", volume = "shout" }) end
	end
	local obs = Api.observation(world, body)
	truthy(obs.sight and obs.hearing and obs.touch and obs.skin and obs.body, "every sense is there")
	falsy(obs.you or obs.comfort or obs.discomfort or obs.actions or obs.events or obs.time, "no words view")
	local things, loose, bodies = 0, 0, 0
	for _, c in ipairs(obs.sight.cells) do
		if c.thing then things += 1 end
		if c.loose then loose += 1 end
		if c.body then bodies += 1 end
	end
	truthy(things >= 3 and loose >= 1, "the view is full of things (" .. things .. " things, " .. loose .. " loose)")
	truthy(#obs.hearing.sounds > 0, "and of sounds")
	local text = lowerJson(obs)
	local banned = { "comfort", "hint", "message", "text", "status", "name", "bramble", "zephyr", "apple tree",
		"timber", "steel", "bark", "silky", "sunshine", "night", "season", "weather" }
	for _, id in ipairs(Elements.list) do
		banned[#banned + 1] = id
		banned[#banned + 1] = string.lower(Elements.get(id).name)
	end
	for _, other in pairs(world.agents) do banned[#banned + 1] = string.lower(other.name) end
	for _, word in ipairs(banned) do
		falsy(string.find(text, word, 1, true), "the physical view leaks the word '" .. word .. "'")
	end
end)

test("physical: positions are in the body's own frame", function()
	local world = blankWorld(2)
	local body = world:spawnAgent({ name = "B", x = 10, y = 10, facing = "north", profile = "physical" })
	cell(world, 10, 9).structure = "rock"          -- straight ahead (north)
	cell(world, 11, 10).items = { "seed" }          -- to the right (east)
	local sight = Physical.sight(world, body)
	local ahead, right
	for _, c in ipairs(sight.cells) do
		if c.thing and c.f == 1 and c.r == 0 then ahead = c end
		if c.loose and c.f == 0 and c.r == 1 then right = c end
	end
	truthy(ahead, "the rock is seen one cell ahead")
	eq(ahead.thing.way, true, "a rock blocks the way")
	truthy(right, "the seed is seen one cell to the right")
	body.facing = "east"                            -- turn: now the rock is to the left
	local turned
	for _, c in ipairs(Physical.sight(world, body).cells) do
		if c.thing and c.f == 0 and c.r == -1 then turned = c end
	end
	truthy(turned, "after turning east the rock is on the left")
end)

test("physical: health follows physical conditions only", function()
	local world = blankWorld(4)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	local words = world:spawnAgent({ name = "W", x = 15, y = 15 })
	for _, a in ipairs({ body, words }) do
		a.comfort, a.hydration, a.energy, a.health = 5, 80, 80, 50
	end
	Agents.passive(world, body)
	Agents.passive(world, words)
	truthy(body.health >= 50, "a low world-comfort does not hurt a physical body")
	truthy(words.health < 50, "it still hurts a words body, as before")
	body.hydration, body.health = 0, 50
	Agents.passive(world, body)
	truthy(body.health < 50, "thirst run dry hurts a physical body")
end)

test("physical: own voice is heard; others are heard from their side", function()
	local world = blankWorld(5)
	local body = world:spawnAgent({ name = "H", x = 10, y = 10, facing = "north", profile = "physical" })
	local other = world:spawnAgent({ name = "O", x = 13, y = 10 })
	world:command(body.id, "speak", { text = "ka", volume = "talk" })
	world:command(other.id, "speak", { text = "lo", volume = "talk" })
	local h = Physical.hearing(world, body)
	local own, theirs
	for _, s in ipairs(h.sounds) do
		if s.f == 0 and s.r == 0 then own = s elseif s.r > 0.9 then theirs = s end
	end
	truthy(own and own.level > 0, "it hears itself")
	truthy(theirs and theirs.level > 0 and theirs.level < own.level, "the other is heard to the right, more faintly")
	truthy(own.pitch ~= theirs.pitch or own.grain ~= theirs.grain, "different words sound different")
end)

test("server: a physical join gets quantities, and acts answer only ok", function()
	local server = makeServer()
	local bad = call(server, "POST", "/join?name=X&profile=poetic")
	eq(bad.status, 400, "an unknown profile is refused")
	local res, joined = call(server, "POST", "/join", { body = { name = "Elemer", profile = "physical" } })
	eq(res.status, 200)
	local auth = { ["X-Session"] = joined.session }
	local _, seen = call(server, "GET", "/observe", { headers = auth })
	truthy(seen.sight and seen.body and not seen.you, "the physical view is served")
	local _, acted = call(server, "POST", "/input", { headers = auth, body = { type = "walk", data = { dir = "north" } } })
	eq(type(acted.ok), "boolean")
	falsy(acted.message or acted.action or acted.data, "no message, no action name, no data")
	truthy(acted.observation and acted.observation.body.last, "the body feels whether its act worked")
	local snap = server.world:snapshot()
	local restored = World.restore(snap)
	eq(restored.agents[joined.agent_id].profile, "physical", "the profile survives a snapshot")
end)
test("server: a physical body acts in its own frame, quietly if it asks", function()
	local server = makeServer()
	local _, joined = call(server, "POST", "/join", { body = { name = "Elemer", profile = "physical" } })
	local auth = { ["X-Session"] = joined.session }
	local agent = server.world.agents[joined.agent_id]
	agent.facing = "east"
	eq(Physical.compass(agent, "ahead"), "east")
	eq(Physical.compass(agent, "right"), "south")
	eq(Physical.compass(agent, "behind-left"), "northwest")
	eq(Physical.compass(agent, "north"), nil, "a compass word is not a relative one")
	local x, y = agent.x, agent.y
	local _, acted = call(server, "POST", "/input", { headers = auth, body = { type = "turn", data = { dir = "right" }, quiet = true } })
	eq(agent.facing, "south", "turning right from east faces south")
	falsy(acted.observation, "a quiet act answers without the observation")
	eq(type(acted.ok), "boolean")
	eq(agent.x, x); eq(agent.y, y)
	local _, ticked = call(server, "POST", "/admin/tick", { headers = { ["X-Operator"] = "op-secret" }, body = { n = 1, hash = false } })
	truthy(ticked.ok and ticked.hash == nil, "a tick can leave the hash out")
end)
test("physical: a body suffers but does not die", function()
	local world = blankWorld(6)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	local words = world:spawnAgent({ name = "W", x = 15, y = 15 })
	for _, a in ipairs({ body, words }) do
		a.hydration = 0
		a.health = 2
	end
	for _ = 1, 200 do
		body.hydration = 0
		words.hydration = 0
		world:step(1)
	end
	eq(body.alive, true, "the physical body lives on")
	eq(body.health, Agents.PHYSICAL_FLOOR, "at the floor of its health")
	Agents.damage(world, body, 50, "test")
	eq(body.health, Agents.PHYSICAL_FLOOR, "a wound does not kill it either")
end)
test("physical: a body pays a tenth of the effort", function()
	local world = blankWorld(7)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	local words = world:spawnAgent({ name = "W", x = 15, y = 15 })
	for _, a in ipairs({ body, words }) do
		a.energy = 50
		truthy(world:command(a.id, "walk", { dir = "east" }).ok)
	end
	eq(words.energy, 49, "a step costs a body of words 1")
	eq(body.energy, 50 - Actions.PHYSICAL_EFFORT, "and a physical body a tenth of that")
	body.energy = 0.15
	truthy(world:command(body.id, "walk", { dir = "east" }).ok, "a tired physical body can still take a step")
end)
test("physics: fallen apples rot and loose seeds are lost", function()
	local world = blankWorld(8)
	local cell = world:cell(4, 4)
	cell.items = { "apple", "apple", "seed", "axe" }
	world:step(12000)
	eq(table.find(cell.items, "apple"), nil, "the apples have rotted")
	eq(table.find(cell.items, "seed"), nil, "the seed is gone")
	truthy(table.find(cell.items, "axe"), "an axe does not rot")
end)
test("map: the meadow is one piece of ground, and stays one", function()
	local function patches(w)
		local seen, n = {}, 0
		for y = 1, w.height do for x = 1, w.width do
			local k = (y - 1) * w.width + x
			if w:isGround(x, y) and not seen[k] then
				n += 1
				local q, h = { { x, y } }, 1
				seen[k] = true
				while h <= #q do
					local c = q[h]; h += 1
					for _, d in ipairs({ { 0, 1 }, { 1, 0 }, { 0, -1 }, { -1, 0 } }) do
						local nx, ny = c[1] + d[1], c[2] + d[2]
						local kk = (ny - 1) * w.width + nx
						if w:inside(nx, ny) and not seen[kk] and w:isGround(nx, ny) then seen[kk] = true; q[#q + 1] = { nx, ny } end
					end
				end
			end
		end end
		return n
	end
	for seed = 1, 3 do
		local w = World.new({ seed = seed })
		Worldgen.generate(w, "meadow", false)
		eq(patches(w), 1, "seed " .. seed .. ": no island cut off")
	end
	local w = World.new({ seed = 3 })
	Worldgen.generate(w, "meadow", false)
	w:step(3000)
	eq(patches(w), 1, "spreading water cut nothing off")
end)

test("map: a cell that joins two pieces is not closed; things never spill into water", function()
	local world = blankWorld(9)
	for y = 1, world.height do world:cell(5, y).terrain = "water" end
	world:cell(5, 5).terrain = "grass"                -- the one way across
	eq(world:keepsGroundWhole(5, 5), false, "closing the ford would cut the ground in two")
	eq(world:keepsGroundWhole(2, 2), true)
	local cell = world:cell(4, 3)
	cell.items = { "apple", "apple", "apple", "apple" }
	for _ = 1, 6 do world:dropItem(4, 3, "seed") end
	for y = 1, world.height do
		if y ~= 5 then eq(#world:cell(5, y).items, 0, "nothing lands in the water at row " .. y) end
	end
end)
test("living: springs, hollows, puddles, cover, eating within reach (18 Dec 2026)", function()
	local w = World.new({ seed = 2 })
	Worldgen.generate(w, "meadow", false)
	local springs, hollows = 0, 0
	for _, cell in ipairs(w.cells) do
		if cell.spring then springs += 1 end
		if cell.structure == "hollow" then hollows += 1 end
	end
	eq(springs, 60, "sixty springs")
	eq(hollows, 60, "sixty hollows")
	local back = World.restore(Json.decode(Json.encode(w:snapshot())))
	local kept = 0
	for _, cell in ipairs(back.cells) do if cell.spring then kept += 1 end end
	eq(kept, 60, "springs survive a snapshot")

	local world = blankWorld(10)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	body.hydration = 10
	falsy(world:command(body.id, "drink", {}).ok, "no water, dry ground: nothing to drink")
	-- (22 Dec 2026) a puddle stands only in a dip; soaked ground elsewhere is no water
	world.dips = {}
	world:cell(5, 5).moisture = 0.95
	falsy(world:command(body.id, "drink", {}).ok, "soaked ground is not a puddle")
	world.dips[world:index(5, 5)] = true
	truthy(world:command(body.id, "drink", {}).ok, "a puddle after rain")
	eq(body.hydration, 25)
	world.dips = { [world:index(6, 5)] = true }
	world:cell(6, 5).moisture = 0.95
	truthy(world:command(body.id, "drink", {}).ok, "a puddle beside the body")
	eq(Agents.cover(world, body), 0)
	world:cell(4, 4).structure = "tree"
	world:cell(6, 4).structure = "tree"
	eq(Agents.cover(world, body), 0.5, "among trees, half out of the rain")
	world:cell(5, 5).structure = "hollow"
	eq(Agents.cover(world, body), 1, "in a hollow, out of it")
	world:cell(5, 4).structure = "tree"
	world:cell(5, 4).fruit = 2
	body.energy = 50
	truthy(world:command(body.id, "eat", {}).ok, "an apple hanging beside the body, eaten in one act")
	eq(world:cell(5, 4).fruit, 1)
	Agents.handAdd(body, "stick")
	body.stomach = 0
	truthy(world:command(body.id, "eat", {}).ok, "a stick in hand does not stop it biting the apple beside it")
	eq(world:cell(5, 4).fruit, 0)
	falsy(world:command(body.id, "eat", {}).ok, "nothing within reach")
end)
test("fire: fed by sticks beside it, warms, lights, crackles, hurts; brands carry it (18 Dec 2026)", function()
	local Fire = require("../src/Fire")
	local Physical = require("../src/Physical")
	local world = blankWorld(11)
	world.env.weather = "sunshine"; world.env.rain = 0; world.env.snow = 0
	truthy(Fire.ignite(world, 10, 10, 50))
	world:cell(11, 10).items = { "stick" }
	world:step(1)
	truthy(world:cell(10, 10).fire > 100, "it took the stick lying beside it")
	eq(#world:cell(11, 10).items, 0)
	local body = world:spawnAgent({ name = "P", x = 10, y = 11, profile = "physical" })
	body.facing = "north"
	truthy(Fire.heatAt(world, 10, 11) >= 9, "warm beside it")
	eq(Fire.heatAt(world, 10, 14), 0, "not three cells away")
	truthy(world.env:lightAt(world, 10, 12) > 0.4, "it lights the dark around it")
	local obs = Physical.observation(world, body)
	local glow, crackle = false, false
	for _, c in ipairs(obs.sight.cells) do if c.glow then glow = true end end
	for _, s in ipairs(obs.hearing.sounds) do if s.pitch == 0.8 and s.grain == 0.6 then crackle = true end end
	truthy(glow, "seen as a glow"); truthy(crackle, "heard crackling")
	-- a body of words sees and hears it too, by name
	local talker = world:spawnAgent({ name = "W", x = 12, y = 10 })
	local seen = world:perceive(talker)
	local named, heard = false, false
	for _, c in ipairs(seen.sight.cells) do if c.fire then named = true end end
	for _, snd in ipairs(seen.hearing.sounds) do if snd.kind == "fire" then heard = true end end
	truthy(named, "the words view marks the burning cell"); truthy(heard, "and hears it crackle")
	-- a brand: taken from the fire ahead, laid down to the east
	truthy(world:command(body.id, "take", { dir = "north" }).ok, "a brand from the fire")
	truthy(table.find(body.hands, "brand"))
	truthy(world:command(body.id, "drop", { dir = "east" }).ok, "laid down, it starts a fire")
	truthy((world:cell(11, 11).fire or 0) > 0)
	-- standing in a fire hurts, but a physical body does not die
	body.health = 50
	world:cell(10, 11).fire = 200
	Fire.burning(world)[(11 - 1) * world.width + 10] = true
	world:step(3)
	truthy(body.health < 50, "it burns"); truthy(body.health >= 1)
	-- with no fuel a fire goes out; a brand in hand burns out
	local w2 = blankWorld(12)
	Fire.ignite(w2, 5, 5, 20)
	w2:step(30)
	eq(w2:cell(5, 5).fire, nil, "out of fuel, out")
	local b2 = w2:spawnAgent({ name = "Q", x = 8, y = 8, profile = "physical" })
	Agents.handAdd(b2, "brand"); b2.brandLeft = 5
	w2:step(10)
	eq(table.find(b2.hands, "brand"), nil, "the brand burned out")
end)
test("warmth a body makes: moving, company, a hollow to rest in (18 Dec 2026)", function()
	local world = blankWorld(13)
	local a = world:spawnAgent({ name = "A", x = 5, y = 5, profile = "physical" })
	eq(Agents.bodyHeat(world, a), 0)
	truthy(world:command(a.id, "run", { dir = "east" }).ok)
	truthy(Agents.bodyHeat(world, a) >= 2, "running warms")
	world:step(80)
	truthy(Agents.bodyHeat(world, a) < 0.2, "and it fades")
	local b = world:spawnAgent({ name = "B", x = a.x + 1, y = a.y, profile = "physical" })
	truthy(math.abs(Agents.bodyHeat(world, a) - 2.5) < 0.2, "a body beside it warms it")
	world:cell(b.x, b.y).structure = "hollow"
	truthy(world:command(b.id, "rest", {}).ok)
	truthy(Agents.bodyHeat(world, b) >= 6.4, "resting in a hollow, beside another body")
end)
test("a stomach of fixed size and a slow reserve (19 Dec 2026)", function()
	local world = blankWorld(14)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	local talker = world:spawnAgent({ name = "W", x = 9, y = 9 })
	body.stomach, body.reserve = 0, 0
	eq(Agents.hunger(body), 1, "an empty stomach and no reserve: hungry")
	for i = 1, 3 do body.hands = { "apple" }; truthy(world:command(body.id, "eat", {}).ok, "apple " .. i) end
	truthy(body.stomach > 1, "three apples fill it")
	body.hands = { "apple" }
	local r = world:command(body.id, "eat", {})
	falsy(r.ok, "a fourth is refused"); truthy(string.find(r.message or r.error or "", "too full"))
	talker.hands = { "apple" }
	truthy(world:command(talker.id, "eat", {}).ok, "a body of words has no such stomach")
	world:step(600)
	truthy(body.stomach < 0.6 and body.reserve > 0.15, "digested, half laid by")
	truthy(Agents.hunger(body) < 1 - body.stomach, "a reserve softens hunger")
	world:step(3000)
	eq(body.stomach, 0)
	truthy(body.reserve > 0 and body.reserve < 0.4, "and the reserve is slowly burned")
end)
test("an exhausted physical body can still walk, eat and drink (23 Dec 2026)", function()
	local world = blankWorld(12)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	local talker = world:spawnAgent({ name = "W", x = 9, y = 9 })
	body.energy, body.hydration, body.stomach, talker.energy = 0, 0, 0, 0
	world:cell(5, 4).terrain = "water"
	world:cell(4, 5).items = { "apple" }
	truthy(world:command(body.id, "drink", {}).ok, "a sip")
	truthy(world:command(body.id, "eat", {}).ok, "a bite")
	truthy(body.energy > 10 and body.hydration > 40, "and both do it good")
	body.energy = 0
	truthy(world:command(body.id, "walk", { dir = "south" }).ok, "a step")
	eq(body.energy, 0)
	falsy(world:command(body.id, "run", { dir = "south" }).ok, "but no running")
	falsy(world:command(talker.id, "walk", { dir = "south" }).ok, "the word bodies are as before")
end)

test("a dry mouth comes within half a day and any drink settles it (24 Dec 2026)", function()
	local world = blankWorld(12)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	eq(body.mouth, 0)
	for _ = 1, 150 do Agents.passive(world, body) end
	truthy(math.abs(body.mouth - 0.5) < 0.01, "half dry after a quarter of a day")
	for _ = 1, 200 do Agents.passive(world, body) end
	eq(body.mouth, 1, "and no drier than dry")
	truthy(body.hydration > 80, "while the body itself is well watered")
	eq(Agents.fromTable(Agents.toTable(body)).mouth, 1, "it is saved")
	world:cell(5, 4).terrain = "water"
	truthy(world:command(body.id, "drink", {}).ok)
	truthy(body.mouth < 0.01, "one drink settles it")
	falsy(world:command(body.id, "drink", {}).ok, "and it has drunk its fill")
	body.hydration = 50
	truthy(world:command(body.id, "drink", {}).ok, "unless it truly lacks water")
end)

test("a fruit tree within sight of anywhere in a meadow (23 Dec 2026)", function()
	local world = World.new({ seed = 1 })
	Worldgen.generate(world, "meadow", 0)
	eq(Worldgen.orchard(world), 0, "nothing left to plant after generation")
	local _, patches = nil, Worldgen.connect(world)
	eq(patches, 0, "and the ground is still whole")
end)

test("fruit carries water (22 Dec 2026)", function()
	local world = blankWorld(12)
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	body.stomach, body.hydration = 0.2, 50
	world:cell(5, 4).items = { "apple" }
	truthy(world:command(body.id, "eat", {}).ok)
	eq(body.hydration, 62, "an apple within reach")
end)

test("puddles can be seen and felt as water, and the observer's key tells the truth (22 Dec 2026)", function()
	local world = blankWorld(12)
	world.env.light = 1
	local body = world:spawnAgent({ name = "P", x = 5, y = 5, profile = "physical" })
	world.dips = { [world:index(7, 5)] = true, [world:index(6, 5)] = true }
	world:cell(7, 5).moisture = 1          -- a puddle two cells away
	world:cell(5, 7).moisture = 1          -- soaked, but no dip
	local function ground(dx, dy)
		for _, c in ipairs(Physical.sight(world, body).cells) do
			if math.abs(c.d - math.sqrt(dx * dx + dy * dy)) < 0.06 then
				local toBody = Physical.frame(body)
				local f, r = toBody(dx, dy)
				if c.f == f and c.r == r then return c.ground end
			end
		end
	end
	local function blue(c) return c[3] > c[2] and c[3] > 1.5 * c[1] end
	truthy(blue(ground(2, 0)), "the puddle looks like water")
	falsy(blue(ground(0, 2)), "soaked ground does not")
	local key = Actions.key(world, body)
	eq(key.water, nil, "nothing to drink within reach")
	eq(key.waterAt, 2, "water two cells away")
	eq(key.food, false)
	world:cell(6, 5).moisture = 1
	eq(Actions.key(world, body).water, "puddle")
	eq(Actions.key(world, body).drinks, false, "but it has had its fill (24 Dec 2026)")
	falsy(world:command(body.id, "drink", {}).ok)
	body.hydration = 60
	eq(Actions.key(world, body).drinks, true)
	truthy(world:command(body.id, "drink", {}).ok, "what the key says, the act finds")
	world:cell(5, 4).items = { "stick" }
	eq(Actions.key(world, body).food, false, "a stick is not food")
	world:cell(5, 4).items = { "apple" }
	eq(Actions.key(world, body).food, true)
	local a, b = World.new({ seed = 9 }), World.new({ seed = 9 })
	local n = 0
	for y = 1, 100 do for x = 1, 100 do
		eq(a:isDip(x, y), b:isDip(x, y))
		if a:isDip(x, y) then n += 1 end
	end end
	truthy(n > 300 and n < 500, "about one cell in twenty-five is a dip: " .. n)
end)

--------------------------------------------------------------------------------

print(string.format("\n%d passed, %d failed", passed, #failures))
if #failures > 0 then
	for _, failure in ipairs(failures) do
		print("  FAIL " .. failure.name .. ": " .. tostring(failure.err))
	end
	error("test suite failed", 0)
end
