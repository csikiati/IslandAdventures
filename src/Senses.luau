--!nonstrict
-- Clawfield :: senses.
--
-- Sight is a lit, line-of-sight limited radius. Hearing is a radius shaped by
-- wind and weather, fed by the event log. Touch is the four neighbouring cells
-- plus whatever is in your hands. Taste is the memory of the last meal.
-- Comfort is a weighted sum of physical and emotional factors.

local Util = require("./Util")
local Elements = require("./Elements")
local Agents = require("./Agents")
local Env = require("./Environment")
local Fire = require("./Fire")

local Senses = {}

local SIGHT_BASE = 1.5
local SIGHT_SCALE = 7.5
local SIGHT_MAX = 12

local TOUCH_DIRS = { "north", "east", "south", "west" }

local TEMP_OFFSET = {
	water = -5,
	rock = -2,
	snow = -8,
	house = 5,
	hollow = 2,
	tree = -1,
	grass = 0,
	dirt = 0,
	flower = 0,
	sculpture = -2,
}

local function round1(v)
	return Util.round(v, 1)
end

--------------------------------------------------------------------------------
-- Sight
--------------------------------------------------------------------------------

local function lineOfSight(world, agent, x, y)
	local clear = true
	Util.bresenham(agent.x, agent.y, x, y, function(cx, cy)
		if (cx == agent.x and cy == agent.y) or (cx == x and cy == y) then
			return true
		end
		local cell = world:cell(cx, cy)
		if cell and cell.structure then
			local def = Elements.get(cell.structure)
			if def and def.opaque then
				clear = false
				return false
			end
		end
		return true
	end)
	return clear
end

Senses.lineOfSight = lineOfSight

function Senses.sightRadius(world, agent, opts)
	local env = world.env
	local weatherFactor = Env.WEATHER_SIGHT[env.weather] or 1
	local localLight = env:lightAt(world, agent.x, agent.y)
	local effectiveLight = math.max(env.light, localLight * 0.8)
	local radius = math.floor(SIGHT_BASE + SIGHT_SCALE * effectiveLight * weatherFactor)
	local cap = (opts and opts.radius) or SIGHT_MAX
	return Util.clamp(radius, 1, cap)
end

