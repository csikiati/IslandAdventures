--!nonstrict
-- Clawfield :: agents.
--
-- Agents are plain tables driven from outside (an LLM over HTTP, a script, or
-- a test). The world only applies passive effects: hunger, thirst, weather,
-- comfort and health. All deliberate behaviour comes through actions.

local Util = require("./Util")
local Elements = require("./Elements")
local Fire = require("./Fire")

local Agents = {}

local HAND_LIMIT = 2

function Agents.new(id, opts)
	opts = opts or {}
	local self = {
		id = id,
		name = opts.name or id,
		colorIndex = opts.colorIndex or 1,
		x = opts.x or 1,
		y = opts.y or 1,
		facing = opts.facing or "south",
		energy = 100,
		hydration = 100,
		gutwater = 0,                 -- (20 Dec 2026) water in the stomach, not yet taken up
		stomach = 0.6,                -- (19 Dec 2026) how full the stomach is (0..1), and the body's slow reserve
		reserve = 0.5,
		comfort = 70,
		health = 100,
		wetness = 0,
		warmth = 1,
		hurt = 0,
		hands = {},
		handLimit = HAND_LIMIT,
		toolWear = {},
		lastMeal = nil,
		lastSpeech = nil,
		factors = {},
		status = "comfortable",
		alive = true,
		joinedAt = 0,
		actions = 0,
		lastSenseTick = 0,
		spawnX = opts.x or 1,
		spawnY = opts.y or 1,
		-- Built-in roaming autopilot (generated NPCs set this; agents that
		-- join from outside are driven by their own commands and stay put).
		wander = opts.wander == true,
		roamIn = opts.roamIn or 0,
		-- How this agent observes: "words" (names, labels, comfort: for LLM agents) or "physical" (quantities
		-- only; see src/Physical.luau). A physical body's health follows physical conditions only.
		profile = opts.profile == "physical" and "physical" or "words",
	}
	return self
end

--------------------------------------------------------------------------------
-- Hands
--------------------------------------------------------------------------------

function Agents.handCount(agent)
	return #agent.hands
end

