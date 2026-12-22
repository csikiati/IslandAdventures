--!nonstrict
-- Clawfield :: the world.
--
-- A 100x100 board. Cells hold terrain, a structure and loose items; agents
-- stand on cells. The world owns time, weather, the RNG, the event log and the
-- snapshot format. It is pure Luau: the HTTP host is a thin shell on top.

local Util = require("./Util")
local Rng = require("./Rng")
local Json = require("./Json")
local Elements = require("./Elements")
local Theme = require("./Theme")
local Events = require("./Events")
local Environment = require("./Environment")
local Agents = require("./Agents")
local Physics = require("./Physics")
local Fire = require("./Fire")
local Senses = require("./Senses")
local Actions = require("./Actions")

local World = {}
World.__index = World

World.FORMAT = "clawfield/1"
World.DEFAULT_WIDTH = 100
World.DEFAULT_HEIGHT = 100

function World.newCell()
	return {
		terrain = "grass",
		structure = nil,
		items = {},
		moisture = 0.4,
		snow = 0,
		growth = 0,
		variant = nil,
		fruit = 0,
		work = 0,
		polish = 0,
		trample = 0,
		age = 0,
		blueprint = nil,
	}
end

function World.new(opts)
	opts = opts or {}
	local width = opts.width or World.DEFAULT_WIDTH
	local height = opts.height or World.DEFAULT_HEIGHT
	local self = setmetatable({}, World)
	self.width = width
	self.height = height
	self.seed = opts.seed or 1
	self.name = opts.name or "clawfield"
	self.scenario = opts.scenario or "meadow"
	self.rng = Rng.new(self.seed)
	self.tick = opts.tick or 180
	self.theme = Theme.new(opts.palette or "meadow", opts.colors)
	self.events = Events.new(opts.eventLimit or 400)
	self.cells = {}
	for i = 1, width * height do
		self.cells[i] = World.newCell()
	end
	self.agents = {}
	self.agentOrder = {}
	self.occupancy = {}
	self.sessions = {}
	self.nextAgentId = 1
	self.coop = { lift = {} }
	self.env = Environment.new(self.rng, { tick = self.tick })
	self.dirty = true
	return self
end

--------------------------------------------------------------------------------
-- Grid
--------------------------------------------------------------------------------

function World:index(x, y)
	return (y - 1) * self.width + x
end

function World:coords(i)
	local x = (i - 1) % self.width + 1
	local y = math.floor((i - 1) / self.width) + 1
	return x, y
end

function World:inside(x, y)
	return x >= 1 and y >= 1 and x <= self.width and y <= self.height
end

function World:cell(x, y)
	if not self:inside(x, y) then return nil end
	return self.cells[self:index(x, y)]
end

function World:cellKey(x, y)
	return x .. "," .. y
end

function World:agentAt(x, y)
	local id = self.occupancy[self:cellKey(x, y)]
	if not id then return nil end
	return self.agents[id]
end

-- (22 Dec 2026) Puddles stand in dips: one cell in World.DIPS of the ground, fixed by the world's seed. Before, any soaked
-- cell could be drunk from and looked like any other, so in rain a drink worked almost anywhere with no water to be
-- seen, and ELEMER's bodies learned "drink when it rains" and went thirsty beside springs. Now water that can be drunk
-- can be seen: a dip that holds a puddle looks and feels like water.
World.DIPS = 25
World.PUDDLE = 0.85            -- a dip this wet holds a puddle

function World:isDip(x, y)
	local dips = self.dips
	if not dips then
		dips = {}
		local h = (self.seed * 7919 + 104729) % 2147483647
		for i = 1, self.width * self.height do
			h = (h * 48271) % 2147483647          -- a stream of its own: the world's dice are not touched
			dips[i] = h % World.DIPS == 0
		end
		self.dips = dips
	end
	return dips[self:index(x, y)] == true
end

-- Does a puddle stand here? Bare or grassy ground, nothing solid on it, no fire.
function World:puddleAt(x, y)
	local cell = self:cell(x, y)
	return cell ~= nil and (cell.moisture or 0) >= World.PUDDLE and (cell.terrain == "grass" or cell.terrain == "dirt")
		and cell.structure == nil and (cell.fire or 0) <= 0 and self:isDip(x, y)
end

