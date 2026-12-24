--!nonstrict
-- Clawfield :: actions.
--
-- Every deliberate change in the world goes through here. Actions validate,
-- cost energy, emit events (noise other agents can hear) and return a short
-- human readable result plus structured data.
--
-- Multiplayer is enforced by the world, not by convention:
--   * build  needs two different agents and one log + one stone
--   * lift   needs two different agents bracing the same boulder
--   * give   transfers an item between adjacent agents

local Util = require("./Util")
local Elements = require("./Elements")
local Fire = require("./Fire")
local Agents = require("./Agents")

local Actions = {}

local defs = {}
local aliases = {}
Actions.defs = defs
Actions.aliases = aliases

local function register(name, spec)
	spec.name = name
	spec.cost = spec.cost or 0
	defs[name] = spec
end

--------------------------------------------------------------------------------
-- Small helpers
--------------------------------------------------------------------------------

local function fail(message, data)
	return { ok = false, message = message, data = data }
end

local function succeed(message, data)
	return { ok = true, message = message, data = data }
end

local function arg(data, ...)
	for i = 1, select("#", ...) do
		local key = select(i, ...)
		local value = data[key]
		if value ~= nil and value ~= "" then return value end
	end
	return nil
end

local function resolveDir(data)
	if type(data) ~= "table" then return Util.dir(data) end
	return Util.dir(arg(data, "dir", "direction", "value", "to"))
end

local function facingDir(agent, data)
	return resolveDir(data) or agent.facing or "south"
end

-- Returns cell, where-description, dir
local function cellAt(world, agent, data)
	if type(data) == "table" and data.x and data.y then
		local x, y = tonumber(data.x), tonumber(data.y)
		if not x or not y then return nil, "nowhere" end
		return world:cell(x, y), string.format("at (%d,%d)", x, y)
	end
	local dir = resolveDir(data)
	if dir then
		local dx, dy = Util.delta(dir)
		return world:cell(agent.x + dx, agent.y + dy), "to the " .. dir, dir
	end
	return world:cell(agent.x, agent.y), "here", nil
end