function Agents.handAdd(agent, item)
	if #agent.hands >= agent.handLimit then return false end
	agent.hands[#agent.hands + 1] = item
	return true
end

function Agents.hasItem(agent, item)
	for _, held in ipairs(agent.hands) do
		if held == item then return true end
	end
	return false
end

function Agents.handRemove(agent, item)
	for i, held in ipairs(agent.hands) do
		if held == item then
			table.remove(agent.hands, i)
			return true
		end
	end
	return false
end

function Agents.firstTool(agent)
	for _, held in ipairs(agent.hands) do
		if Elements.isTool(held) then return held end
	end
	return nil
end

-- Tool wear is tracked per agent per item id. Simple, and enough for a board game.
function Agents.toolWearLeft(agent, item)
	local def = Elements.get(item)
	if not def or not def.uses or def.uses <= 0 then return nil end
	local left = agent.toolWear[item]
	if left == nil then
		left = def.uses
		agent.toolWear[item] = left
	end
	return left
end

function Agents.useTool(world, agent, item)
	local left = Agents.toolWearLeft(agent, item)
	if left == nil then return true end
	left -= 1
	agent.toolWear[item] = left
	if left <= 0 then
		Agents.handRemove(agent, item)
		-- Forget the worn-out tool so a fresh one of the same kind starts whole.
		agent.toolWear[item] = nil
		world:emit({
			kind = "break",
			x = agent.x,
			y = agent.y,
			agent = agent.id,
			loud = 0.5,
			text = "the " .. Elements.name(item) .. " breaks",
		})
		return false
	end
	return true
end

--------------------------------------------------------------------------------
-- Local environment as the agent feels it
--------------------------------------------------------------------------------

function Agents.sheltered(world, agent)
	local cell = world:cell(agent.x, agent.y)
	if not cell or not cell.structure then return false end
	return (Elements.get(cell.structure).shelter or 0) > 0
end

-- (18 Dec 2026) How much the body is out of the rain and wind: 1 in a shelter, 0.5 among trees (two or more
-- around it), else 0.
function Agents.cover(world, agent)
	if Agents.sheltered(world, agent) then return 1 end
	local trees = 0
	for dy = -1, 1 do
		for dx = -1, 1 do
			local cell = world:cell(agent.x + dx, agent.y + dy)
			if cell and cell.structure == "tree" then trees += 1 end
		end
	end
	return trees >= 2 and 0.5 or 0
end

-- (18 Dec 2026) Degrees of warmth the body makes or finds for itself: moving (up to +4, fading over some ticks),
-- company (+2.5 for each body beside it, at most two), resting or sleeping in a shelter (+4, for 30 ticks after).
function Agents.bodyHeat(world, agent)
	local heat = 4 * (agent.exertion or 0)
	local beside = 0
	for dy = -1, 1 do
		for dx = -1, 1 do
			if (dx ~= 0 or dy ~= 0) then
				local other = world:agentAt(agent.x + dx, agent.y + dy)
				if other and other.alive and other.id ~= agent.id then beside += 1 end
			end
		end
	end
	heat += 2.5 * math.min(beside, 2)
	if agent.settled and world.tick - agent.settled <= 30 and Agents.sheltered(world, agent) then
		heat += 4
	end
	return heat
end

-- (19 Dec 2026) A stomach of fixed size, and a slow reserve. A physical body cannot eat more than its stomach holds
-- (Eat is refused: "too full"); what it holds is digested in about 1200 ticks (two world days), half of it laid by
-- in the reserve (at most 1), which the body slowly burns (in 9000 ticks from full). Hunger is the empty stomach,
-- softened by a good reserve (see Agents.hunger).
Agents.BULK = { apple = 0.35, seed = 0.08 }
Agents.STOMACH_ROOM = 1.15        -- a meal is refused if it would fill the stomach beyond this
Agents.DIGEST = 1 / 1200
Agents.RESERVE_KEEPS = 0.5
Agents.RESERVE_BURNS = 1 / 9000

-- (20 Dec 2026) Water goes into the stomach too. A drink (0.3 of the stomach; a puddle's sip 0.12) is taken up
-- into the body from there, quickly (a drink in about 100 ticks) while the body is short of water, and only as fast as
-- the body loses water once it is full: a well-watered body's drink stays in the stomach, and passes on only slowly
-- (WATER_PASSES: a drink in about 600 ticks). A drink is refused when food and water together would fill the stomach
-- beyond DRINK_ROOM (water fills the gaps food leaves, so this is more than the room for food); a meal is refused
-- when food and a quarter of the water would fill it beyond STOMACH_ROOM.
Agents.WATER_BULK = { spring = 0.3, puddle = 0.12 }
Agents.WATER_WORTH = 40 / 0.3     -- hydration per stomach-full of water taken up
Agents.WATER_UPTAKE = 0.003       -- stomach-full per tick, at most
Agents.DRINK_ROOM = 1.45
Agents.WATER_PASSES = 0.0005      -- stomach-full per tick that leaves the stomach whatever the body needs

function Agents.hasRoomFor(agent, item)
	if agent.profile ~= "physical" then return true end
	if Agents.WATER_BULK[item] then
		return (agent.stomach or 0) + (agent.gutwater or 0) + Agents.WATER_BULK[item] <= Agents.DRINK_ROOM
	end
	return (agent.stomach or 0) + 0.25 * (agent.gutwater or 0) + (Agents.BULK[item] or 0.1) <= Agents.STOMACH_ROOM
end

function Agents.swallowWater(agent, kind)
	agent.gutwater = (agent.gutwater or 0) + Agents.WATER_BULK[kind]
end

function Agents.takeUpWater(agent)
	local short = math.max(0, 100 - agent.hydration) / Agents.WATER_WORTH
	local d = math.min(agent.gutwater or 0, Agents.WATER_UPTAKE, short)
	if d > 0 then
		agent.gutwater = agent.gutwater - d
		agent.hydration = math.min(100, agent.hydration + d * Agents.WATER_WORTH)
	end
	if agent.hydration >= 99 then        -- what the body has no room for passes on
		agent.gutwater = math.max(0, (agent.gutwater or 0) - Agents.WATER_PASSES)
	end
end

function Agents.swallow(agent, item)
	if agent.profile ~= "physical" then return end
	agent.stomach = math.min(Agents.STOMACH_ROOM, (agent.stomach or 0) + (Agents.BULK[item] or 0.1))
end

function Agents.digest(agent)
	local d = math.min(agent.stomach or 0, Agents.DIGEST)
	agent.stomach = (agent.stomach or 0) - d
	agent.reserve = Util.clamp((agent.reserve or 0) + d * Agents.RESERVE_KEEPS - Agents.RESERVE_BURNS, 0, 1)
end

-- 0..1: an empty stomach is hunger; a full reserve halves it.
function Agents.hunger(agent)
	return Util.clamp((1 - math.min(1, agent.stomach or 0)) * (1 - 0.5 * (agent.reserve or 0)), 0, 1)
end

function Agents.shade(world, agent)
	local best = 0
	for dy = -1, 1 do
		for dx = -1, 1 do
			local cell = world:cell(agent.x + dx, agent.y + dy)
			if cell and cell.structure then
				local def = Elements.get(cell.structure)
				if def and (def.shade or 0) > best then best = def.shade end
			end
		end
	end
	return best
end

function Agents.beautyNear(world, agent)
	local best = 0
	for dy = -1, 1 do
		for dx = -1, 1 do
			local cell = world:cell(agent.x + dx, agent.y + dy)
			if cell and cell.structure then
				local def = Elements.get(cell.structure)
				if def then
					local beauty = (def.beauty or 0) + (cell.polish or 0)
					if beauty > best then best = beauty end
				end
			end
		end
	end
	return best
end

function Agents.noiseNear(world, agent)
	for _, ev in ipairs(world.events:since(world.tick - 2)) do
		if ev.kind == "speak" and (ev.volume or 0) >= 0.8 and ev.agent ~= agent.id then
			if Util.chebyshev(ev.x, ev.y, agent.x, agent.y) <= 3 then
				return true
			end
		end
	end
	return false
end

--------------------------------------------------------------------------------
-- Comfort
--------------------------------------------------------------------------------

-- Returns a list of { id, label, delta, severity } contributions.
function Agents.comfortFactors(world, agent)
	local env = world.env
	local factors = {}
	local function add(id, label, delta, severity)
		factors[#factors + 1] = { id = id, label = label, delta = Util.round(delta, 1), severity = severity or 0 }
	end

	add("base", "alive and standing", 55, 0)

	local sheltered = Agents.sheltered(world, agent)
	if sheltered then
		add("shelter", "sheltered indoors", 20, 0)
	end

	local shade = Agents.shade(world, agent)
	if shade > 0 then
		add("shade", "shade from the sun", 5 * shade, 0)
	end

	local felt = env:feltTemperature(agent.wetness, sheltered)
	if felt < 2 then
		add("freezing", "freezing cold", -22, 3)
	elseif felt < 10 then
		add("cold", "cold air", -10, 2)
	elseif felt > 30 then
		add("heat", "stifling heat", -8, 2)
	end

	if agent.wetness > 0.2 then
		add("wet", "soaked through", -14 * agent.wetness, 2)
	end

	if agent.energy < 25 then
		add("hungry", "very hungry", -12, 2)
	elseif agent.energy < 50 then
		add("peckish", "peckish", -4, 1)
	end

	if agent.hydration < 25 then
		add("thirsty", "parched", -12, 2)
	elseif agent.hydration < 50 then
		add("dry", "dry throat", -3, 1)
	end

	local light = env:lightAt(world, agent.x, agent.y)
	if light < 0.18 and not sheltered then
		add("dark", "fear of the dark", -10, 2)
	end

	if (agent.hurt or 0) > 0 then
		add("hurt", "a fresh wound", -8, 3)
	end

	local beauty = Agents.beautyNear(world, agent)
	if beauty > 0 then
		add("beauty", "something beautiful nearby", 3 * math.min(beauty, 3) / 3, 0)
	end

	if Agents.noiseNear(world, agent) then
		add("noise", "a startling shout", -5, 1)
	end

	return factors
end

function Agents.comfortTarget(world, agent)
	local total = 0
	for _, f in ipairs(Agents.comfortFactors(world, agent)) do
		total += f.delta
	end
	return Util.clamp(total, 0, 100)
end

function Agents.statusFor(comfort, health)
	if health <= 25 then return "failing" end
	if comfort >= 85 then return "rested" end
	if comfort >= 65 then return "comfortable" end
	if comfort >= 45 then return "uneasy" end
	if comfort >= 25 then return "distressed" end
	return "miserable"
end

--------------------------------------------------------------------------------
-- Per-tick passive simulation
--------------------------------------------------------------------------------

function Agents.passive(world, agent)
	local env = world.env
	local sheltered = Agents.sheltered(world, agent)
	local cover = Agents.cover(world, agent)

	-- Wetness from rain and snow, drying in shelter and sunshine (and, 18 Dec 2026, faster whenever it is not
	-- raining or snowing: before, a soaked body stayed damp for a world day).
	local exposure = 1 - cover
	local wetGain = env.rain * 0.012 * exposure + env.snow * 0.006 * exposure
	local heat = Fire.heatAt(world, agent.x, agent.y)
	local dryRate = 0.003 + 0.02 * cover + env.sun * 0.006 + ((env.rain == 0 and env.snow == 0) and 0.007 or 0)
		+ 0.004 * heat                -- beside a fire wet skin dries fast
	agent.wetness = Util.clamp(agent.wetness + wetGain - dryRate, 0, 1)

	agent.energy = Util.clamp(agent.energy - 0.02, 0, 100)
	agent.hydration = Util.clamp(agent.hydration - 0.035, 0, 100)
	if agent.profile == "physical" then
		Agents.digest(agent)
		Agents.takeUpWater(agent)
	end

	agent.factors = Agents.comfortFactors(world, agent)
	local target = Agents.comfortTarget(world, agent)
	agent.comfort = Util.clamp(agent.comfort + (target - agent.comfort) * 0.08, 0, 100)

	agent.exertion = (agent.exertion or 0) * 0.95
	local felt = env:feltTemperature(agent.wetness, sheltered, cover) + heat + Agents.bodyHeat(world, agent)
	agent.warmth = Util.clamp((felt + 10) / 30, 0, 1)

	if agent.profile == "physical" then
		-- A physical body's health follows physical conditions only, not the world's judgement of comfort:
		-- thirst run dry, freezing while wet, no energy left; it mends when watered, fed and warm.
		if agent.hydration <= 0 then
			agent.health -= 0.05
		elseif felt < 1 and agent.wetness > 0.5 then
			agent.health -= 0.05
		elseif agent.energy <= 0 then
			agent.health -= 0.02
		elseif agent.hydration > 30 and agent.energy > 30 and agent.warmth > 0.3 then
			agent.health += 0.06       -- (18 Dec 2026) mends three times as fast, whenever its needs are met
		end
	elseif agent.comfort < 12 then
		agent.health -= 0.05
	elseif felt < 1 and agent.wetness > 0.5 then
		agent.health -= 0.05
	elseif agent.energy <= 0 then
		agent.health -= 0.02
	elseif agent.comfort > 85 and agent.hydration > 50 and agent.energy > 50 then
		agent.health += 0.02
	end
	local here = world:cell(agent.x, agent.y)
	if here and (here.fire or 0) > 0 then             -- standing in a fire burns
		agent.health -= Fire.HURT * Fire.strength(here)
		agent.hurt = math.min(3, (agent.hurt or 0) + 0.2)
	end
	agent.health = Util.clamp(agent.health, agent.profile == "physical" and Agents.PHYSICAL_FLOOR or 0, 100)

	agent.hurt = math.max(0, (agent.hurt or 0) - 0.01)
	agent.status = Agents.statusFor(agent.comfort, agent.health)

	if agent.health <= 0 and agent.alive then
		agent.alive = false
		world:emit({
			kind = "death",
			x = agent.x,
			y = agent.y,
			agent = agent.id,
			loud = 0.6,
			text = agent.name .. " collapses",
		})
	end
end

-- A physical body suffers but does not die: its health falls no lower than this. Thirst, hunger, cold and wounds
-- still hurt and keep pressing, and one life goes on (ELEMER's lives are one continuous life, as on Mesa Island).
Agents.PHYSICAL_FLOOR = 1

function Agents.damage(world, agent, amount, cause)
	agent.health = Util.clamp(agent.health - amount, agent.profile == "physical" and Agents.PHYSICAL_FLOOR or 0, 100)
	agent.hurt = (agent.hurt or 0) + 1
	world:emit({
		kind = "damage",
		x = agent.x,
		y = agent.y,
		agent = agent.id,
		loud = 0.4,
		text = cause or "hurt",
	})
	if agent.health <= 0 then
		agent.alive = false
	end
end

--------------------------------------------------------------------------------
-- Serialization
--------------------------------------------------------------------------------

function Agents.toTable(agent)
	local wear = {}
	for k, v in pairs(agent.toolWear) do wear[k] = v end
	local hands = {}
	for i, item in ipairs(agent.hands) do hands[i] = item end
	return {
		id = agent.id,
		name = agent.name,
		colorIndex = agent.colorIndex,
		x = agent.x,
		y = agent.y,
		facing = agent.facing,
		energy = agent.energy,
		hydration = agent.hydration,
		stomach = agent.stomach,
		gutwater = agent.gutwater,
		reserve = agent.reserve,
		comfort = agent.comfort,
		health = agent.health,
		wetness = agent.wetness,
		warmth = agent.warmth,
		hurt = agent.hurt,
		hands = hands,
		handLimit = agent.handLimit,
		toolWear = wear,
		lastMeal = agent.lastMeal,
		lastSpeech = agent.lastSpeech,
		alive = agent.alive,
		joinedAt = agent.joinedAt,
		actions = agent.actions,
		lastSenseTick = agent.lastSenseTick,
		spawnX = agent.spawnX,
		spawnY = agent.spawnY,
		wander = agent.wander == true,
		roamIn = agent.roamIn or 0,
		profile = agent.profile or "words",
		lastOk = agent.lastOk,
		lastOkTick = agent.lastOkTick,
	}
end

function Agents.fromTable(tbl)
	local agent = Agents.new(tbl.id, tbl)
	agent.colorIndex = tbl.colorIndex or 1
	agent.energy = tbl.energy or 100
	agent.hydration = tbl.hydration or 100
	agent.comfort = tbl.comfort or 70
	agent.health = tbl.health or 100
	agent.wetness = tbl.wetness or 0
	agent.warmth = tbl.warmth or 1
	agent.hurt = tbl.hurt or 0
	agent.hands = tbl.hands or {}
	agent.handLimit = tbl.handLimit or HAND_LIMIT
	agent.toolWear = tbl.toolWear or {}
	agent.lastMeal = tbl.lastMeal
	agent.lastSpeech = tbl.lastSpeech
	agent.alive = tbl.alive ~= false
	agent.joinedAt = tbl.joinedAt or 0
	agent.actions = tbl.actions or 0
	agent.lastSenseTick = tbl.lastSenseTick or 0
	agent.spawnX = tbl.spawnX or agent.x
	agent.spawnY = tbl.spawnY or agent.y
	agent.wander = tbl.wander == true
	agent.roamIn = tbl.roamIn or 0
	agent.profile = tbl.profile == "physical" and "physical" or "words"
	agent.stomach = tbl.stomach or 0.6
	agent.gutwater = tbl.gutwater or 0
	agent.reserve = tbl.reserve or 0.5
	agent.lastOk = tbl.lastOk
	agent.lastOkTick = tbl.lastOkTick
	return agent
end

function Agents.summary(agent)
	return string.format(
		"%s at (%d,%d) %s | energy %.0f hydration %.0f comfort %.0f health %.0f | %s",
		agent.name, agent.x, agent.y, agent.facing,
		agent.energy, agent.hydration, agent.comfort, agent.health,
		table.concat(agent.hands, ", ")
	)
end

return Agents