-- Ground a body can stand on (agents aside).
function World:isGround(x, y)
	local cell = self:cell(x, y)
	if not cell then return false end
	local terrain = Elements.get(cell.terrain)
	if not terrain or not terrain.walkable then return false end
	if cell.structure and not Elements.get(cell.structure).walkable then return false end
	return true
end

-- (17 Dec 2026) Would the ground stay in one piece if (x, y) stopped being ground? Spreading water and growing trees
-- ask before they close a cell, so no patch of land is ever cut off: ELEMER's bodies got stuck for good on small
-- islands. Only the cell's own ground neighbours need to stay connected to each other.
function World:keepsGroundWhole(x, y)
	local starts = {}
	for _, dir in ipairs({ "north", "east", "south", "west" }) do
		local dx, dy = Util.delta(dir)
		if self:isGround(x + dx, y + dy) then starts[#starts + 1] = { x + dx, y + dy } end
	end
	if #starts <= 1 then return true end
	local W = self.width
	local function key(cx, cy) return (cy - 1) * W + cx end
	local want = {}
	for i = 2, #starts do want[key(starts[i][1], starts[i][2])] = true end
	local left = #starts - 1
	local seen = { [key(x, y)] = true, [key(starts[1][1], starts[1][2])] = true }
	local queue, head = { starts[1] }, 1
	while head <= #queue do
		local c = queue[head]
		head += 1
		for _, dir in ipairs({ "north", "east", "south", "west" }) do
			local dx, dy = Util.delta(dir)
			local nx, ny = c[1] + dx, c[2] + dy
			local k = key(nx, ny)
			if not seen[k] and nx >= 1 and ny >= 1 and nx <= W and ny <= self.height and self:isGround(nx, ny) then
				seen[k] = true
				if want[k] then
					left -= 1
					if left == 0 then return true end
				end
				queue[#queue + 1] = { nx, ny }
			end
		end
	end
	return false
end

function World:isFree(x, y)
	local cell = self:cell(x, y)
	if not cell then return false end
	local terrain = Elements.get(cell.terrain)
	if not terrain or not terrain.walkable then return false end
	if cell.structure and not Elements.get(cell.structure).walkable then return false end
	if self.occupancy[self:cellKey(x, y)] then return false end
	return true
end

function World:findSpawn(cx, cy, radius)
	cx = Util.clamp(math.floor(cx or self.width / 2), 1, self.width)
	cy = Util.clamp(math.floor(cy or self.height / 2), 1, self.height)
	local maxRadius = math.max(radius or 0, self.width, self.height)
	for r = 0, maxRadius do
		for dy = -r, r do
			for dx = -r, r do
				if math.max(math.abs(dx), math.abs(dy)) == r then
					local x, y = cx + dx, cy + dy
					if self:isFree(x, y) then return x, y end
				end
			end
		end
	end
	return cx, cy
end

function World:moveAgent(agent, x, y)
	self.occupancy[self:cellKey(agent.x, agent.y)] = nil
	agent.x, agent.y = x, y
	self.occupancy[self:cellKey(x, y)] = agent.id
end

--------------------------------------------------------------------------------
-- Agents
--------------------------------------------------------------------------------

function World:spawnAgent(opts)
	opts = opts or {}
	local id = opts.id
	if not id then
		repeat
			id = "a" .. self.nextAgentId
			self.nextAgentId += 1
		until not self.agents[id]
	end

	local x, y = opts.x, opts.y
	if not (x and y) or not self:isFree(x, y) then
		x, y = self:findSpawn(x or self.width / 2, y or self.height / 2, 8)
	end

	local count = 0
	for _ in pairs(self.agents) do count += 1 end
	local name = opts.name or ("agent" .. (count + 1))
	if self:agentByName(name) then
		name = name .. "-" .. tostring(count + 1)
	end

	local agent = Agents.new(id, {
		name = name,
		x = x,
		y = y,
		facing = opts.facing,
		colorIndex = opts.colorIndex or (count + 1),
		wander = opts.wander,
		roamIn = opts.roamIn,
		profile = opts.profile,
	})
	agent.joinedAt = self.tick
	self.agents[id] = agent
	self.agentOrder[#self.agentOrder + 1] = id
	self.occupancy[self:cellKey(x, y)] = id
	return agent
end

function World:removeAgent(agentId)
	local agent = self.agents[agentId]
	if not agent then return false end
	self.occupancy[self:cellKey(agent.x, agent.y)] = nil
	self.agents[agentId] = nil
	for i, id in ipairs(self.agentOrder) do
		if id == agentId then
			table.remove(self.agentOrder, i)
			break
		end
	end
	return true
end

function World:agentByName(name)
	if name == nil then return nil end
	local lower = string.lower(tostring(name))
	for _, id in ipairs(self.agentOrder) do
		local agent = self.agents[id]
		if agent and (string.lower(agent.name) == lower or agent.id == name) then
			return agent
		end
	end
	return nil
end

function World:agentsNear(x, y, radius)
	local out = {}
	for _, id in ipairs(self.agentOrder) do
		local agent = self.agents[id]
		if agent and agent.alive and Util.chebyshev(x, y, agent.x, agent.y) <= radius then
			out[#out + 1] = agent
		end
	end
	return out
end

function World:agentCount()
	local n = 0
	for _, id in ipairs(self.agentOrder) do
		if self.agents[id] then n += 1 end
	end
	return n
end

--------------------------------------------------------------------------------
-- Items and events
--------------------------------------------------------------------------------

function World:dropItem(x, y, item)
	local cell = self:cell(x, y)
	if cell and #cell.items < 4 then
		cell.items[#cell.items + 1] = item
		return true, x, y
	end
	for _, dir in ipairs(Util.DIR_ORDER) do
		local dx, dy = Util.delta(dir)
		local other = self:cell(x + dx, y + dy)
		-- (17 Dec 2026) a thing that does not fit spills onto ground, never into water or onto a rock
		if other and #other.items < 4 and (self:isGround(x + dx, y + dy) or other.structure == "tree") then
			other.items[#other.items + 1] = item
			return true, x + dx, y + dy
		end
	end
	return false
end

function World:emit(ev)
	if ev.tick == nil then ev.tick = self.tick end
	if ev.x == nil then ev.x = math.floor(self.width / 2) end
	if ev.y == nil then ev.y = math.floor(self.height / 2) end
	return self.events:add(ev)
end

--------------------------------------------------------------------------------
-- Simulation
--------------------------------------------------------------------------------

function World:step(n)
	n = n or 1
	for _ = 1, n do
		self.tick += 1
		local changed = self.env:step()
		if changed then
			self:emit({
				kind = "weather",
				loud = 0.2,
				text = "the weather turns to " .. self.env.weather,
			})
		end
		Physics.step(self)
		Fire.step(self)
		for _, id in ipairs(self.agentOrder) do
			local agent = self.agents[id]
			if agent and agent.alive then
				Agents.passive(self, agent)
				if agent.alive and agent.wander then
					Actions.roam(self, agent)
				end
			end
		end
		self.events:prune(self.tick, 120)
	end
	self.dirty = true
	return self
end

function World:command(agentId, actionType, data)
	local agent = self.agents[agentId]
	if not agent then
		return { ok = false, message = "unknown agent '" .. tostring(agentId) .. "'" }
	end
	local result = Actions.run(self, agent, actionType, data)
	self.dirty = true
	return result
end

--------------------------------------------------------------------------------
-- Senses facade (kept here so Actions never depends on Senses)
--------------------------------------------------------------------------------

function World:look(agent)
	return Senses.sight(self, agent)
end

function World:listen(agent)
	return Senses.hearing(self, agent)
end

function World:feel(agent)
	return Senses.touch(self, agent)
end

function World:perceive(agent, opts)
	return Senses.perceive(self, agent, opts)
end

--------------------------------------------------------------------------------
-- Presentation helpers
--------------------------------------------------------------------------------

function World:applyTheme(tbl)
	return self.theme:apply(tbl)
end

function World:setColor(id, spec)
	if not Elements.exists(id) then return false, "unknown element '" .. tostring(id) .. "'" end
	return self.theme:set(id, spec)
end

function World:statistics()
	local stats = {
		tick = self.tick,
		agents = 0,
		alive = 0,
		terrain = {},
		structures = {},
		items = {},
	}
	for _, id in ipairs(Elements.list) do
		if Elements.hasLayer(id, "terrain") then stats.terrain[id] = 0 end
		if Elements.hasLayer(id, "structure") then stats.structures[id] = 0 end
		if Elements.hasLayer(id, "item") then stats.items[id] = 0 end
	end
	for _, cell in ipairs(self.cells) do
		stats.terrain[cell.terrain] = (stats.terrain[cell.terrain] or 0) + 1
		if cell.structure then
			stats.structures[cell.structure] = (stats.structures[cell.structure] or 0) + 1
		end
		for _, item in ipairs(cell.items) do
			stats.items[item] = (stats.items[item] or 0) + 1
		end
	end
	for _, id in ipairs(self.agentOrder) do
		local agent = self.agents[id]
		if agent then
			stats.agents += 1
			if agent.alive then stats.alive += 1 end
		end
	end
	return stats
end

--------------------------------------------------------------------------------
-- Snapshots
--------------------------------------------------------------------------------

function World:snapshot()
	local cells = {}
	for i, cell in ipairs(self.cells) do
		local c = {}
		if cell.terrain ~= "grass" then c.terrain = cell.terrain end
		if cell.structure then c.structure = cell.structure end
		if #cell.items > 0 then c.items = cell.items end
		if cell.moisture ~= 0.4 then c.moisture = cell.moisture end
		if cell.snow ~= 0 then c.snow = cell.snow end
		if cell.growth ~= 0 then c.growth = cell.growth end
		if cell.variant then c.variant = cell.variant end
		if cell.fruit ~= 0 then c.fruit = cell.fruit end
		if cell.flooded then c.flooded = true end
		if cell.spring then c.spring = true end
		if cell.fire then c.fire = cell.fire end
		if cell.work ~= 0 then c.work = cell.work end
		if cell.polish ~= 0 then c.polish = cell.polish end
		if cell.trample ~= 0 then c.trample = cell.trample end
		if cell.age ~= 0 then c.age = cell.age end
		if cell.blueprint then c.blueprint = cell.blueprint end
		cells[i] = c
	end

	local agents = {}
	for _, id in ipairs(self.agentOrder) do
		local agent = self.agents[id]
		if agent then agents[#agents + 1] = Agents.toTable(agent) end
	end

	local sessions = {}
	for token, id in pairs(self.sessions) do sessions[token] = id end

	local lift = {}
	for key, claim in pairs(self.coop.lift) do lift[key] = claim end

	return {
		format = World.FORMAT,
		name = self.name,
		scenario = self.scenario,
		width = self.width,
		height = self.height,
		seed = self.seed,
		tick = self.tick,
		rng = self.rng:save(),
		theme = self.theme:toTable(),
		env = self.env:toTable(),
		cells = cells,
		agents = agents,
		sessions = sessions,
		coop = { lift = lift },
		events = self.events:toTable(),
		nextAgentId = self.nextAgentId,
	}
end

function World.restore(snap)
	if type(snap) ~= "table" or snap.format ~= World.FORMAT then
		error("not a " .. World.FORMAT .. " snapshot")
	end
	if not snap.width or not snap.height then
		error("snapshot is missing its grid size")
	end
	local self = World.new({
		width = snap.width,
		height = snap.height,
		seed = snap.seed,
		name = snap.name,
		scenario = snap.scenario,
	})
	self.theme = Theme.fromTable(snap.theme)
	self.tick = snap.tick or 0
	self.rng:load(snap.rng or snap.seed or 1)
	self.env = Environment.fromTable(snap.env, self.rng)
	self.events = Events.fromTable(snap.events)
	self.nextAgentId = snap.nextAgentId or 1
	self.sessions = snap.sessions or {}
	self.coop = { lift = (snap.coop and snap.coop.lift) or {} }

	for i = 1, self.width * self.height do
		local src = snap.cells and snap.cells[i] or {}
		local cell = self.cells[i]
		cell.terrain = src.terrain or "grass"
		cell.structure = src.structure
		cell.items = src.items or {}
		cell.moisture = src.moisture or 0.4
		cell.snow = src.snow or 0
		cell.growth = src.growth or 0
		cell.variant = src.variant
		cell.fruit = src.fruit or 0
		cell.flooded = src.flooded
		cell.spring = src.spring
		cell.fire = src.fire
		cell.work = src.work or 0
		cell.polish = src.polish or 0
		cell.trample = src.trample or 0
		cell.age = src.age or 0
		cell.blueprint = src.blueprint
	end

	self.agents = {}
	self.agentOrder = {}
	self.occupancy = {}
	for _, t in ipairs(snap.agents or {}) do
		local agent = Agents.fromTable(t)
		self.agents[agent.id] = agent
		self.agentOrder[#self.agentOrder + 1] = agent.id
		self.occupancy[self:cellKey(agent.x, agent.y)] = agent.id
	end

	return self
end

function World:hash()
	return Util.fnv1a(Json.encode(self:snapshot()))
end

return World
