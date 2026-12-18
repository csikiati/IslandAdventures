--!strict
-- Clawfield :: fire (18 Dec 2026).
--
-- Sticks fall from trees in the wind and lie about as dry fuel. In a storm, lightning now and then sets a heap of
-- sticks burning. A fire burns its fuel down; it takes the next stick lying in its own cell or beside it, so a stick
-- dropped next to a fire feeds it, and a strong fire catches sticks lying beside it (never grass, never a tree).
-- Rain dampens it; heavy rain puts it out. Anyone can take a burning brand from a fire and drop it on the ground
-- ahead to start a fire there; a brand in hand burns out on its own.
--
-- Near a fire the air is warmer (felt), wet skin dries fast, the dark is lit, and it crackles. Standing in it hurts.

local Util = require("./Util")

local Fire = {}

Fire.STICK_FUEL = 180          -- ticks of burning in one stick
Fire.MAX = 600                 -- the most fuel a fire holds
Fire.LOW = 60                  -- below this a fire takes the next stick within reach
Fire.CATCH = 240               -- above this a fire may catch sticks lying beside it
Fire.BRAND_FUEL = 30           -- what taking a brand costs the fire
Fire.BRAND_TICKS = 90          -- how long a brand burns in hand
Fire.BRAND_STARTS = 40         -- a dropped brand burns this long on its own
Fire.STICK_FALL = 0.0004       -- chance per tree per tick (times 0.5 + wind) that a stick falls
Fire.STICK_ROT = 1 / 8000      -- a loose stick rots away in about 13 world days
Fire.LIGHTNING = 0.04          -- chance per storm tick (times its strength) of a strike on a heap of sticks
Fire.DRY_LIGHTNING = 0.005     -- and per tick of a hot summer day (sunshine, strong): dry lightning
Fire.HEAT = { 10, 5 }          -- degrees felt at distance 0-1 and 2, at full strength
Fire.HURT = 0.3                -- health lost per tick standing in a fire

local SIDES = { { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 } }

local function key(world, x, y)
	return (y - 1) * world.width + x
end

-- The burning cells, kept as a set of cell keys (rebuilt from the cells after a restore).
function Fire.burning(world)
	local fires = world.fires
	if not fires then
		fires = {}
		for y = 1, world.height do
			for x = 1, world.width do
				local cell = world:cell(x, y)
				if cell and (cell.fire or 0) > 0 then fires[key(world, x, y)] = true end
			end
		end
		world.fires = fires
	end
	return fires
end

local function cellOf(world, k)
	local x = (k - 1) % world.width + 1
	local y = (k - 1) // world.width + 1
	return x, y, world:cell(x, y)
end

-- Can a fire burn here? On open ground only: never in water, never where something stands.
function Fire.canBurn(world, x, y)
	local cell = world:cell(x, y)
	return cell ~= nil and cell.structure == nil and cell.terrain ~= "water" and world:isGround(x, y)
end

function Fire.ignite(world, x, y, fuel)
	if not Fire.canBurn(world, x, y) then return false end
	local cell = world:cell(x, y)
	cell.fire = math.min(Fire.MAX, math.max(cell.fire or 0, fuel))
	Fire.burning(world)[key(world, x, y)] = true
	return true
end

local function takeStick(cell)
	local at = table.find(cell.items, "stick")
	if at then
		table.remove(cell.items, at)
		return true
	end
	return false
end

-- Strength of the fire in a cell, 0..1.
function Fire.strength(cell)
	return Util.clamp((cell and cell.fire or 0) / Fire.LOW, 0, 1)
end

