--!nonstrict
-- Clawfield :: world generation.
--
-- Deterministic value noise builds a meadow with a lake, woods and boulders.
-- Other scenarios are a village, an island and a bare arena for experiments.
-- Everything is driven by the world RNG, so the same seed gives the same map.

local Util = require("./Util")
local Elements = require("./Elements")

local Worldgen = {}
Worldgen.scenarios = {}

--------------------------------------------------------------------------------
-- Noise
--------------------------------------------------------------------------------

local function makePerm(rng)
	local perm = {}
	for i = 1, 256 do perm[i] = i end
	rng:shuffle(perm)
	for i = 1, 256 do perm[i + 256] = perm[i] end
	return perm
end

local function lattice(perm, x, y)
	local xi = ((x % 256) + 256) % 256
	local yi = ((y % 256) + 256) % 256
	local a = perm[xi + 1]
	local b = perm[((a + yi) % 256) + 1]
	return b / 255
end

local function noise(perm, x, y, scale)
	local fx, fy = x / scale, y / scale
	local x0, y0 = math.floor(fx), math.floor(fy)
	local tx, ty = fx - x0, fy - y0
	local sx, sy = Util.smooth(tx), Util.smooth(ty)
	local v00 = lattice(perm, x0, y0)
	local v10 = lattice(perm, x0 + 1, y0)
	local v01 = lattice(perm, x0, y0 + 1)
	local v11 = lattice(perm, x0 + 1, y0 + 1)
	return Util.lerp(Util.lerp(v00, v10, sx), Util.lerp(v01, v11, sx), sy)
end

local function fbm(perm, x, y, scale)
	return 0.6 * noise(perm, x, y, scale)
		+ 0.3 * noise(perm, x + 37, y + 91, scale * 0.5)
		+ 0.1 * noise(perm, x + 11, y + 53, scale * 0.25)
end

--------------------------------------------------------------------------------
-- Helpers
--------------------------------------------------------------------------------

local function center(world)
	return math.floor(world.width / 2), math.floor(world.height / 2)
end

function Worldgen.clearArea(world, cx, cy, radius)
	for y = cy - radius, cy + radius do
		for x = cx - radius, cx + radius do
			local cell = world:cell(x, y)
			if cell then
				cell.terrain = "grass"
				cell.structure = nil
				cell.items = {}
				cell.moisture = 0.5
				cell.snow = 0
				cell.growth = 0
				cell.variant = nil
				cell.fruit = 0
				cell.work = 0
				cell.polish = 0
				cell.trample = 0
				cell.age = 0
				cell.blueprint = nil
			end
		end
	end
end

function Worldgen.placeHouse(world, x, y)
	local cell = world:cell(x, y)
	if not cell then return false end
	cell.terrain = "grass"
	cell.structure = "house"
	cell.growth = 1
	cell.moisture = 0.4
	return true
end

function Worldgen.placeTree(world, x, y, fruit)
	local cell = world:cell(x, y)
	if not cell or cell.terrain ~= "grass" or cell.structure then return false end
	cell.structure = "tree"
	cell.growth = 1
	cell.fruit = fruit or 2
	return true
end

function Worldgen.placeFlower(world, x, y)
	local cell = world:cell(x, y)
	if not cell or cell.terrain ~= "grass" or cell.structure then return false end
	cell.structure = "flower"
	cell.growth = 1
	return true
end