-- A physical body (ELEMER's) acts every few ticks, not once every few minutes as a body of words does: it pays a
-- tenth of the effort for each act. Food, drink and rest give back what they give everyone.
Actions.PHYSICAL_EFFORT = 0.1
-- (22 Dec 2026) Fruit is mostly water. An apple gives this much (it was 5): with puddles only in dips, ELEMER's bodies
-- drank too little and lived thirsty for days (at 8, one of six still did). A body that eats its fill now gets most of its
-- water from fruit; without drinking it still dries out, slowly.
Actions.APPLE_WATER = 12

-- (22 Dec 2026) A sip empties a puddle by this much moisture; it fills again with the next rain (World:puddleAt).
Actions.SIP = 0.05

-- What Drink would find: open water in the chosen cell or beside the agent, else a puddle underfoot or beside it.
-- Returns the cell and "water" or "puddle", or nil. The one rule for the act and for the observer's key.
function Actions.waterInReach(world, agent)
	local puddle = nil
	for _, dir in ipairs({ "here", "north", "east", "south", "west" }) do
		local dx, dy = 0, 0
		if dir ~= "here" then dx, dy = Util.delta(dir) end
		local c = world:cell(agent.x + dx, agent.y + dy)
		if c and c.terrain == "water" then return c, "water", dir end
		if c and not puddle and world:puddleAt(agent.x + dx, agent.y + dy) then puddle = { c, dir } end
	end
	if puddle then return puddle[1], "puddle", puddle[2] end
	return nil
end

-- (23 Dec 2026) `basic`: what a physical body can always still do, however exhausted: a step, a bite, a sip. Without it
-- a body at zero energy could neither eat, drink nor walk to food, and since physical bodies never die, it stayed so
-- for days (ELEMER, grid_life12). It still cannot run, work or build.
local function spend(world, agent, cost, basic)
	if agent.profile == "physical" then
		cost *= Actions.PHYSICAL_EFFORT
		if basic and agent.energy < cost then
			agent.energy = 0
			return true
		end
	end
	if cost <= 0 then return true end
	if agent.energy < cost then return false end
	agent.energy = math.max(0, agent.energy - cost)
	return true
end

local function emit(world, agent, kind, opts)
	opts = opts or {}
	world:emit({
		kind = kind,
		x = opts.x or agent.x,
		y = opts.y or agent.y,
		agent = agent.id,
		loud = opts.loud or 0.3,
		text = opts.text,
		data = opts.data,
	})
end

local function addItem(world, agent, item)
	if Agents.handAdd(agent, item) then
		return "hand"
	end
	if world:dropItem(agent.x, agent.y, item) then
		return "ground"
	end
	return nil
end

local function holdingList(agent)
	if #agent.hands == 0 then return "nothing" end
	return table.concat(agent.hands, ", ")
end

local function withToolWear(world, agent, item, message)
	local intact = Agents.useTool(world, agent, item)
	if not intact then
		return message .. " The " .. Elements.name(item) .. " breaks in your hands."
	end
	return message
end

--------------------------------------------------------------------------------
-- Movement and posture
--------------------------------------------------------------------------------

-- Movement modes: walk (one cell, quiet), run (up to two cells, loud, wears
-- grass faster) and stay (hold position, optionally turning to face a way).

local function canStep(world, agent, x, y)
	local cell = world:cell(x, y)
	if not cell then return nil, "the edge of the world is there" end
	local terrain = Elements.get(cell.terrain)
	if not terrain or not terrain.walkable then
		return nil, "the " .. Elements.name(cell.terrain) .. " is too deep to cross"
	end
	if cell.structure and not Elements.get(cell.structure).walkable then
		return nil, "a " .. Elements.name(cell.structure) .. " blocks the way"
	end
	local other = world:agentAt(x, y)
	if other then
		return nil, other.name .. " is standing there"
	end
	return cell
end

local function stepOnto(world, agent, cell, x, y, trample)
	world:moveAgent(agent, x, y)
	if cell.terrain == "grass" then
		cell.trample = (cell.trample or 0) + trample
		if cell.trample >= 1 then
			cell.terrain = "dirt"
			cell.trample = 0
			emit(world, agent, "trample", { loud = 0.2, x = x, y = y, text = "the grass wears down to bare soil" })
		end
	end
end

register("walk", {
	cost = 1,
	description = "Walk one cell in a compass direction (8 directions). Quiet and steady.",
	params = { dir = "north" },
	run = function(world, agent, data)
		local dir = resolveDir(data)
		if not dir then
			return fail("walk needs a direction: north, northeast, east, southeast, south, southwest, west or northwest")
		end
		agent.facing = dir
		local dx, dy = Util.delta(dir)
		local x, y = agent.x + dx, agent.y + dy
		local cell, problem = canStep(world, agent, x, y)
		if not cell then
			return fail(problem)
		end
		if not spend(world, agent, 1, true) then
			return fail("you are too tired to walk; rest first")
		end
		stepOnto(world, agent, cell, x, y, 0.34)
		emit(world, agent, "move", { loud = 0.25, data = { mode = "walk", dir = dir } })
		return succeed("you walk " .. dir .. " to (" .. x .. "," .. y .. ")", { x = x, y = y, dir = dir, mode = "walk", steps = 1 })
	end,
})

register("run", {
	cost = 2,
	description = "Run up to two cells in a straight compass direction in one action. Louder than walking and wears grass down faster; stops after the first cell if the way beyond is blocked.",
	params = { dir = "north" },
	run = function(world, agent, data)
		local dir = resolveDir(data)
		if not dir then
			return fail("run needs a direction: north, northeast, east, southeast, south, southwest, west or northwest")
		end
		agent.facing = dir
		local dx, dy = Util.delta(dir)
		local first = world:cell(agent.x + dx, agent.y + dy)
		local cell, problem = nil, nil
		if first then
			cell, problem = canStep(world, agent, agent.x + dx, agent.y + dy)
		else
			problem = "the edge of the world is there"
		end
		if not cell then
			return fail(problem)
		end
		if not spend(world, agent, 2) then
			return fail("you are too tired to run; walk or rest first")
		end
		local x, y = agent.x + dx, agent.y + dy
		stepOnto(world, agent, cell, x, y, 0.5)
		local steps = 1
		local nx, ny = x + dx, y + dy
		local second = canStep(world, agent, nx, ny)
		if second then
			stepOnto(world, agent, second, nx, ny, 0.5)
			x, y = nx, ny
			steps = 2
		end
		emit(world, agent, "move", { loud = 0.6, data = { mode = "run", dir = dir, steps = steps } })
		local dest = "(" .. x .. "," .. y .. ")"
		if steps == 2 then
			return succeed("you run " .. dir .. " two cells to " .. dest, { x = x, y = y, dir = dir, mode = "run", steps = steps })
		end
		return succeed("you run " .. dir .. " to " .. dest .. ", but the way beyond is blocked", { x = x, y = y, dir = dir, mode = "run", steps = steps })
	end,
})

register("stay", {
	cost = 0,
	description = "Stay put in your current cell and let the world move. Optionally face a compass direction without leaving the cell.",
	params = { dir = "north" },
	run = function(world, agent, data)
		local dir = resolveDir(data)
		if dir then agent.facing = dir end
		local where = string.format("(%d,%d)", agent.x, agent.y)
		local message = "you stay put at " .. where
		if dir then message = message .. " facing " .. dir end
		return succeed(message, { x = agent.x, y = agent.y, stayed = true, facing = agent.facing })
	end,
})

register("turn", {
	cost = 0,
	description = "Face a compass direction without moving.",
	params = { dir = "east" },
	run = function(world, agent, data)
		local dir = resolveDir(data)
		if not dir then return fail("turn needs a direction") end
		agent.facing = dir
		return succeed("you face " .. dir, { facing = dir })
	end,
})

--------------------------------------------------------------------------------
-- Senses (thin wrappers so one protocol covers everything)
--------------------------------------------------------------------------------

register("look", {
	cost = 0,
	description = "Look around. Returns visible cells and a local ASCII map.",
	run = function(world, agent, data)
		local dir = resolveDir(data)
		if dir then agent.facing = dir end
		local sight = world:look(agent)
		return succeed("you look around (" .. sight.radius .. " cells of clear sight)", { sight = sight })
	end,
})

register("listen", {
	cost = 0,
	description = "Listen. Returns recent sounds, shaped by wind and weather.",
	run = function(world, agent)
		local hearing = world:listen(agent)
		return succeed("you listen (" .. #hearing.sounds .. " sounds)", { hearing = hearing })
	end,
})

register("feel", {
	cost = 0,
	description = "Touch the ground around you and whatever you hold.",
	run = function(world, agent)
		local touch = world:feel(agent)
		return succeed("you feel your surroundings", { touch = touch })
	end,
})

--------------------------------------------------------------------------------
-- Hands
--------------------------------------------------------------------------------

register("take", {
	cost = 0.5,
	description = "Pick up an item from your cell or an adjacent cell; can also pick a flower or an apple from a tree.",
	params = { item = "apple", dir = "east" },
	run = function(world, agent, data)
		local cell, where = cellAt(world, agent, data)
		if not cell then return fail("there is nothing " .. where) end
		local wanted = arg(data, "item", "what", "value")

		-- (18 Dec 2026) from a fire, a burning brand
		if (cell.fire or 0) >= Fire.BRAND_FUEL and (not wanted or wanted == "brand") then
			if not Agents.handAdd(agent, "brand") then
				return fail("your hands are full (" .. holdingList(agent) .. ")")
			end
			cell.fire -= Fire.BRAND_FUEL
			agent.brandLeft = Fire.BRAND_TICKS
			emit(world, agent, "take", { loud = 0.2, text = "takes a burning brand from the fire" })
			return succeed("you take a burning brand from the fire", { item = "brand" })
		end

		if wanted then
			for i, item in ipairs(cell.items) do
				if item == wanted then
					if not Agents.handAdd(agent, item) then
						return fail("your hands are full (" .. holdingList(agent) .. ")")
					end
					table.remove(cell.items, i)
					emit(world, agent, "take", { loud = 0.15, text = "picks up " .. Elements.name(item) })
					return succeed("you take the " .. Elements.name(item), { item = item })
				end
			end
		end

		if #cell.items > 0 and not wanted then
			local item = cell.items[1]
			if not Agents.handAdd(agent, item) then
				return fail("your hands are full (" .. holdingList(agent) .. ")")
			end
			table.remove(cell.items, 1)
			emit(world, agent, "take", { loud = 0.15, text = "picks up " .. Elements.name(item) })
			return succeed("you take the " .. Elements.name(item), { item = item })
		end

		if cell.structure == "tree" and (cell.fruit or 0) > 0 then
			if not Agents.handAdd(agent, "apple") then
				return fail("your hands are full (" .. holdingList(agent) .. ")")
			end
			cell.fruit -= 1
			emit(world, agent, "take", { loud = 0.2, text = "picks an apple" })
			return succeed("you pick a ripe apple from the tree", { item = "apple" })
		end

		if cell.structure and Elements.hasLayer(cell.structure, "item") then
			local item = cell.structure
			if wanted and wanted ~= item then
				return fail("there is no " .. wanted .. " " .. where)
			end
			if not Agents.handAdd(agent, item) then
				return fail("your hands are full (" .. holdingList(agent) .. ")")
			end
			cell.structure = nil
			cell.growth = 0
			emit(world, agent, "take", { loud = 0.15, text = "picks a " .. Elements.name(item) })
			return succeed("you pick the " .. Elements.name(item), { item = item })
		end

		if wanted then
			return fail("there is no " .. wanted .. " " .. where)
		end
		return fail("there is nothing to take " .. where)
	end,
})

register("drop", {
	cost = 0,
	description = "Put an item down in your cell or an adjacent cell.",
	params = { item = "log", dir = "south" },
	run = function(world, agent, data)
		local wanted = arg(data, "item", "what", "value")
		local item = wanted or agent.hands[1]
		if not item then return fail("you are not holding anything") end
		if not Agents.hasItem(agent, item) then
			return fail("you are not holding a " .. Elements.name(item) .. " (" .. holdingList(agent) .. ")")
		end
		if item == "brand" then
			-- a brand laid on open ground (ahead, unless a direction is given) starts a fire there
			local dir = arg(data, "dir", "direction") or agent.facing or "south"
			local dx, dy = Util.delta(dir)
			if not dx then return fail("drop a brand in a direction") end
			local x, y = agent.x + dx, agent.y + dy
			if world:agentAt(x, y) or not Fire.canBurn(world, x, y) then
				return fail("nothing can burn there (" .. dir .. ")")
			end
			Agents.handRemove(agent, "brand")
			agent.brandLeft = nil
			Fire.ignite(world, x, y, Fire.BRAND_STARTS)
			emit(world, agent, "drop", { loud = 0.2, x = x, y = y, text = "lays a burning brand down; a fire starts" })
			return succeed("you lay the brand down to the " .. dir .. "; a fire starts there", { item = "brand" })
		end
		local cell, where = cellAt(world, agent, data)
		if not cell then return fail("there is nowhere to put it " .. where) end
		if #cell.items >= 4 then return fail("the ground " .. where .. " is already cluttered") end
		Agents.handRemove(agent, item)
		cell.items[#cell.items + 1] = item
		emit(world, agent, "drop", { loud = 0.1, text = "drops " .. Elements.name(item) })
		return succeed("you drop the " .. Elements.name(item) .. " " .. where, { item = item })
	end,
})

--------------------------------------------------------------------------------
-- Tools and transformation
--------------------------------------------------------------------------------

local USE_HINTS = {
	axe = {
		tree = "chop the tree",
		house = "dismantle the house",
		stump = "split the stump",
	},
	chisel = {
		rock = "carve the boulder",
		sculpture = "refine the sculpture",
	},
	knife = {
		flower = "harvest flower seeds",
		grass = "cut the grass",
		stump = "peel bark from the stump",
	},
}

local BARE_HINTS = {
	tree = "shake the tree for apples",
	flower = "pick the flower",
	rock = "try to lift the boulder with a partner",
	house = "warm your hands on the house",
	sculpture = "admire the sculpture",
	stump = "sit on the stump",
}

local function workStructure(world, agent, cell, x, y, structure, item, data)
	local def = Elements.get(structure)
	if item == "axe" then
		if structure == "tree" then
			cell.work = (cell.work or 0) + 1
			local need = def.work
			local message = "you sink the axe into the trunk (" .. cell.work .. "/" .. need .. ")"
			if cell.work >= need then
				cell.structure = "stump"
				cell.work = 0
				cell.growth = 0
				cell.fruit = 0
				world:dropItem(x, y, "log")
				emit(world, agent, "chop", { loud = 0.8, x = x, y = y, text = "a tree falls" })
				message = "the tree falls with a crack; a log lies beside the stump"
			else
				emit(world, agent, "chop", { loud = 0.8, x = x, y = y, text = "an axe bites into a trunk" })
			end
			return succeed(withToolWear(world, agent, item, message), { structure = cell.structure })
		elseif structure == "house" then
			cell.work = (cell.work or 0) + 1
			local need = def.work
			local message = "you pry at the house (" .. cell.work .. "/" .. need .. ")"
			if cell.work >= need then
				cell.structure = nil
				cell.work = 0
				world:dropItem(x, y, "log")
				world:dropItem(x, y, "stone")
				emit(world, agent, "chop", { loud = 0.9, x = x, y = y, text = "a house comes apart" })
				message = "the house comes apart into a log and a stone block"
			else
				emit(world, agent, "chop", { loud = 0.7, x = x, y = y })
			end
			return succeed(withToolWear(world, agent, item, message), { structure = cell.structure })
		elseif structure == "stump" then
			cell.structure = nil
			cell.age = 0
			world:dropItem(x, y, "log")
			emit(world, agent, "chop", { loud = 0.6, x = x, y = y, text = "a stump is split" })
			return succeed(withToolWear(world, agent, item, "you split the stump; a log rolls free"), { item = "log" })
		elseif structure == "rock" then
			return fail("the axe bites, but the stone is too hard; a chisel is needed")
		elseif structure == "sculpture" then
			return fail("the axe would ruin the sculpture; use a chisel")
		end
		return fail("the axe is not the right tool for the " .. Elements.name(structure))
	elseif item == "chisel" then
		if structure == "rock" then
			cell.work = (cell.work or 0) + 1
			local need = def.work
			local message = "chips of stone fly (" .. cell.work .. "/" .. need .. ")"
			if cell.work >= need then
				cell.structure = "sculpture"
				cell.work = 0
				cell.polish = 0
				cell.growth = 1
				world:dropItem(x, y, "stone")
				emit(world, agent, "carve", { loud = 0.7, x = x, y = y, text = "a boulder becomes a sculpture" })
				message = "the boulder becomes a sculpture; a stone block falls away"
			else
				emit(world, agent, "carve", { loud = 0.6, x = x, y = y })
			end
			return succeed(withToolWear(world, agent, item, message), { structure = cell.structure })
		elseif structure == "sculpture" then
			local maxPolish = Elements.get("sculpture").polishMax or 3
			local polish = cell.polish or 0
			if polish >= maxPolish then
				return fail("the sculpture is already as fine as a chisel can make it")
			end
			cell.polish = polish + 1
			emit(world, agent, "carve", { loud = 0.4, x = x, y = y })
			return succeed(withToolWear(world, agent, item, "you refine the sculpture (" .. cell.polish .. "/" .. maxPolish .. ")"), { polish = cell.polish })
		end
		return fail("there is no stone to carve " .. Elements.name(structure))
	elseif item == "knife" then
		if structure == "flower" then
			cell.structure = nil
			cell.growth = 0
			local where = addItem(world, agent, "seed")
			emit(world, agent, "cut", { loud = 0.3, x = x, y = y, text = "a flower is harvested" })
			local suffix = where == "hand" and "the seed is in your hand" or "the seed falls to the ground"
			return succeed(withToolWear(world, agent, item, "you harvest the flower; " .. suffix), { item = "seed" })
		elseif structure == "grass" then
			return fail("use the knife on the grass itself, not on a structure")
		end
		return fail("the knife is too small for the " .. Elements.name(structure))
	end
	return fail("you are not sure how to use that here")
end

local function bareHand(world, agent, cell, x, y, structure)
	if structure == "tree" then
		if (cell.fruit or 0) > 0 then
			cell.fruit -= 1
			local where = addItem(world, agent, "apple")
			emit(world, agent, "shake", { loud = 0.35, x = x, y = y, text = "an apple thumps down" })
			if where == "hand" then
				return succeed("you shake the tree and catch an apple", { item = "apple" })
			elseif where == "ground" then
				return succeed("you shake the tree; an apple falls to the ground", { item = "apple" })
			end
			return succeed("you shake the tree, but there is no room to keep the apple", { item = "apple" })
		end
		return succeed("you shake the tree, but nothing falls")
	elseif structure == "flower" then
		if not Agents.handAdd(agent, "flower") then
			return fail("your hands are full (" .. holdingList(agent) .. ")")
		end
		cell.structure = nil
		cell.growth = 0
		emit(world, agent, "pick", { loud = 0.15, x = x, y = y, text = "a flower is picked" })
		return succeed("you pick the flower; it smells sweet", { item = "flower" })
	elseif structure == "rock" then
		return fail("the boulder does not budge; two agents must lift it together (use lift)")
	elseif structure == "house" then
		agent.comfort = Util.clamp(agent.comfort + 1, 0, 100)
		return succeed("the timber is warm; you feel a little better")
	elseif structure == "sculpture" then
		agent.comfort = Util.clamp(agent.comfort + 1, 0, 100)
		return succeed("you run your hand over the carving; it is beautiful")
	elseif structure == "stump" then
		agent.comfort = Util.clamp(agent.comfort + 1, 0, 100)
		return succeed("you sit on the stump for a moment")
	elseif structure == "scaffold" then
		return succeed("the frame is unfinished; use build with a partner and a log or stone")
	end
	return fail("there is nothing within reach to use your hands on")
end

register("use", {
	cost = 2.5,
	description = "Use a tool from your hand on a neighbouring structure (chop, carve, cut), or use bare hands.",
	params = { item = "axe", dir = "north" },
	run = function(world, agent, data)
		local item = arg(data, "item", "tool", "what", "value")
		if item and not Elements.exists(item) then
			return fail("there is no such thing as '" .. tostring(item) .. "'")
		end
		if item and not Agents.hasItem(agent, item) then
			return fail("you are not holding a " .. Elements.name(item) .. " (" .. holdingList(agent) .. ")")
		end
		if not item then
			item = Agents.firstTool(agent)
		end
		if item and not Elements.isTool(item) then
			return fail("the " .. Elements.name(item) .. " is not a tool; try eat, plant, drop or give")
		end

		local dir = resolveDir(data)
		local x, y = agent.x, agent.y
		if dir then
			local dx, dy = Util.delta(dir)
			x, y = agent.x + dx, agent.y + dy
		end
		if data.x and data.y then
			x, y = tonumber(data.x) or x, tonumber(data.y) or y
		end
		local cell = world:cell(x, y)
		if not cell then return fail("there is nothing there") end
		local structure = cell.structure
		if not structure then
			if item == "knife" and cell.terrain == "grass" then
				if not spend(world, agent, 2.5) then
					return fail("you are too tired to work; rest first")
				end
				cell.terrain = "dirt"
				cell.trample = 0
				emit(world, agent, "cut", { loud = 0.3, x = x, y = y, text = "grass is cut down to soil" })
				return succeed(withToolWear(world, agent, item, "you cut the grass down to bare soil"), { terrain = "dirt" })
			end
			return fail("there is no structure there to use a " .. (item and Elements.name(item) or "hand") .. " on")
		end
		local cost = item and 2.5 or 0.5
		if not spend(world, agent, cost) then
			return fail("you are too tired to work; rest first")
		end
		if item then
			return workStructure(world, agent, cell, x, y, structure, item, data)
		end
		return bareHand(world, agent, cell, x, y, structure)
	end,
})

register("plant", {
	cost = 1.5,
	description = "Plant a seed in grass or soil, in your cell or an adjacent one.",
	params = { dir = "south" },
	run = function(world, agent, data)
		local seed = arg(data, "item", "what", "value") or "seed"
		if seed ~= "seed" then return fail("only seeds can be planted") end
		if not Agents.hasItem(agent, "seed") then
			return fail("you need a seed to plant (" .. holdingList(agent) .. ")")
		end
		local cell, where, dir = cellAt(world, agent, data)
		if not cell then return fail("there is no soil " .. where) end
		if cell.terrain ~= "grass" and cell.terrain ~= "dirt" then
			return fail("seeds need grass or soil, not " .. Elements.name(cell.terrain))
		end
		if cell.structure then
			return fail("something already grows " .. where)
		end
		if not spend(world, agent, 1.5) then return fail("you are too tired to plant") end
		Agents.handRemove(agent, "seed")
		cell.structure = "sprout"
		cell.growth = 0
		cell.variant = world.rng:chance(0.3) and "tree" or "flower"
		local px, py = agent.x, agent.y
		if dir then
			local ddx, ddy = Util.delta(dir)
			px, py = agent.x + ddx, agent.y + ddy
		end
		emit(world, agent, "plant", { loud = 0.15, x = px, y = py, text = "a seed is pressed into the soil" })
		return succeed("you press the seed into the soil; a sprout will follow", { variant = cell.variant })
	end,
})

--------------------------------------------------------------------------------
-- Body
--------------------------------------------------------------------------------

register("eat", {
	cost = 0.5,
	description = "Eat an edible item from your hand (apple, seed); with empty hands, an apple within reach (lying here or beside you, or hanging on a tree beside you).",
	params = { item = "apple" },
	run = function(world, agent, data)
		local wantedItem = arg(data, "item", "what", "value")
		local item = wantedItem
		if not item then
			-- the first edible thing held (a stick in hand is not food)
			for _, held in ipairs(agent.hands) do
				if Elements.get(held).edible then item = held break end
			end
		end
		if not item and not wantedItem and #agent.hands > 0 and not Elements.get(agent.hands[1]).edible then
			item = nil                  -- nothing edible held: bite into what is within reach, below
		end
		if not item then
			-- (18 Dec 2026) nothing edible in hand: bite into an apple within reach, as one act
			local found = nil
			for _, d in ipairs({ { 0, 0 }, { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 } }) do
				local c = world:cell(agent.x + d[1], agent.y + d[2])
				if c then
					local at = table.find(c.items, "apple")
					if at then found = function() table.remove(c.items, at) end break end
					if c.structure == "tree" and (c.fruit or 0) > 0 then found = function() c.fruit -= 1 end break end
				end
			end
			if not found then return fail("you are not holding anything to eat, and no apple is within reach") end
			if not Agents.hasRoomFor(agent, "apple") then return fail("you are too full to eat") end
			if not spend(world, agent, 0.5, true) then return fail("you are too tired to eat") end
			found()
			Agents.swallow(agent, "apple")
			local def = Elements.get("apple")
			agent.lastMeal = { item = "apple", flavor = def.taste and def.taste.flavor or "plain",
				intensity = def.taste and def.taste.intensity or 0.5, tick = world.tick, effect = "sweet and filling" }
			agent.energy = Util.clamp(agent.energy + 15, 0, 100)
			agent.hydration = Util.clamp(agent.hydration + Actions.APPLE_WATER, 0, 100)
			agent.comfort = Util.clamp(agent.comfort + 6, 0, 100)
			emit(world, agent, "eat", { loud = 0.15, text = "crunches an apple" })
			return succeed("you eat an apple within reach; it is sweet and filling")
		end
		if not Agents.hasItem(agent, item) then
			return fail("you are not holding a " .. Elements.name(item) .. " (" .. holdingList(agent) .. ")")
		end
		local def = Elements.get(item)
		if not def.edible then
			return fail("the " .. Elements.name(item) .. " is not edible")
		end
		if not Agents.hasRoomFor(agent, item) then return fail("you are too full to eat") end
		if not spend(world, agent, 0.5, true) then return fail("you are too tired to eat") end
		Agents.handRemove(agent, item)
		Agents.swallow(agent, item)
		agent.lastMeal = {
			item = item,
			flavor = def.taste and def.taste.flavor or "plain",
			intensity = def.taste and def.taste.intensity or 0.5,
			tick = world.tick,
		}
		if item == "apple" then
			agent.energy = Util.clamp(agent.energy + 15, 0, 100)
			agent.hydration = Util.clamp(agent.hydration + Actions.APPLE_WATER, 0, 100)
			agent.comfort = Util.clamp(agent.comfort + 6, 0, 100)
			agent.lastMeal.effect = "sweet and filling"
			local where = addItem(world, agent, "seed")
			emit(world, agent, "eat", { loud = 0.15, text = "crunches an apple" })
			return succeed("you eat the apple; it is sweet and filling. A seed is left.", { seed = where })
		elseif item == "seed" then
			agent.energy = Util.clamp(agent.energy + 2, 0, 100)
			agent.comfort = Util.clamp(agent.comfort - 1, 0, 100)
			agent.lastMeal.effect = "gritty and earthy"
			emit(world, agent, "eat", { loud = 0.1, text = "chews a seed" })
			return succeed("you chew the seed; it is gritty and earthy")
		end
		emit(world, agent, "eat", { loud = 0.1 })
		return succeed("you eat the " .. Elements.name(item))
	end,
})

-- (22 Dec 2026) The observer's key: what is true around an agent, by the same rules the acts follow. For whoever studies
-- the inhabitants (/admin/tick with "watch"); it is never part of any inhabitant's view.
function Actions.key(world, agent)
	local food = false
	for _, held in ipairs(agent.hands) do
		if Elements.get(held).edible then food = true end
	end
	for _, d in ipairs({ { 0, 0 }, { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 } }) do
		local c = world:cell(agent.x + d[1], agent.y + d[2])
		if c and (table.find(c.items, "apple") or (c.structure == "tree" and (c.fruit or 0) > 0)) then food = true end
	end
	local _, kind = Actions.waterInReach(world, agent)
	local near = nil
	for y = agent.y - 8, agent.y + 8 do
		for x = agent.x - 8, agent.x + 8 do
			local c = world:cell(x, y)
			if c and (c.terrain == "water" or world:puddleAt(x, y)) then
				local d = math.sqrt((x - agent.x) ^ 2 + (y - agent.y) ^ 2)
				if d <= 8 and (not near or d < near) then near = d end
			end
		end
	end
	return { name = agent.name, x = agent.x, y = agent.y, food = food, room = Agents.hasRoomFor(agent, "apple"),
		drinks = Agents.canDrink(agent),
		water = kind, waterAt = near and math.floor(near * 10 + 0.5) / 10 or nil, season = world.env:season() }
end

register("drink", {
	cost = 0.5,
	description = "Drink from water in your cell or an adjacent cell.",
	params = { dir = "west" },
	run = function(world, agent, data)
		local cell, where = cellAt(world, agent, data)
		-- (18 Dec 2026) after rain, a smaller drink from a puddle; (22 Dec) puddles stand in dips and can be seen
		local puddle = nil
		if not (cell and cell.terrain == "water") then
			local found, kind, dir = Actions.waterInReach(world, agent)
			cell = nil
			if kind == "water" then
				cell = found
				where = dir == "here" and "here" or "to the " .. dir
			elseif kind == "puddle" then
				puddle = found
			end
		end
		if not cell and not puddle then return fail("there is no water within reach") end
		if not Agents.canDrink(agent) then return fail("you have drunk your fill") end
		if not spend(world, agent, 0.5, true) then return fail("you are too tired to drink") end
		if puddle then
			agent.hydration = Util.clamp(agent.hydration + 15, 0, 100)
			agent.mouth = 0
			puddle.moisture = math.max(0, puddle.moisture - Actions.SIP)
			agent.lastMeal = { item = "water", flavor = "fresh", intensity = 0.35, tick = world.tick, effect = "muddy but wet" }
			emit(world, agent, "drink", { loud = 0.12, text = "drinks from a puddle" })
			return succeed("you drink from a puddle; muddy but wet", { hydration = agent.hydration })
		end
		agent.hydration = Util.clamp(agent.hydration + 40, 0, 100)
		agent.mouth = 0
		agent.comfort = Util.clamp(agent.comfort + 2, 0, 100)
		agent.lastMeal = {
			item = "water",
			flavor = "fresh",
			intensity = 0.5,
			tick = world.tick,
			effect = "cool and clean",
		}
		emit(world, agent, "drink", { loud = 0.15, text = "drinks from the water" })
		return succeed("you drink cool fresh water " .. (where or "here"), { hydration = agent.hydration })
	end,
})

register("rest", {
	cost = 0,
	description = "Rest a moment. Much better inside a house or in shade.",
	run = function(world, agent)
		local sheltered = Agents.sheltered(world, agent)
		local shade = Agents.shade(world, agent) > 0
		local energyGain = sheltered and 6 or (shade and 3 or 1.5)
		local comfortGain = sheltered and 6 or (shade and 3 or 1)
		agent.energy = Util.clamp(agent.energy + energyGain, 0, 100)
		agent.comfort = Util.clamp(agent.comfort + comfortGain, 0, 100)
		emit(world, agent, "rest", { loud = 0.05 })
		if sheltered then
			return succeed("you rest inside, warm and dry", { energy = agent.energy })
		elseif shade then
			return succeed("you rest in the shade", { energy = agent.energy })
		end
		return succeed("you rest a moment in the open", { energy = agent.energy })
	end,
})

register("sleep", {
	cost = 0,
	description = "Sleep. Only at night or inside a house. Restores a lot of energy.",
	run = function(world, agent)
		local env = world.env
		local sheltered = Agents.sheltered(world, agent)
		if env.phase ~= "night" and not sheltered then
			return fail("you are not sleepy in daylight; find a house or wait for night")
		end
		agent.energy = Util.clamp(agent.energy + 10, 0, 100)
		agent.comfort = Util.clamp(agent.comfort + 8, 0, 100)
		agent.health = Util.clamp(agent.health + 0.5, 0, 100)
		agent.hydration = Util.clamp(agent.hydration - 0.5, 0, 100)
		emit(world, agent, "sleep", { loud = 0.05 })
		return succeed(sheltered and "you sleep soundly indoors" or "you sleep under the open sky", { energy = agent.energy })
	end,
})

--------------------------------------------------------------------------------
-- Speech
--------------------------------------------------------------------------------

local VOLUMES = {
	whisper = { loud = 0.35, range = 2, label = "whisper" },
	talk = { loud = 0.55, range = 6, label = "say" },
	shout = { loud = 0.9, range = 12, label = "shout" },
	yell = { loud = 0.9, range = 12, label = "shout" },
}

register("speak", {
	cost = 1,
	description = "Speak aloud. Nearby agents hear it through the hearing sense; wind and weather change who hears you.",
	params = { text = "hello", volume = "talk" },
	multiplayer = true,
	run = function(world, agent, data)
		local text = arg(data, "text", "message", "say", "value")
		if type(text) ~= "string" or #text == 0 then
			return fail("say something: {text=\"...\", volume=\"whisper|talk|shout\"}")
		end
		text = string.sub(text, 1, 280)
		local volumeName = string.lower(tostring(arg(data, "volume", "loudness") or "talk"))
		local volume = VOLUMES[volumeName] or VOLUMES.talk
		if not spend(world, agent, 1) then
			return fail("you are too tired to speak up")
		end
		agent.lastSpeech = { text = text, volume = volumeName, tick = world.tick }
		world:emit({
			kind = "speak",
			x = agent.x,
			y = agent.y,
			agent = agent.id,
			text = text,
			volume = volume.loud,
			range = volume.range,
			loud = volume.loud,
		})
		if volume.label == "shout" then
			for _, other in ipairs(world:agentsNear(agent.x, agent.y, 2)) do
				if other.id ~= agent.id then
					other.comfort = Util.clamp(other.comfort - 2, 0, 100)
				end
			end
		end
		return succeed("you " .. volume.label .. ': "' .. text .. '"', { text = text, volume = volumeName })
	end,
})

--------------------------------------------------------------------------------
-- Multiplayer
--------------------------------------------------------------------------------

register("give", {
	cost = 1,
	description = "Hand an item to an adjacent agent.",
	params = { to = "Bram", item = "apple" },
	multiplayer = true,
	run = function(world, agent, data)
		local name = arg(data, "to", "agent", "name", "target")
		if not name then return fail("give needs a recipient: {to=\"name\", item=\"...\"}") end
		local other = world:agentByName(name)
		if not other then return fail("there is no agent named '" .. tostring(name) .. "'") end
		if other.id == agent.id then return fail("you cannot give something to yourself") end
		if Util.chebyshev(agent.x, agent.y, other.x, other.y) > 1 then
			return fail(other.name .. " is too far away; stand next to them")
		end
		local item = arg(data, "item", "what", "value") or agent.hands[1]
		if not item then return fail("you are not holding anything") end
		if not Agents.hasItem(agent, item) then
			return fail("you are not holding a " .. Elements.name(item))
		end
		if not Agents.handAdd(other, item) then
			return fail(other.name .. "'s hands are full")
		end
		Agents.handRemove(agent, item)
		emit(world, agent, "give", { loud = 0.2, text = "hands over " .. Elements.name(item) })
		return succeed("you hand the " .. Elements.name(item) .. " to " .. other.name, { item = item, to = other.id })
	end,
})

register("build", {
	cost = 7,
	description = "Add a log or a stone block to a house frame in an adjacent cell. Two different agents and one of each material are needed.",
	params = { dir = "north" },
	multiplayer = true,
	run = function(world, agent, data)
		local dir = facingDir(agent, data)
		local dx, dy = Util.delta(dir)
		if not dx then return fail("build needs a direction") end
		local x, y = agent.x + dx, agent.y + dy
		local cell = world:cell(x, y)
		if not cell then return fail("there is no ground to build on " .. dir) end
		if cell.terrain ~= "grass" and cell.terrain ~= "dirt" then
			return fail("houses need level ground, not " .. Elements.name(cell.terrain))
		end
		if cell.structure and cell.structure ~= "scaffold" then
			return fail("something already stands there (" .. Elements.name(cell.structure) .. ")")
		end
		if world:agentAt(x, y) then
			return fail("someone is standing on the building site")
		end
		local material = nil
		for _, held in ipairs(agent.hands) do
			if held == "log" or held == "stone" then
				material = held
				break
			end
		end
		if not material then
			return fail("building needs a log or a stone block in hand (" .. holdingList(agent) .. ")")
		end

		local existing = cell.structure == "scaffold" and cell.blueprint or nil
		if existing and existing.helpers[agent.id] then
			return fail("you already helped with this frame; another agent must add the other material")
		end
		if not spend(world, agent, 7) then
			return fail("you are too tired to build; rest first")
		end

		local bp = existing
		if not bp then
			bp = { progress = 0, helpers = {}, wood = 0, stone = 0, tick = world.tick }
			cell.structure = "scaffold"
			cell.blueprint = bp
			cell.growth = 0
		end
		bp.helpers[agent.id] = true
		if material == "log" then
			bp.wood += 1
		else
			bp.stone += 1
		end
		Agents.handRemove(agent, material)
		bp.progress += 1
		bp.tick = world.tick
		emit(world, agent, "build", { loud = 0.85, x = x, y = y, text = "hammering on a house frame" })

		local helpers = 0
		for _ in pairs(bp.helpers) do helpers += 1 end

		if bp.wood >= 1 and bp.stone >= 1 and helpers >= 2 then
			cell.structure = "house"
			cell.blueprint = nil
			cell.work = 0
			cell.growth = 1
			emit(world, agent, "house", { loud = 1, x = x, y = y, text = "a house is finished" })
			return succeed("the last beam slots into place: the house is finished!", {
				house = true,
				x = x,
				y = y,
			})
		end

		local needs = {}
		if bp.wood < 1 then needs[#needs + 1] = "a log" end
		if bp.stone < 1 then needs[#needs + 1] = "a stone block" end
		local message = "you add the " .. material .. " to the frame (" .. helpers .. " helper" .. (helpers == 1 and "" or "s") .. ")"
		if #needs > 0 then message = message .. "; still needs " .. table.concat(needs, " and ") end
		if helpers < 2 then message = message .. "; another agent must help" end
		return succeed(message, { blueprint = { wood = bp.wood, stone = bp.stone, helpers = helpers } })
	end,
})

register("lift", {
	cost = 5,
	description = "Brace a boulder in an adjacent cell. Two different agents must lift the same boulder within a few ticks.",
	params = { dir = "east" },
	multiplayer = true,
	run = function(world, agent, data)
		local dir = facingDir(agent, data)
		local dx, dy = Util.delta(dir)
		if not dx then return fail("lift needs a direction") end
		local x, y = agent.x + dx, agent.y + dy
		local cell = world:cell(x, y)
		if not cell or cell.structure ~= "rock" then
			return fail("there is no boulder to lift " .. dir)
		end
		if not spend(world, agent, 5) then
			return fail("you are too tired to lift; rest first")
		end
		local key = x .. "," .. y
		local claim = world.coop.lift[key]
		if not claim or world.tick - claim.tick > 5 then
			world.coop.lift[key] = {
				helpers = { [agent.id] = true },
				tick = world.tick,
				dx = dx,
				dy = dy,
				x = x,
				y = y,
			}
			emit(world, agent, "lift", { loud = 0.55, x = x, y = y, text = "strains against a boulder" })
			return succeed("you brace the boulder; a second agent must lift with you within a few ticks", { waiting = true })
		end
		if claim.helpers[agent.id] then
			return fail("you are already lifting this boulder; a second agent is needed")
		end
		if Util.chebyshev(agent.x, agent.y, claim.x, claim.y) > 1 then
			return fail("you are not next to that boulder")
		end
		claim.helpers[agent.id] = true
		claim.tick = world.tick
		local helpers = 0
		for _ in pairs(claim.helpers) do helpers += 1 end
		if helpers < 2 then
			emit(world, agent, "lift", { loud = 0.55, x = x, y = y })
			return succeed("you add your strength, but it is still not enough", { waiting = true })
		end

		local tx, ty = claim.x + claim.dx, claim.y + claim.dy
		local target = world:cell(tx, ty)
		if not target or not Elements.get(target.terrain).walkable or target.structure or world:agentAt(tx, ty) then
			world.coop.lift[key] = nil
			return fail("the boulder shifts, but there is no room to move it")
		end
		target.structure = "rock"
		target.work = cell.work
		target.growth = cell.growth
		cell.structure = nil
		cell.work = 0
		cell.growth = 0
		world.coop.lift[key] = nil
		emit(world, agent, "lift", { loud = 0.8, x = tx, y = ty, text = "a boulder grinds across the ground" })
		return succeed("together you heave the boulder one cell " .. dir, { x = tx, y = ty })
	end,
})

--------------------------------------------------------------------------------
-- Built-in roaming (generated NPCs)
--------------------------------------------------------------------------------
--
-- NPCs created by Worldgen.spawnAgents carry `wander = true`. On a short
-- deterministic timer (`roamIn`, 6-16 ticks) they pick a real action - walk,
-- run, rest, sleep, drink or stay put - through Actions.run, so they obey the
-- same energy, hydration, trample and event rules as any other agent.
-- Agents that join from outside never have `wander` set and are not touched.

local CARDINALS = { "north", "east", "south", "west" }

-- First step of the shortest passable path to a cell next to fresh water,
-- searching up to `radius` steps away. Returns nil when no water is in reach.
local function stepTowardWater(world, agent, radius)
	local seen = { [agent.x .. "," .. agent.y] = true }
	local queue = {}
	for _, dir in ipairs(Util.DIR_ORDER) do
		local dx, dy = Util.delta(dir)
		local nx, ny = agent.x + dx, agent.y + dy
		if canStep(world, agent, nx, ny) then
			local key = nx .. "," .. ny
			if not seen[key] then
				seen[key] = true
				queue[#queue + 1] = { x = nx, y = ny, dir = dir, dist = 1 }
			end
		end
	end
	local head = 1
	while head <= #queue do
		local node = queue[head]
		head += 1
		for _, cdir in ipairs(CARDINALS) do
			local dx, dy = Util.delta(cdir)
			local c = world:cell(node.x + dx, node.y + dy)
			if c and c.terrain == "water" then
				return node.dir
			end
		end
		if node.dist < radius then
			for _, dir in ipairs(Util.DIR_ORDER) do
				local dx, dy = Util.delta(dir)
				local nx, ny = node.x + dx, node.y + dy
				local key = nx .. "," .. ny
				if not seen[key] and canStep(world, agent, nx, ny) then
					seen[key] = true
					queue[#queue + 1] = { x = nx, y = ny, dir = node.dir, dist = node.dist + 1 }
				end
			end
		end
	end
	return nil
end

local function passableDirs(world, agent)
	local out = {}
	for _, dir in ipairs(Util.DIR_ORDER) do
		local dx, dy = Util.delta(dir)
		if canStep(world, agent, agent.x + dx, agent.y + dy) then
			out[#out + 1] = dir
		end
	end
	return out
end

function Actions.roam(world, agent)
	if not agent or not agent.alive or not agent.wander then return nil end
	-- roamIn counts down the ticks until the next autonomous action.
	local wait = agent.roamIn or 0
	if wait > 1 then
		agent.roamIn = wait - 1
		return nil
	end

	local function acted(result)
		agent.roamIn = world.rng:int(6, 16)
		return result
	end
	local function attempt(name, data)
		local result = Actions.run(world, agent, name, data)
		if result and result.ok then return acted(result) end
		return nil
	end

	local night = world.env.phase == "night"
	local sheltered = Agents.sheltered(world, agent)

	-- Tired: sleep when it is night or there is shelter, otherwise rest a moment.
	if agent.energy < 40 then
		if night or sheltered then
			local r = attempt("sleep", {})
			if r then return r end
		end
		local r = attempt("rest", {})
		if r then return r end
	end

	-- Thirsty: drink from adjacent water, or walk toward the nearest water.
	if agent.hydration < 55 then
		for _, dir in ipairs(CARDINALS) do
			local dx, dy = Util.delta(dir)
			local c = world:cell(agent.x + dx, agent.y + dy)
			if c and c.terrain == "water" then
				local r = attempt("drink", { dir = dir })
				if r then return r end
			end
		end
		if agent.hydration < 48 then
			local toward = stepTowardWater(world, agent, 18)
			if toward then
				local r = attempt("walk", { dir = toward })
				if r then return r end
			end
		end
	end

	-- Night: half the time sleep, otherwise keep pottering about.
	if night and world.rng:chance(0.5) then
		local r = attempt("sleep", {})
		if r then return r end
	end

	local roll = world.rng:float()
	local dirs = passableDirs(world, agent)
	if #dirs > 0 and roll < 0.58 then
		local r = attempt("walk", { dir = dirs[world.rng:int(1, #dirs)] })
		if r then return r end
	end
	if #dirs > 0 and roll < 0.72 then
		local r = attempt("run", { dir = dirs[world.rng:int(1, #dirs)] })
		if r then return r end
	end
	if roll < 0.86 then
		local r = attempt("rest", {})
		if r then return r end
	end
	if roll < 0.94 then
		local data = {}
		if world.rng:chance(0.5) then data.dir = Util.DIR_ORDER[world.rng:int(1, #Util.DIR_ORDER)] end
		local r = attempt("stay", data)
		if r then return r end
	end
	local r = attempt("turn", { dir = Util.DIR_ORDER[world.rng:int(1, #Util.DIR_ORDER)] })
	return r or acted(nil)
end

--------------------------------------------------------------------------------
-- Availability (what an agent could do right now)
--------------------------------------------------------------------------------

local function toolHintsFor(agent, cell)
	local hints = {}
	if not cell then return hints end
	for _, held in ipairs(agent.hands) do
		local table_ = USE_HINTS[held]
		if table_ and cell.structure and table_[cell.structure] then
			hints[#hints + 1] = { item = held, target = cell.structure, hint = table_[cell.structure] }
		end
	end
	return hints
end

function Actions.available(world, agent)
	local out = {}
	local function add(entry)
		if #out < 96 then out[#out + 1] = entry end
	end

	add({ action = "stay", cost = 0, hint = "stay put and let the world move" })
	add({ action = "look", cost = 0, hint = "see what is around you" })
	add({ action = "listen", cost = 0, hint = "hear speech and noise" })
	add({ action = "feel", cost = 0, hint = "touch nearby surfaces" })

	local directions = {}
	for _, dir in ipairs(Util.DIR_ORDER) do
		local dx, dy = Util.delta(dir)
		local x, y = agent.x + dx, agent.y + dy
		local cell = world:cell(x, y)
		if cell then
			local walkable = Elements.get(cell.terrain).walkable
				and (not cell.structure or Elements.get(cell.structure).walkable)
				and not world:agentAt(x, y)
			if walkable then
				directions[#directions + 1] = { dir = dir, x = x, y = y, terrain = Elements.name(cell.terrain) }
			end
			if cell.structure then
				for _, h in ipairs(toolHintsFor(agent, cell)) do
					add({ action = "use", item = h.item, dir = dir, cost = 2.5, hint = h.hint })
				end
				local bare = BARE_HINTS[cell.structure]
				if bare then
					add({ action = "use", dir = dir, cost = 2.5, hint = bare })
				end
				if cell.structure == "rock" then
					add({ action = "lift", dir = dir, cost = 5, multiplayer = true, hint = "lift the boulder with a partner" })
				end
				if cell.structure == "scaffold" then
					add({ action = "build", dir = dir, cost = 7, multiplayer = true, hint = "add material to the house frame" })
				end
			end
			if #cell.items > 0 then
				for _, item in ipairs(cell.items) do
					add({ action = "take", item = item, dir = dir, cost = 0.5, hint = "pick up the " .. Elements.name(item) })
				end
			end
			if (cell.terrain == "grass" or cell.terrain == "dirt") and not cell.structure and Agents.hasItem(agent, "seed") then
				add({ action = "plant", dir = dir, cost = 1.5, hint = "plant a seed here" })
			end
			if cell.terrain == "grass" and Agents.hasItem(agent, "knife") then
				add({ action = "use", item = "knife", dir = dir, cost = 2.5, hint = "cut the grass" })
			end
			if cell.terrain == "water" then
				add({ action = "drink", dir = dir, cost = 0.5, hint = "drink from the water" })
			end
			local other = world:agentAt(x, y)
			if other then
				add({ action = "give", to = other.name, dir = dir, cost = 1, multiplayer = true, hint = "hand an item to " .. other.name })
			end
		end
	end

	-- own cell
	local own = world:cell(agent.x, agent.y)
	if own then
		if #own.items > 0 then
			for _, item in ipairs(own.items) do
				add({ action = "take", item = item, cost = 0.5, hint = "pick up the " .. Elements.name(item) .. " you are standing on" })
			end
		end
		if own.structure then
			for _, h in ipairs(toolHintsFor(agent, own)) do
				add({ action = "use", item = h.item, cost = 2.5, hint = h.hint })
			end
			local bare = BARE_HINTS[own.structure]
			if bare then add({ action = "use", cost = 2.5, hint = bare }) end
		end
		if (own.terrain == "grass" or own.terrain == "dirt") and not own.structure and Agents.hasItem(agent, "seed") then
			add({ action = "plant", cost = 1.5, hint = "plant a seed at your feet" })
		end
		if own.terrain == "grass" and Agents.hasItem(agent, "knife") then
			add({ action = "use", item = "knife", cost = 2.5, hint = "cut the grass at your feet" })
		end
	end

	for _, item in ipairs(agent.hands) do
		local def = Elements.get(item)
		if def and def.edible then
			add({ action = "eat", item = item, cost = 0.5, hint = "eat the " .. Elements.name(item) })
		end
		add({ action = "drop", item = item, cost = 0, hint = "put down the " .. Elements.name(item) })
		if item == "log" or item == "stone" then
			add({ action = "build", cost = 7, multiplayer = true, hint = "start or help a house frame (needs a partner)" })
		end
	end

	for _, dir in ipairs(directions) do
		add({ action = "walk", dir = dir.dir, cost = 1, hint = "walk to " .. dir.terrain })
		add({ action = "run", dir = dir.dir, cost = 2, hint = "run to " .. dir.terrain .. " (up to 2 cells, louder)" })
		add({ action = "turn", dir = dir.dir, cost = 0, hint = "face " .. dir.dir })
	end

	local sheltered = Agents.sheltered(world, agent)
	add({ action = "rest", cost = 0, hint = sheltered and "rest indoors" or "rest a moment" })
	if world.env.phase == "night" or sheltered then
		add({ action = "sleep", cost = 0, hint = "sleep until morning" })
	end
	add({ action = "speak", cost = 1, multiplayer = true, hint = "say something; nearby agents will hear", params = { text = "...", volume = "talk" } })

	return out
end

function Actions.catalog()
	local order = {
		"walk", "run", "stay", "turn", "look", "listen", "feel", "take", "drop", "use", "plant",
		"eat", "drink", "speak", "give", "build", "lift", "rest", "sleep",
	}
	local out = {}
	for _, name in ipairs(order) do
		local d = defs[name]
		if d then
			out[#out + 1] = {
				name = name,
				cost = d.cost,
				params = d.params or {},
				description = d.description,
				multiplayer = d.multiplayer or false,
			}
		end
	end
	return out
end

--------------------------------------------------------------------------------
-- Dispatch
--------------------------------------------------------------------------------

for _, name in ipairs({
	"walk", "run", "stay", "turn", "look", "listen", "feel", "take", "drop", "use", "plant",
	"eat", "drink", "speak", "give", "build", "lift", "rest", "sleep",
}) do
	aliases[name] = name
end

for alias, name in pairs({
	-- movement: walk / run / stay (older names keep working)
	move = "walk", go = "walk", step = "walk",
	sprint = "run", dash = "run", rush = "run", jog = "run",
	wait = "stay", idle = "stay", noop = "stay", hold = "stay", still = "stay", stand = "stay",
	face = "turn",
	see = "look", observe = "look", lookaround = "look",
	hear = "listen",
	touch = "feel",
	pickup = "take", grab = "take", pick = "take",
	put = "drop", place = "drop",
	chop = "use", carve = "use", cut = "use", harvest = "use", mine = "use", hit = "use",
	sow = "plant",
	consume = "eat",
	say = "speak", talk = "speak", tell = "speak", yell = "speak", shout = "speak", whisper = "speak",
	hand = "give", transfer = "give",
	construct = "build", help = "build",
	push = "lift", heave = "lift",
	lie = "rest", relax = "rest",
	doze = "sleep", nap = "sleep",
}) do
	aliases[alias] = name
end

function Actions.run(world, agent, actionType, data)
	if type(actionType) ~= "string" then
		return fail("action must be a string")
	end
	if type(data) ~= "table" then
		data = { value = data }
	end
	local name = aliases[string.lower(actionType)]
	if not name then
		return fail("unknown action '" .. actionType .. "'")
	end
	if not agent or not agent.alive then
		return fail("you are no longer able to act")
	end
	local lower = string.lower(actionType)
	if name == "speak" and data.volume == nil then
		if lower == "shout" or lower == "yell" then
			data.volume = "shout"
		elseif lower == "whisper" then
			data.volume = "whisper"
		end
	end
	local d = defs[name]
	local ok, result = pcall(d.run, world, agent, data)
	if not ok then
		return fail("the world stumbles: " .. tostring(result))
	end
	result.action = name
	result.cost = d.cost
	agent.actions = (agent.actions or 0) + 1
	if result.ok then
		-- (18 Dec 2026) the body's own warmth: moving warms it for a while; resting or sleeping settles it
		if name == "walk" then
			agent.exertion = math.min(1, (agent.exertion or 0) + 0.25)
		elseif name == "run" then
			agent.exertion = math.min(1, (agent.exertion or 0) + 0.5)
		elseif name == "rest" or name == "sleep" then
			agent.settled = world.tick
		end
	end
	return result
end

return Actions