function Fire.step(world)
	local env = world.env
	local rng = world.rng
	local fires = Fire.burning(world)
	local out = {}
	for k in pairs(fires) do
		local x, y, cell = cellOf(world, k)
		local fire = (cell.fire or 0) - 1 - env.rain - env.snow
		if fire < Fire.LOW then
			if takeStick(cell) then
				fire += Fire.STICK_FUEL
			else
				for _, d in ipairs(SIDES) do
					local side = world:cell(x + d[1], y + d[2])
					if side and takeStick(side) then
						fire += Fire.STICK_FUEL
						break
					end
				end
			end
		end
		if fire > Fire.CATCH and rng:chance(0.01) then
			local d = SIDES[rng:int(1, 4)]
			local sx, sy = x + d[1], y + d[2]
			local side = world:cell(sx, sy)
			if side and (side.fire or 0) <= 0 and table.find(side.items, "stick") and Fire.canBurn(world, sx, sy) then
				takeStick(side)
				out[#out + 1] = { sx, sy }
			end
		end
		if fire <= 0 then
			cell.fire = nil
			fires[k] = nil
			world:emit({ kind = "decay", x = x, y = y, loud = 0.05, text = "a fire goes out" })
		else
			cell.fire = math.min(Fire.MAX, fire)
		end
	end
	for _, c in ipairs(out) do Fire.ignite(world, c[1], c[2], Fire.STICK_FUEL) end

	-- Lightning in a storm, on a heap of sticks somewhere.
	local strike = (env.weather == "storm" and rng:chance(Fire.LIGHTNING * env.weatherIntensity))
		or (env.weather == "sunshine" and env:season() == "summer" and env.phase == "day"
			and rng:chance(Fire.DRY_LIGHTNING * env.weatherIntensity))
	if strike then
		for _ = 1, 200 do
			local x, y = rng:int(1, world.width), rng:int(1, world.height)
			local cell = world:cell(x, y)
			if cell and table.find(cell.items, "stick") and Fire.canBurn(world, x, y) then
				takeStick(cell)
				Fire.ignite(world, x, y, Fire.STICK_FUEL)
				world:emit({ kind = "weather", x = x, y = y, loud = 1, range = 40, text = "lightning strikes; something catches fire" })
				break
			end
		end
	end

	-- Brands burn down in hand.
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent and table.find(agent.hands, "brand") then
			agent.brandLeft = (agent.brandLeft or Fire.BRAND_TICKS) - 1 - 3 * env.rain
			if agent.brandLeft <= 0 then
				table.remove(agent.hands, table.find(agent.hands, "brand"))
				agent.brandLeft = nil
			end
		end
	end
end

-- A stick falls from a tree at (x, y), onto open ground beside it.
function Fire.dropStick(world, x, y)
	local rng = world.rng
	local start = rng:int(1, 4)
	for i = 0, 3 do
		local d = SIDES[(start + i - 1) % 4 + 1]
		local nx, ny = x + d[1], y + d[2]
		local cell = world:cell(nx, ny)
		if cell and world:isGround(nx, ny) and not cell.structure and #cell.items < 4 then
			cell.items[#cell.items + 1] = "stick"
			return true
		end
	end
	return false
end

-- The nearest fire (Chebyshev distance up to `reach`) and its strength, or nil.
local function nearest(world, x, y, reach)
	local fires = Fire.burning(world)
	if next(fires) == nil then return nil, 0 end
	local best, bestS = nil, 0
	for dy = -reach, reach do
		for dx = -reach, reach do
			local cell = world:cell(x + dx, y + dy)
			if cell and (cell.fire or 0) > 0 then
				local d = math.max(math.abs(dx), math.abs(dy))
				if best == nil or d < best or (d == best and Fire.strength(cell) > bestS) then
					best, bestS = d, Fire.strength(cell)
				end
			end
		end
	end
	return best, bestS
end

-- Degrees of warmth a fire adds at (x, y).
function Fire.heatAt(world, x, y)
	local d, s = nearest(world, x, y, 2)
	if not d then return 0 end
	return (d <= 1 and Fire.HEAT[1] or Fire.HEAT[2]) * s
end

-- Light a fire casts at (x, y), 0..1.
function Fire.lightAt(world, x, y)
	local d, s = nearest(world, x, y, 4)
	if not d then return 0 end
	return 0.9 * s * (1 - d / 5)
end

-- The fires a body hears (as sounds in its own frame), within `range` cells.
function Fire.crackles(world, x, y, range)
	local out = {}
	for k in pairs(Fire.burning(world)) do
		local fx, fy, cell = cellOf(world, k)
		local dx, dy = fx - x, fy - y
		local dist = math.sqrt(dx * dx + dy * dy)
		if dist <= range then
			out[#out + 1] = { dx = dx, dy = dy, dist = dist, level = 0.35 * Fire.strength(cell) * (1 - dist / (range + 1)) }
		end
	end
	return out
end

return Fire