function Worldgen.placeItem(world, x, y, item)
	local cell = world:cell(x, y)
	if not cell or cell.structure then return false end
	if not Elements.get(cell.terrain).walkable then return false end
	if #cell.items >= 4 then return false end
	cell.items[#cell.items + 1] = item
	return true
end

-- Put the starting tools and a little food around the spawn clearing.
function Worldgen.scatterItems(world, cx, cy, radius)
	local layout = {
		{ 2, 0, "axe" },
		{ -2, 0, "chisel" },
		{ 0, 2, "knife" },
		{ 3, 2, "seed" },
		{ -3, 2, "seed" },
		{ 3, -2, "seed" },
		{ 2, 3, "apple" },
		{ -2, 3, "apple" },
	}
	for _, entry in ipairs(layout) do
		local x, y = cx + entry[1], cy + entry[2]
		if world:inside(x, y) then
			Worldgen.placeItem(world, x, y, entry[3])
		end
	end
end

--------------------------------------------------------------------------------
-- Scenarios
--------------------------------------------------------------------------------

function Worldgen.scenarios.meadow(world)
	local perm = makePerm(world.rng)
	local cx, cy = center(world)

	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			local n = fbm(perm, x, y, 22) + 0.15 * noise(perm, x * 3 + 17, y * 3 + 31, 9)
			if n < 0.42 then
				cell.terrain = "water"
				cell.moisture = 1
			elseif n < 0.45 then
				cell.terrain = "dirt"
				cell.moisture = 0.7
			end
		end
	end

	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			if cell.terrain == "grass" and not cell.structure then
				local forest = fbm(perm, x + 100, y + 200, 16)
				local rocky = noise(perm, x + 50, y + 80, 11)
				if forest > 0.62 and world.rng:chance(0.22) then
					cell.structure = "tree"
					cell.growth = 1
					cell.fruit = world.rng:int(1, 3)
				elseif rocky > 0.74 and world.rng:chance(0.10) then
					cell.structure = "rock"
				elseif world.rng:chance(0.025) then
					cell.structure = "flower"
					cell.growth = 1
				end
			end
		end
	end

	Worldgen.clearArea(world, cx, cy, 6)
	Worldgen.placeHouse(world, cx + 4, cy - 4)
	Worldgen.scatterItems(world, cx, cy, 5)
	Worldgen.connect(world)
	Worldgen.springsAndHollows(world, 60, 60)   -- (19 Dec 2026) 60 springs: water in sight from most places
	Worldgen.orchard(world)
end

function Worldgen.scenarios.island(world)
	local cx, cy = center(world)
	local radius = math.min(world.width, world.height) * 0.46
	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			local d = Util.dist(x, y, cx, cy) / radius
			if d > 1 then
				cell.terrain = "water"
				cell.moisture = 1
			elseif d > 0.94 then
				cell.terrain = "dirt"
				cell.moisture = 0.8
			end
		end
	end
	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			if cell.terrain == "grass" then
				local d = Util.dist(x, y, cx, cy) / radius
				if d > 0.25 and world.rng:chance(0.10) then
					cell.structure = "tree"
					cell.growth = 1
					cell.fruit = world.rng:int(0, 2)
				elseif world.rng:chance(0.03) then
					cell.structure = "flower"
					cell.growth = 1
				elseif world.rng:chance(0.01) then
					cell.structure = "rock"
				end
			end
		end
	end
	Worldgen.clearArea(world, cx, cy, 5)
	Worldgen.placeHouse(world, cx - 4, cy + 3)
	Worldgen.scatterItems(world, cx, cy, 4)
end

function Worldgen.scenarios.village(world)
	local cx, cy = center(world)
	for _, cell in ipairs(world.cells) do
		cell.terrain = "grass"
	end
	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			if math.abs(x - cx) <= 1 or math.abs(y - cy) <= 1 then
				cell.terrain = "dirt"
				cell.moisture = 0.45
			end
		end
	end
	Worldgen.placeHouse(world, cx - 8, cy - 8)
	Worldgen.placeHouse(world, cx + 8, cy - 8)
	Worldgen.placeHouse(world, cx - 8, cy + 8)
	for row = 0, 3 do
		for col = 0, 3 do
			Worldgen.placeTree(world, cx + 6 + col * 3, cy + 6 + row * 3, 2)
		end
	end
	for y = cy - 10, cy + 10 do
		for x = cx - 10, cx + 10 do
			if world.rng:chance(0.05) then
				Worldgen.placeFlower(world, x, y)
			end
		end
	end
	Worldgen.clearArea(world, cx, cy, 2)
	Worldgen.scatterItems(world, cx, cy, 3)
end

function Worldgen.scenarios.arena(world)
	local cx, cy = center(world)
	for _, cell in ipairs(world.cells) do
		cell.terrain = "grass"
		cell.structure = nil
		cell.items = {}
	end
	for y = 1, world.height do
		for x = 1, world.width do
			local d = Util.dist(x, y, cx, cy)
			local cell = world:cell(x, y)
			if d > 19 and d < 20.5 then
				cell.structure = "rock"
			elseif d <= 19 and world.rng:chance(0.008) then
				cell.structure = "tree"
				cell.growth = 1
				cell.fruit = 2
			elseif d <= 19 and world.rng:chance(0.02) then
				cell.structure = "flower"
				cell.growth = 1
			end
		end
	end
	Worldgen.clearArea(world, cx, cy, 4)
	Worldgen.scatterItems(world, cx, cy, 4)
end

--------------------------------------------------------------------------------
-- Agents and entry point
--------------------------------------------------------------------------------

Worldgen.NAMES = { "Ada", "Bram", "Cleo", "Dane", "Eli", "Fay", "Gus", "Hana" }

function Worldgen.spawnAgents(world, count)
	count = count or 3
	local cx, cy = center(world)
	local spawned = {}
	for i = 1, count do
		local x, y = world:findSpawn(cx, cy, 6)
		local agent = world:spawnAgent({
			name = Worldgen.NAMES[((i - 1) % #Worldgen.NAMES) + 1],
			x = x,
			y = y,
			facing = Util.DIR_ORDER[((i - 1) % 8) + 1],
			-- Generated NPCs roam on their own; agents joining from outside
			-- over HTTP are driven by their own commands.
			wander = true,
			roamIn = world.rng:int(2, 12),
		})
		spawned[#spawned + 1] = agent
	end
	return spawned
end

-- (18 Dec 2026) Spread n of something over the meadow, each where it is farthest (in steps over the ground) from
-- what is already there: springs far from any water, hollows far from any shelter. `isSource(cell)` marks what is
-- already there, `place(cell)` puts one down. Only open grass outside the spawn clearing is used.
local function spreadOut(world, n, isSource, place, keepClear, beyond)
	local W, H = world.width, world.height
	local cx, cy = center(world)
	local placed = 0
	for _ = 1, n do
		local dist, q, h = {}, {}, 1
		for y = 1, H do
			for x = 1, W do
				if isSource(world:cell(x, y)) then
					dist[(y - 1) * W + x] = 0
					q[#q + 1] = { x, y }
				end
			end
		end
		while h <= #q do
			local c = q[h]
			h += 1
			local dc = dist[(c[2] - 1) * W + c[1]]
			for _, d in ipairs({ { 0, 1 }, { 1, 0 }, { 0, -1 }, { -1, 0 } }) do
				local nx, ny = c[1] + d[1], c[2] + d[2]
				local k = (ny - 1) * W + nx
				if world:inside(nx, ny) and dist[k] == nil and world:isGround(nx, ny) then
					dist[k] = dc + 1
					q[#q + 1] = { nx, ny }
				end
			end
		end
		local best, bestD = nil, -1
		for y = 2, H - 1 do
			for x = 2, W - 1 do
				local cell = world:cell(x, y)
				local d = dist[(y - 1) * W + x]
				if d and d > bestD and cell.terrain == "grass" and not cell.structure and #cell.items == 0
					and math.max(math.abs(x - cx), math.abs(y - cy)) > 7
					and (not keepClear or world:keepsGroundWhole(x, y)) then
					best, bestD = cell, d + world.rng:float() * 0.5
				end
			end
		end
		if not best or (beyond and bestD <= beyond) then return placed end
		place(best)
		placed += 1
	end
	return placed
end

-- (23 Dec 2026) A fruit tree within sight of anywhere: where the nearest is more than TREE_REACH steps away, one more is
-- planted, the farthest spot first (birds carry seeds). ELEMER's bodies wandered into glades of 20 by 30 cells
-- without a single tree and starved there. Returns how many were planted.
Worldgen.TREE_REACH = 8

function Worldgen.orchard(world)
	return spreadOut(world, 400, function(cell) return cell.structure == "tree" end, function(cell)
		cell.structure = "tree"
		cell.growth = 1
		cell.fruit = 2
	end, true, Worldgen.TREE_REACH)
end

-- About 30 small springs (never dry), and about 60 natural hollows to shelter in, spread over the meadow so that
-- water and shelter are a few steps away from anywhere.
function Worldgen.springsAndHollows(world, springs, hollows)
	spreadOut(world, springs or 30, function(cell) return cell.terrain == "water" end, function(cell)
		cell.terrain = "water"
		cell.moisture = 1
		cell.spring = true
	end, true)
	spreadOut(world, hollows or 30, function(cell)
		return cell.structure ~= nil and (Elements.get(cell.structure).shelter or 0) > 0
	end, function(cell)
		cell.structure = "hollow"
		cell.growth = 1
	end, false)
end

-- (17 Dec 2026) Join every patch of ground to the largest one: a ford (bare soil) across water, a gap in a wood or
-- among rocks, along the cheapest way. ELEMER's bodies got stuck for good on small islands the meadow's noise made.
-- Returns how many cells were opened.
function Worldgen.connect(world)
	local W, H = world.width, world.height
	local function key(x, y) return (y - 1) * W + x end
	local DIRS = { { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 } }
	-- patches of ground (4-connected)
	local patch, sizes = {}, {}
	for y = 1, H do
		for x = 1, W do
			if world:isGround(x, y) and not patch[key(x, y)] then
				local id = #sizes + 1
				sizes[id] = 0
				local queue, head = { { x, y } }, 1
				patch[key(x, y)] = id
				while head <= #queue do
					local c = queue[head]
					head += 1
					sizes[id] += 1
					for _, d in ipairs(DIRS) do
						local nx, ny = c[1] + d[1], c[2] + d[2]
						if nx >= 1 and ny >= 1 and nx <= W and ny <= H and not patch[key(nx, ny)] and world:isGround(nx, ny) then
							patch[key(nx, ny)] = id
							queue[#queue + 1] = { nx, ny }
						end
					end
				end
			end
		end
	end
	if #sizes <= 1 then return 0 end
	local main = 1
	for id, n in ipairs(sizes) do if n > sizes[main] then main = id end end
	-- 0-1 search outward from the main patch: crossing ground costs 0, opening a cell costs 1
	local dist, from = {}, {}
	local deque, lo, hi = {}, 1, 0
	for y = 1, H do
		for x = 1, W do
			if patch[key(x, y)] == main then
				dist[key(x, y)] = 0
				hi += 1
				deque[hi] = { x, y }
			end
		end
	end
	local front = {}
	while lo <= hi or #front > 0 do
		if lo > hi then
			for _, c in ipairs(front) do hi += 1; deque[hi] = c end
			front = {}
		end
		local c = deque[lo]
		lo += 1
		local dc = dist[key(c[1], c[2])]
		for _, d in ipairs(DIRS) do
			local nx, ny = c[1] + d[1], c[2] + d[2]
			if nx >= 1 and ny >= 1 and nx <= W and ny <= H then
				local k = key(nx, ny)
				local step = world:isGround(nx, ny) and 0 or 1
				if dist[k] == nil or dc + step < dist[k] then
					dist[k] = dc + step
					from[k] = key(c[1], c[2])
					if step == 0 then hi += 1; deque[hi] = { nx, ny } else front[#front + 1] = { nx, ny } end
				end
			end
		end
	end
	-- from each other patch, open the cheapest way back
	local opened = 0
	local best = {}
	for y = 1, H do
		for x = 1, W do
			local id = patch[key(x, y)]
			if id and id ~= main and (best[id] == nil or dist[key(x, y)] < dist[best[id]]) then best[id] = key(x, y) end
		end
	end
	for _, k in pairs(best) do
		while k and dist[k] and dist[k] > 0 do
			local x, y = (k - 1) % W + 1, (k - 1) // W + 1
			local cell = world:cell(x, y)
			if not world:isGround(x, y) then
				if not Elements.get(cell.terrain).walkable then
					cell.terrain = "dirt"
					cell.moisture = 0.9
				end
				if cell.structure and not Elements.get(cell.structure).walkable then
					cell.structure = nil
					cell.fruit = nil
					cell.growth = nil
				end
				cell.items = {}
				opened += 1
			end
			k = from[k]
		end
	end
	return opened
end

function Worldgen.generate(world, scenario, agentCount)
	scenario = scenario or world.scenario or "meadow"
	local fn = Worldgen.scenarios[scenario] or Worldgen.scenarios.meadow
	fn(world)
	Worldgen.connect(world)
	world.scenario = scenario
	if agentCount ~= false then
		Worldgen.spawnAgents(world, agentCount or 3)
	end
	return world
end

return Worldgen
