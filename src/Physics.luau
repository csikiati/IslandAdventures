--!nonstrict
-- Clawfield :: simplified 2D physics.
--
-- No rigid bodies. The world evolves by diffusion and growth:
--   * rain wets soil, sunshine dries it, snow accumulates and melts
--   * grass regrows on bare soil, trampled grass turns to soil
--   * seeds sprout, saplings mature, trees grow fruit and drop it
--   * water creeps into soaked ground and dries at the edges
--   * wind blows light items (seeds, apples) downwind
--   * abandoned scaffolds rot away

local Util = require("./Util")
local Elements = require("./Elements")

local Fire = require("./Fire")
local Physics = {}

-- A fallen apple rots in about two world days (1200 ticks), a loose seed is gone in about four.
Physics.ROT_APPLE = 1 / 1200
Physics.LOSE_SEED = 1 / 2400
-- Flood water (land the lake spread over) goes back in dry weather in about this many sunny ticks.
Physics.FLOOD_RECEDES = 1 / 1500
Physics.PUDDLE_DRIES = 0.25              -- a puddle dries at this share of the soil's pace

local WIND_ITEM_CHANCE = 0.05

-- Water gives land back only from the shore: a cell dries if ground (reachable land) is beside it, so no patch of
-- land appears alone in the water.
function Physics.touchesGround(world, x, y)
	for _, dir in ipairs({ "north", "east", "south", "west" }) do
		local dx, dy = Util.delta(dir)
		if world:isGround(x + dx, y + dy) then return true end
	end
	return false
end