function Senses.sight(world, agent, opts)
	opts = opts or {}
	local env = world.env
	local radius = Senses.sightRadius(world, agent, opts)
	local cells = {}
	local others = {}
	local rows = {}
	local x1, y1 = agent.x - radius, agent.y - radius
	local x2, y2 = agent.x + radius, agent.y + radius

	for y = y1, y2 do
		local row = {}
		for x = x1, x2 do
			local dx, dy = x - agent.x, y - agent.y
			local dist = math.sqrt(dx * dx + dy * dy)
			local cell = world:cell(x, y)
			local glyph = " "
			if cell and dist <= radius + 0.35 then
				local light = env:lightAt(world, x, y)
				local visible = lineOfSight(world, agent, x, y)
				if visible and (light >= 0.09 or dist <= 1.5) then
					glyph = Elements.glyph(cell.terrain)
					local entry = {
						x = x,
						y = y,
						d = round1(dist),
						terrain = cell.terrain,
						light = Util.round(light, 2),
					}
					if cell.structure then
						entry.structure = cell.structure
						glyph = Elements.glyph(cell.structure)
						if (cell.growth or 0) < 1 and cell.structure ~= "tree" then
							entry.growth = Util.round(cell.growth or 0, 2)
						end
						if cell.structure == "tree" then
							entry.apples = cell.fruit or 0
						end
					end
					if world:puddleAt(x, y) then entry.puddle = true end        -- water stands here: one can drink
					if (cell.fire or 0) > 0 then
						entry.fire = Util.round(Fire.strength(cell), 2)     -- a fire burns here (0..1 strength)
					end
					if #cell.items > 0 then
						entry.items = {}
						for _, item in ipairs(cell.items) do
							entry.items[#entry.items + 1] = item
						end
						glyph = Elements.glyph(cell.items[#cell.items])
					end
					if cell.snow > 0.05 then entry.snow = Util.round(cell.snow, 2) end
					local other = world:agentAt(x, y)
					if other then
						entry.agents = { other.name }
						glyph = "@"
						if other.id ~= agent.id then
							others[#others + 1] = {
								id = other.id,
								name = other.name,
								x = x,
								y = y,
								dir = Util.dirName(dx, dy),
								d = round1(dist),
							}
						end
					end
					cells[#cells + 1] = entry
				end
			end
			if dx == 0 and dy == 0 then
				row[#row + 1] = "@"
			else
				row[#row + 1] = glyph
			end
		end
		rows[#rows + 1] = table.concat(row)
	end

	return {
		radius = radius,
		light = Util.round(env.light, 2),
		bounds = { x1 = x1, y1 = y1, x2 = x2, y2 = y2 },
		ascii = table.concat(rows, "\n"),
		cells = cells,
		agents = others,
	}
end

--------------------------------------------------------------------------------
-- Hearing
--------------------------------------------------------------------------------

local function windFactor(env, dx, dy)
	local wdx, wdy = env:windVector()
	local len = math.sqrt(dx * dx + dy * dy)
	if len == 0 or (wdx == 0 and wdy == 0) then return 1 end
	-- Sound travels from source to listener: (-dx, -dy).
	local dot = ((-dx) * wdx + (-dy) * wdy) / (len * math.sqrt(wdx * wdx + wdy * wdy))
	return Util.clamp(1 + 0.45 * dot * env.windStrength, 0.55, 1.6)
end

function Senses.hearing(world, agent)
	local env = world.env
	local mask = Env.WEATHER_SOUND[env.weather] or 1
	local sounds = {}

	for _, ev in ipairs(world.events:since(world.tick - 2)) do
		local loud = ev.loud or 0
		if loud > 0 and ev.agent ~= agent.id then
			local dx, dy = ev.x - agent.x, ev.y - agent.y
			local dist = math.sqrt(dx * dx + dy * dy)
			local baseRange = ev.range or (2 + 10 * loud)
			local range = baseRange * windFactor(env, dx, dy) * mask
			if dist <= range * 1.7 then
				local clear = dist <= range
				local sound = {
					tick = ev.tick,
					kind = ev.kind,
					from = ev.agent,
					dir = Util.dirName(dx, dy),
					dist = round1(dist),
					clarity = clear and "clear" or "faint",
				}
				if ev.text then
					sound.text = clear and ev.text or "indistinct speech"
				end
				if ev.kind == "speak" then
					sound.voice = ev.volume and ev.volume >= 0.8 and "shout" or (ev.volume and ev.volume <= 0.4 and "whisper" or "talk")
				end
				sounds[#sounds + 1] = sound
			end
		end
	end

	if env.rain > 0.15 then
		sounds[#sounds + 1] = { kind = "weather", clarity = "ambient", text = "rain patters on leaves and soil" }
	end
	if env.snow > 0.15 then
		sounds[#sounds + 1] = { kind = "weather", clarity = "ambient", text = "snow muffles every sound" }
	end
	if env.windStrength > 0.45 then
		sounds[#sounds + 1] = {
			kind = "weather",
			clarity = "ambient",
			dir = env.windDir,
			text = "wind rustles through the meadow",
		}
	end
	if env.weather == "sunshine" and env.phase == "day" then
		sounds[#sounds + 1] = { kind = "nature", clarity = "ambient", text = "insects hum in the warm air" }
	end
	for _, c in ipairs(Fire.crackles(world, agent.x, agent.y, 7)) do
		if c.level > 0.005 then
			sounds[#sounds + 1] = {
				kind = "fire",
				clarity = c.dist <= 3 and "clear" or "faint",
				dir = c.dist > 0 and Util.dirName(c.dx, c.dy) or nil,
				dist = Util.round(c.dist, 1),
				text = "a fire crackles",
			}
		end
	end

	return { sounds = sounds }
end

--------------------------------------------------------------------------------
-- Touch
--------------------------------------------------------------------------------

local function touchOf(id)
	local def = Elements.get(id)
	return def and def.touch or nil
end

function Senses.touch(world, agent)
	local env = world.env
	local result = { cells = {}, hands = {} }

	local function inspect(x, y, where)
		local cell = world:cell(x, y)
		if not cell then return end
		local entry = {
			where = where,
			x = x,
			y = y,
			terrain = cell.terrain,
		}
		local terrainTouch = touchOf(cell.terrain)
		if terrainTouch then
			entry.texture = terrainTouch.texture
			entry.soft = terrainTouch.soft or false
		end
		local offset = TEMP_OFFSET[cell.terrain] or 0
		if cell.structure then
			entry.structure = cell.structure
			local st = touchOf(cell.structure)
			if st then
				entry.structureTexture = st.texture
				entry.sharp = st.sharp or false
				entry.soft = st.soft or entry.soft
			end
			offset += TEMP_OFFSET[cell.structure] or 0
		end
		if #cell.items > 0 then
			entry.items = {}
			for _, item in ipairs(cell.items) do
				local it = touchOf(item)
				entry.items[#entry.items + 1] = {
					item = item,
					texture = it and it.texture or "unknown",
					sharp = it and it.sharp or false,
				}
			end
		end
		if cell.snow > 0.1 then
			offset += TEMP_OFFSET.snow * cell.snow
			entry.snow = Util.round(cell.snow, 2)
		end
		if (cell.fire or 0) > 0 then
			offset += 40 * Fire.strength(cell)                   -- a fire burns here
			entry.fire = true
		end
		entry.temperature = round1(env.temperature + offset)
		result.cells[#result.cells + 1] = entry
	end

	inspect(agent.x, agent.y, "here")
	for _, dir in ipairs(TOUCH_DIRS) do
		local dx, dy = Util.delta(dir)
		inspect(agent.x + dx, agent.y + dy, dir)
	end

	for _, item in ipairs(agent.hands) do
		local it = touchOf(item)
		result.hands[#result.hands + 1] = {
			item = item,
			texture = it and it.texture or "unknown",
			temperature = it and it.temperature or "neutral",
			sharp = it and it.sharp or false,
			soft = it and it.soft or false,
		}
	end

	return result
end

--------------------------------------------------------------------------------
-- Taste, comfort, discomfort
--------------------------------------------------------------------------------

function Senses.taste(agent)
	if not agent.lastMeal then
		return { note = "nothing recent; your mouth is dry" }
	end
	return agent.lastMeal
end

function Senses.comfort(world, agent)
	local factors = Agents.comfortFactors(world, agent)
	local total = 0
	for _, f in ipairs(factors) do total += f.delta end
	return {
		value = round1(agent.comfort),
		target = round1(Util.clamp(total, 0, 100)),
		status = agent.status,
		factors = factors,
	}
end

function Senses.discomfort(world, agent)
	local factors = Agents.comfortFactors(world, agent)
	local bad = {}
	for _, f in ipairs(factors) do
		if f.delta < 0 then bad[#bad + 1] = f end
	end
	table.sort(bad, function(a, b)
		if a.severity ~= b.severity then return a.severity > b.severity end
		return a.delta < b.delta
	end)
	return { sources = bad }
end

--------------------------------------------------------------------------------
-- Composite perception
--------------------------------------------------------------------------------

function Senses.perceive(world, agent, opts)
	opts = opts or {}
	local since = agent.lastSenseTick or (world.tick - 10)
	local events = world.events:since(since, { limit = opts.eventLimit or 25 })
	agent.lastSenseTick = world.tick
	return {
		sight = Senses.sight(world, agent, opts),
		hearing = Senses.hearing(world, agent),
		touch = Senses.touch(world, agent),
		taste = Senses.taste(agent),
		comfort = Senses.comfort(world, agent),
		discomfort = Senses.discomfort(world, agent),
		events = events,
	}
end

function Senses.describeCell(world, x, y)
	local cell = world:cell(x, y)
	if not cell then return "the edge of the world" end
	local parts = { Elements.name(cell.terrain) }
	if world:puddleAt(x, y) then parts[1] = parts[1] .. " under a puddle" end
	if cell.structure then
		local text = Elements.name(cell.structure)
		if cell.structure == "tree" then
			text = text .. " (" .. tostring(cell.fruit or 0) .. " apples)"
		end
		parts[#parts + 1] = text
	end
	if #cell.items > 0 then
		local names = {}
		for _, item in ipairs(cell.items) do names[#names + 1] = Elements.name(item) end
		parts[#parts + 1] = "holding " .. table.concat(names, ", ")
	end
	return table.concat(parts, " with ")
end

return Senses