function Physics.step(world)
	local env = world.env
	local rng = world.rng
	local cells = world.cells
	local width = world.width
	local rain = env.rain
	local snow = env.snow
	local sun = env.sun
	local temp = env.temperature
	local wind = env.windStrength

	for i = 1, #cells do
		local cell = cells[i]
		local x = (i - 1) % width + 1
		local y = math.floor((i - 1) / width) + 1

		-- Soil moisture -----------------------------------------------------
		local moisture = cell.moisture
		if cell.terrain == "water" then
			moisture = 1
		else
			local shade = 0
			if cell.structure then
				local def = Elements.get(cell.structure)
				if def then shade = def.shade end
			end
			moisture += rain * 0.02
			local drying = (0.0012 + 0.0035 * sun) * (1 - 0.6 * shade)
			-- (22 Dec 2026) a full dip holds its water longer than the ground around it
			if moisture >= world.PUDDLE and world:isDip(x, y) then drying *= Physics.PUDDLE_DRIES end
			moisture = Util.clamp(moisture - drying, 0, 1)
		end
		cell.moisture = moisture

		-- Snow --------------------------------------------------------------
		if temp < 2 and snow > 0 then
			cell.snow = Util.clamp(cell.snow + snow * 0.02, 0, 1)
		elseif temp > 2 then
			cell.snow = Util.clamp(cell.snow - 0.0025 * (1 + sun), 0, 1)
		end

		-- Bare soil regrows --------------------------------------------------
		if cell.terrain == "dirt" and moisture > 0.35 and rng:chance(0.0015) then
			cell.terrain = "grass"
			cell.trample = 0
			world:emit({
				kind = "grow",
				x = x,
				y = y,
				loud = 0,
				text = "grass creeps back over the bare soil",
			})
		end

		-- Structures ---------------------------------------------------------
		local structure = cell.structure
		if structure then
			local def = Elements.get(structure)
			if structure == "sprout" or structure == "sapling" or structure == "flower" then
				local light = env:lightAt(world, x, y)
				local rate = 1 / math.max(1, def.growthTime or 60)
				local factor = (0.4 + light) * (0.25 + math.min(1, moisture * 1.5)) * (0.5 + 0.5 * sun)
				cell.growth = (cell.growth or 0) + rate * factor
				if cell.growth >= 1 then
					if structure == "sprout" then
						cell.structure = "sapling"
						cell.growth = 0
						world:emit({
							kind = "grow", x = x, y = y, loud = 0,
							text = "a sprout becomes a sapling",
						})
					elseif structure == "sapling" then
						local variant = cell.variant or "flower"
						if not Elements.get(variant).walkable and not world:keepsGroundWhole(x, y) then
							variant = "flower"     -- a tree here would cut the ground in two: it stays small
						end
						cell.structure = variant
						cell.growth = 1
						if variant == "tree" then
							cell.fruit = math.max(cell.fruit or 0, 1)
						end
						world:emit({
							kind = "grow", x = x, y = y, loud = 0,
							text = "a sapling grows into a " .. Elements.name(variant),
						})
					else
						cell.growth = 1
					end
				end
			elseif structure == "tree" then
				local maxFruit = def.fruitMax or 3
				if (cell.fruit or 0) < maxFruit and rng:chance(0.004) then
					cell.fruit = (cell.fruit or 0) + 1
				end
				if (cell.fruit or 0) > 0 and #cell.items < 4 and rng:chance(0.0015) then
					cell.fruit -= 1
					cell.items[#cell.items + 1] = def.fruit or "apple"
					world:emit({
						kind = "drop", x = x, y = y, loud = 0.15,
						text = "an apple falls from the tree",
					})
				end
				if rng:chance(Fire.STICK_FALL * (0.5 + env.windStrength)) then
					Fire.dropStick(world, x, y)
				end
			elseif structure == "stump" then
				cell.age = (cell.age or 0) + 1
				if cell.age > 600 then
					cell.structure = nil
					cell.age = 0
					world:emit({
						kind = "decay", x = x, y = y, loud = 0,
						text = "the stump crumbles into the soil",
					})
				end
			elseif structure == "scaffold" then
				local bp = cell.blueprint
				if bp and world.tick - (bp.tick or 0) > 150 then
					cell.structure = nil
					cell.blueprint = nil
					world:emit({
						kind = "decay", x = x, y = y, loud = 0.1,
						text = "the abandoned scaffold collapses",
					})
				end
			end

			-- Mature flowers shed seeds on the wind.
			if structure == "flower" and (cell.growth or 0) >= 1 and #cell.items < 4 then
				if rng:chance(0.0015 + 0.004 * wind) then
					cell.items[#cell.items + 1] = "seed"
				end
			end
		end

		-- Fallen fruit rots and loose seeds are lost (to birds, to the wind) --
		-- (17 Dec 2026) Without this the meadow filled with ~14000 apples and ~11000 seeds in 20000 ticks.
		local items = cell.items
		if #items > 0 and cell.terrain == "water" then
			table.clear(items)          -- whatever lies in water is carried off (from worlds saved before 17 Dec)
		elseif #items > 0 then
			for i = #items, 1, -1 do
				local it = items[i]
				if (it == "apple" and rng:chance(Physics.ROT_APPLE)) or (it == "seed" and rng:chance(Physics.LOSE_SEED))
					or (it == "stick" and rng:chance(Fire.STICK_ROT)) then
					table.remove(items, i)
				end
			end
		end

		-- Water edges and drifting items --------------------------------------
		if cell.terrain == "water" then
			if rng:chance(0.0006) then
				local dir = Util.DIR_ORDER[rng:int(1, 4)]
				local dx, dy = Util.delta(dir)
				local nx, ny = x + dx, y + dy
				local target = world:cell(nx, ny)
				if target and target.terrain == "grass" and target.moisture > 0.75
					and not target.structure and #target.items == 0 and not world:agentAt(nx, ny)
					and world:keepsGroundWhole(nx, ny) then
					target.terrain = "water"
					target.moisture = 1
					target.snow = 0
					target.flooded = true
				end
			end
			-- (17 Dec 2026) flood water goes back in dry weather: before, lakes only grew (the meadow lost about 600
			-- cells of ground every 30000 ticks, and over a long life drowned into strips and islands)
			if cell.spring then
				-- a spring never dries up
			elseif cell.flooded and sun > 0.3 and rng:chance(Physics.FLOOD_RECEDES)
				and not world:agentAt(x, y) and Physics.touchesGround(world, x, y) then
				cell.terrain = "grass"
				cell.moisture = 0.8
				cell.flooded = nil
			elseif sun > 0.5 and rng:chance(0.00025) then
				local wetNeighbours = 0
				for _, dir in ipairs({ "north", "east", "south", "west" }) do
					local dx, dy = Util.delta(dir)
					local n = world:cell(x + dx, y + dy)
					if n and n.terrain == "water" then wetNeighbours += 1 end
				end
				if wetNeighbours <= 1 and Physics.touchesGround(world, x, y) then
					cell.terrain = "grass"
					cell.moisture = 0.8
				end
			end
		end

		if #cell.items > 0 and wind > 0.55 and rng:chance((wind - 0.5) * WIND_ITEM_CHANCE) then
			local item = cell.items[1]
			local def = Elements.get(item)
			if def and def.weight == "light" then
				local dx, dy = env:windVector()
				local target = world:cell(x + dx, y + dy)
				if target and Elements.get(target.terrain).walkable and not target.structure
					and #target.items < 4 and not world:agentAt(x + dx, y + dy) then
					table.remove(cell.items, 1)
					target.items[#target.items + 1] = item
				end
			end
		end
	end
end

return Physics
