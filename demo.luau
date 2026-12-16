--!nonstrict
-- Clawfield :: scripted two-agent demo.
--
--   lune run demo.luau [--seed 7] [--out out] [--palette meadow] [--quiet]
--
-- Ada and Bram wake up in a meadow. The script drives them through the whole
-- element set with plain actions: chop a tree, carve a boulder, build a house
-- together, heave a boulder together, talk, harvest a flower, drink, eat an
-- apple, plant seeds, sit out a rainy night and welcome the morning. Every
-- step is a normal world command, so the transcript is also a replay log.
--
-- Writes out/demo.txt (transcript), out/demo.svg (colored map),
-- out/demo-snapshot.json (exact state) and out/demo-observation.json.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Util = require("./src/Util")
local Json = require("./src/Json")
local World = require("./src/World")
local Worldgen = require("./src/Worldgen")
local Senses = require("./src/Senses")
local Render = require("./src/Render")
local Api = require("./src/Api")

local Demo = {}

local function parseArgs(argv)
	local opts = { seed = 7, out = "out", palette = "meadow", quiet = false }
	local i = 1
	while i <= #argv do
		local a = argv[i]
		if a == "--seed" then
			opts.seed = tonumber(argv[i + 1]) or opts.seed
			i += 2
		elseif a == "--out" then
			opts.out = argv[i + 1] or opts.out
			i += 2
		elseif a == "--palette" then
			opts.palette = argv[i + 1] or opts.palette
			i += 2
		elseif a == "--quiet" then
			opts.quiet = true
			i += 1
		else
			i += 1
		end
	end
	return opts
end

--------------------------------------------------------------------------------
-- Helpers
--------------------------------------------------------------------------------

local function newDemo(world, quiet)
	local d = { world = world, transcript = {}, quiet = quiet }

	function d.say(line, style)
		local prefix = style == "title" and "" or ""
		local text = prefix .. line
		d.transcript[#d.transcript + 1] = text
		if not d.quiet then print(text) end
	end

	function d.section(title)
		d.say("")
		d.say("== " .. title .. " " .. string.rep("=", math.max(4, 74 - #title)))
	end

	function d.note(text)
		d.say("   " .. text)
	end

	return d
end

-- One world command, recorded in the transcript. Raises on an unexpected refusal.
local function act(d, agent, action, data, allowFail)
	local world = d.world
	local res = world:command(agent.id, action, data or {})
	local detail = ""
	if data and (action == "speak") then
		detail = string.format("%q (%s)", tostring(data.text), tostring(data.volume or "talk"))
	elseif data and data.dir then
		detail = tostring(data.dir)
	end
	if data and data.item then
		detail = detail .. (detail ~= "" and " " or "") .. "[" .. tostring(data.item) .. "]"
	end
	local status = res.ok and "" or "  x "
	local line = string.format("[t%04d] %-4s %-6s %-14s -> %s%s", world.tick, agent.name, action, detail, status, res.message or "")
	d.say(line)
	if not res.ok and not allowFail then
		error("demo step failed: " .. line)
	end
	return res
end

-- Breadth-first search over free cells; returns a list of directions.
local function bfsPath(world, sx, sy, tx, ty, blocked)
	if sx == tx and sy == ty then return {} end
	local queue = { { sx, sy } }
	local head = 1
	local prev = {}
	local seen = { [sx .. "," .. sy] = true }
	while head <= #queue do
		local cur = queue[head]
		head += 1
		local cx, cy = cur[1], cur[2]
		for _, dir in ipairs(Util.DIR_ORDER) do
			local dx, dy = Util.delta(dir)
			local nx, ny = cx + dx, cy + dy
			local key = nx .. "," .. ny
			if not seen[key] and world:isFree(nx, ny) and not (blocked and blocked[key]) then
				local okStep = true
				if dx ~= 0 and dy ~= 0 then
					-- No squeezing diagonally past blocked cells or agents.
					local sideA, sideB = (cx + dx) .. "," .. cy, cx .. "," .. (cy + dy)
					if (blocked and (blocked[sideA] or blocked[sideB])) or world:agentAt(cx + dx, cy) or world:agentAt(cx, cy + dy) then
						okStep = false
					end
				end
				if okStep then
					seen[key] = true
					prev[key] = { cx, cy, dir }
					if nx == tx and ny == ty then
						local path = {}
						local k = key
						while prev[k] do
							local p = prev[k]
							table.insert(path, 1, p[3])
							k = p[1] .. "," .. p[2]
						end
						return path
					end
					queue[#queue + 1] = { nx, ny }
				end
			end
		end
	end
	return nil
end

local function follow(d, agent, path)
	for _, dir in ipairs(path) do
		local res = d.world:command(agent.id, "move", { dir = dir })
		if not res.ok then error("demo move failed: " .. tostring(res.message)) end
	end
end

-- Walk to a particular free cell. Returns the number of steps taken.
local function walkTo(d, agent, tx, ty, blocked)
	local path = bfsPath(d.world, agent.x, agent.y, tx, ty, blocked)
	if not path then error("demo: no path for " .. agent.name .. " to (" .. tx .. "," .. ty .. ")") end
	follow(d, agent, path)
	return #path
end

-- Walk to the cheapest free cell next to (tx,ty) (or onto it with standOn).
-- Returns the cell the agent ended on.
local function walkNextTo(d, agent, tx, ty, opts)
	opts = opts or {}
	local world = d.world
	local blocked = opts.blocked
	local candidates = {}
	if opts.standOn and world:isFree(tx, ty) and not (blocked and blocked[tx .. "," .. ty]) then
		candidates[#candidates + 1] = { tx, ty }
	end
	for _, dir in ipairs({ "north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest" }) do
		local dx, dy = Util.delta(dir)
		local nx, ny = tx + dx, ty + dy
		if (nx ~= tx or ny ~= ty) and world:isFree(nx, ny) and not (blocked and blocked[nx .. "," .. ny]) then
			candidates[#candidates + 1] = { nx, ny }
		end
	end
	local best, bestPath = nil, nil
	for _, c in ipairs(candidates) do
		local path = bfsPath(world, agent.x, agent.y, c[1], c[2], blocked)
		if path and (not bestPath or #path < #bestPath) then
			best, bestPath = c, path
		end
	end
	if not best then error("demo: " .. agent.name .. " cannot reach a neighbour of (" .. tx .. "," .. ty .. ")") end
	follow(d, agent, bestPath)
	return best[1], best[2]
end

local function dirTo(agent, x, y)
	return Util.dirName(x - agent.x, y - agent.y)
end

local function dirData(agent, x, y, extra)
	local data = extra or {}
	local dir = dirTo(agent, x, y)
	if dir ~= "here" then data.dir = dir end
	return data
end

local function findItemNear(world, x, y, item)
	local here = world:cell(x, y)
	if here then
		for _, it in ipairs(here.items) do
			if it == item then return x, y end
		end
	end
	for _, dir in ipairs(Util.DIR_ORDER) do
		local dx, dy = Util.delta(dir)
		local cell = world:cell(x + dx, y + dy)
		if cell then
			for _, it in ipairs(cell.items) do
				if it == item then return x + dx, y + dy end
			end
		end
	end
	return nil, nil
end

local function firstSpeak(world, listener, speakerId)
	for _, sound in ipairs(Senses.hearing(world, listener).sounds) do
		if sound.kind == "speak" and sound.from == speakerId then return sound end
	end
	return nil
end

local function describeSound(sound)
	if not sound then return "nothing" end
	local distance = tostring(sound.dist)
	local unit = sound.dist == 1 and "cell" or "cells"
	return string.format('from the %s, %s %s away, %s: "%s"', tostring(sound.dir), distance, unit, tostring(sound.clarity), tostring(sound.text))
end

local function makeDir(path)
	if not fs.isDir(path) then
		fs.writeDir(path)
	end
end

--------------------------------------------------------------------------------
-- The story
--------------------------------------------------------------------------------

function Demo.run(opts)
	opts = opts or parseArgs(process.args or {})
	local seed = opts.seed or 7
	local outDir = opts.out or "out"
	local d = newDemo(nil, opts.quiet)
	d.section("World generation")

	local world = World.new({ seed = seed, scenario = "meadow", palette = opts.palette or "meadow" })
	world.name = "clawfield-demo"
	Worldgen.generate(world, "meadow", false)
	local cx, cy = math.floor(world.width / 2), math.floor(world.height / 2)
	Worldgen.clearArea(world, cx, cy, 7)
	d.world = world

	-- A deliberate stage inside the cleared glade; everything beyond it is
	-- whatever the seed generated (lake, woods, boulders).
	local A = {
		axe = { cx - 2, cy },
		chisel = { cx + 2, cy },
		knife = { cx - 1, cy + 2 },
		tree = { cx - 3, cy - 2 },
		rock = { cx + 3, cy - 2 },
		site = { cx, cy - 3 },
		liftRock = { cx, cy + 4 },
		liftTarget = { cx, cy + 5 },
		appleTree = { cx - 4, cy + 3 },
		flower = { cx - 3, cy + 1 },
		cottage = { cx + 5, cy - 5 },
		cottage2 = { cx + 4, cy - 5 },
	}
	local pond = { { cx + 4, cy + 2 }, { cx + 5, cy + 2 }, { cx + 4, cy + 3 }, { cx + 5, cy + 3 }, { cx + 6, cy + 3 } }

	Worldgen.placeItem(world, A.axe[1], A.axe[2], "axe")
	Worldgen.placeItem(world, A.chisel[1], A.chisel[2], "chisel")
	Worldgen.placeItem(world, A.knife[1], A.knife[2], "knife")
	Worldgen.placeTree(world, A.tree[1], A.tree[2], 2)
	Worldgen.placeTree(world, A.appleTree[1], A.appleTree[2], 3)
	Worldgen.placeFlower(world, A.flower[1], A.flower[2])
	world:cell(A.rock[1], A.rock[2]).structure = "rock"
	world:cell(A.liftRock[1], A.liftRock[2]).structure = "rock"
	Worldgen.placeHouse(world, A.cottage[1], A.cottage[2])
	Worldgen.placeHouse(world, A.cottage2[1], A.cottage2[2])
	for _, p in ipairs(pond) do
		local cell = world:cell(p[1], p[2])
		cell.terrain = "water"
		cell.structure = nil
		cell.items = {}
		cell.moisture = 1
	end
	-- Scenery outside the glade for the sight sense.
	for _, p in ipairs({
		{ -9, -3, "tree" }, { 9, 2, "tree" }, { -6, 9, "tree" }, { 8, -8, "tree" },
		{ -9, 6, "flower" }, { 6, 9, "flower" }, { -5, -9, "flower" },
	}) do
		local x, y = cx + p[1], cy + p[2]
		local cell = world:cell(x, y)
		if cell and cell.terrain == "grass" and not cell.structure then
			if p[3] == "tree" then Worldgen.placeTree(world, x, y, 2) else Worldgen.placeFlower(world, x, y) end
		end
	end

	local ada = world:spawnAgent({ name = "Ada", x = cx, y = cy, facing = "west" })
	local bram = world:spawnAgent({ name = "Bram", x = cx + 1, y = cy, facing = "east" })

	d.say("Clawfield " .. tostring(seed) .. " | " .. Render.header(world))
	d.say(string.format("Glade centre (%d,%d). Ada stands at (%d,%d), Bram at (%d,%d).", cx, cy, ada.x, ada.y, bram.x, bram.y))
	d.note("The meadow around the glade: " .. tostring(world:statistics().terrain.water) .. " water cells, "
		.. tostring(world:statistics().structures.tree) .. " trees, " .. tostring(world:statistics().structures.rock) .. " boulders.")

	d.section("Senses in the morning")
	local obs = Api.observation(world, ada)
	d.note(string.format("Ada sees %d cells in all directions (radius %.1f), light %.2f, %s.", #obs.sight.cells, obs.sight.radius, obs.sight.light, obs.time.weather.kind))
	d.note("Ada's view (x east, y south, @ = Ada, others = Bram):")
	for _, row in ipairs(string.split(obs.sight.ascii, "\n")) do d.say("   | " .. row) end
	d.note(string.format("Ada's comfort: %.1f (%s), %d named factors. Taste: %s.", obs.comfort.value, tostring(obs.comfort.status), #obs.comfort.factors, tostring(obs.taste.note or "plain")))
	local feel = Senses.touch(world, ada)
	local here = feel.cells[1]
	d.note(string.format("Ada touches the ground: %s, %s, %.1fC.", tostring(here.terrain), tostring(here.texture), here.temperature))

	d.section("Ada chops a tree with the axe")
	walkTo(d, ada, A.axe[1], A.axe[2])
	act(d, ada, "take", { item = "axe" })
	walkNextTo(d, ada, A.tree[1], A.tree[2])
	local chops = 0
	repeat
		chops += 1
		act(d, ada, "use", dirData(ada, A.tree[1], A.tree[2], { item = "axe" }))
	until world:cell(A.tree[1], A.tree[2]).structure ~= "tree" or chops > 8
	local logX, logY = findItemNear(world, A.tree[1], A.tree[2], "log")
	assert(logX, "the felled tree should leave a log")
	walkNextTo(d, ada, logX, logY)
	act(d, ada, "take", dirData(ada, logX, logY, { item = "log" }))
	d.note(string.format("The tree is now a %s and Ada carries: %s.", tostring(world:cell(A.tree[1], A.tree[2]).structure), table.concat(ada.hands, ", ")))

	d.section("Bram carves a boulder with the chisel")
	walkTo(d, bram, A.chisel[1], A.chisel[2])
	act(d, bram, "take", { item = "chisel" })
	walkNextTo(d, bram, A.rock[1], A.rock[2])
	local carves = 0
	repeat
		carves += 1
		act(d, bram, "use", dirData(bram, A.rock[1], A.rock[2], { item = "chisel" }))
	until world:cell(A.rock[1], A.rock[2]).structure ~= "rock" or carves > 8
	local stoneX, stoneY = findItemNear(world, A.rock[1], A.rock[2], "stone")
	assert(stoneX, "the carved boulder should leave a stone block")
	walkNextTo(d, bram, stoneX, stoneY)
	act(d, bram, "take", dirData(bram, stoneX, stoneY, { item = "stone" }))
	d.note(string.format("The boulder is now a %s and Bram carries: %s.", tostring(world:cell(A.rock[1], A.rock[2]).structure), table.concat(bram.hands, ", ")))

	d.section("Two agents build a house")
	local siteBlocked = { [A.site[1] .. "," .. A.site[2]] = true }
	local ax, ay = walkNextTo(d, ada, A.site[1], A.site[2], { blocked = siteBlocked })
	d.note(string.format("Ada waits at (%d,%d) with the log.", ax, ay))
	local bx, by = walkNextTo(d, bram, A.site[1], A.site[2], { blocked = siteBlocked })
	d.note(string.format("Bram waits at (%d,%d) with the stone block.", bx, by))
	local first = act(d, ada, "build", dirData(ada, A.site[1], A.site[2]))
	assert(first.ok and first.data and first.data.blueprint, "first build should create a scaffold")
	d.note("The frame is only a scaffold: it needs stone and a second pair of hands.")
	local second = act(d, bram, "build", dirData(bram, A.site[1], A.site[2]))
	assert(second.ok and second.data and second.data.house, "second build should finish the house")
	assert(world:cell(A.site[1], A.site[2]).structure == "house", "the build site should now hold a house")

	d.section("Two agents heave a boulder")
	walkTo(d, ada, A.liftRock[1], A.liftRock[2] - 1)
	walkTo(d, bram, A.liftRock[1] + 1, A.liftRock[2] - 1)
	local brace = act(d, ada, "lift", { dir = "south" })
	assert(brace.ok and brace.data and brace.data.waiting, "one lifter should only brace the boulder")
	d.note("One pair of hands is not enough: the boulder waits for a partner.")
	local heave = act(d, bram, "lift", { dir = "southwest" })
	assert(heave.ok and not heave.data.waiting, "the second lifter should move the boulder")
	assert(world:cell(A.liftTarget[1], A.liftTarget[2]).structure == "rock", "the boulder should sit one cell south")
	assert(world:cell(A.liftRock[1], A.liftRock[2]).structure == nil, "the old boulder cell should be empty")
	d.note(string.format("The boulder now rests at (%d,%d); both agents spent 5 energy each.", A.liftTarget[1], A.liftTarget[2]))

	d.section("Speech, hearing and the wind")
	act(d, ada, "speak", { text = "The house is finished! Come and see.", volume = "shout" })
	act(d, bram, "speak", { text = "Thank you, Ada.", volume = "whisper" })
	local bramHears = firstSpeak(world, bram, ada.id)
	local adaHears = firstSpeak(world, ada, bram.id)
	d.note("Heard by Bram  <- Ada  " .. describeSound(bramHears))
	d.note("Heard by Ada   <- Bram " .. describeSound(adaHears))
	d.note(string.format("Wind blows %s at %.2f, so sound carries downwind (weather: %s).", world.env.windDir, world.env.windStrength, world.env.weather))

	d.section("The flower and the knife")
	act(d, ada, "drop", { item = "axe" })
	walkTo(d, ada, A.knife[1], A.knife[2])
	act(d, ada, "take", { item = "knife" })
	walkNextTo(d, ada, A.flower[1], A.flower[2])
	act(d, ada, "use", dirData(ada, A.flower[1], A.flower[2], { item = "knife" }))
	d.note("Harvested from the flower, Ada now carries: " .. table.concat(ada.hands, ", "))
	-- Plant the harvested seed on a free grass cell next to her.
	local plantX, plantY = nil, nil
	for _, dir in ipairs({ "north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest" }) do
		local dx, dy = Util.delta(dir)
		local cell = world:cell(ada.x + dx, ada.y + dy)
		if cell and cell.terrain == "grass" and not cell.structure and not world:agentAt(ada.x + dx, ada.y + dy) then
			plantX, plantY = ada.x + dx, ada.y + dy
			break
		end
	end
	assert(plantX, "there should be free grass beside Ada")
	act(d, ada, "plant", dirData(ada, plantX, plantY, { item = "seed" }))
	d.note(string.format("A sprout now grows at (%d,%d); it will become a %s.", plantX, plantY, tostring(world:cell(plantX, plantY).variant)))

	d.section("Apples, taste and another seed")
	act(d, ada, "drop", { item = "knife" })
	walkNextTo(d, ada, A.appleTree[1], A.appleTree[2])
	act(d, ada, "use", dirData(ada, A.appleTree[1], A.appleTree[2]))
	d.note("Bare hands shake the tree; Ada now carries: " .. table.concat(ada.hands, ", "))
	act(d, ada, "eat", { item = "apple" })
	local meal = Senses.taste(ada)
	d.note(string.format("Taste: %s, %s (%s). Comfort is now %.1f.", tostring(meal.flavor), tostring(meal.effect), tostring(meal.item), ada.comfort))
	local seedX, seedY = nil, nil
	for _, dir in ipairs({ "north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest" }) do
		local dx, dy = Util.delta(dir)
		local cell = world:cell(ada.x + dx, ada.y + dy)
		if cell and cell.terrain == "grass" and not cell.structure and not world:agentAt(ada.x + dx, ada.y + dy) then
			seedX, seedY = ada.x + dx, ada.y + dy
			break
		end
	end
	assert(seedX, "there should be free grass beside the apple tree")
	act(d, ada, "plant", dirData(ada, seedX, seedY, { item = "seed" }))
	d.note(string.format("The apple's seed is planted at (%d,%d): %s.", seedX, seedY, tostring(world:cell(seedX, seedY).structure)))

	-- Let the sprouts grow a little in the afternoon sun.
	world:step(40)
	d.say(string.format("[t%04d] ---- 40 ticks pass in the afternoon ----", world.tick))
	d.note(string.format("Sprout 1 at (%d,%d) growth %.2f; sprout 2 at (%d,%d) growth %.2f.", plantX, plantY, world:cell(plantX, plantY).growth or 0, seedX, seedY, world:cell(seedX, seedY).growth or 0))

	d.section("Rain at night: shelter, light, comfort and discomfort")
	local targetNight = 520 -- 20:48, deep night
	if world.tick < targetNight then world:step(targetNight - world.tick) end
	world.env.weather = "rain"
	world.env.weatherIntensity = 0.9
	world.env.windDir = "west"
	world.env.windStrength = 0.7
	world.env:refresh()
	d.say("[" .. string.format("t%04d", world.tick) .. "] " .. Render.header(world))
	d.note("A cold rain starts blowing in from the east; night has fallen.")
	walkTo(d, bram, A.cottage[1], A.cottage[2])
	act(d, bram, "rest", {})
	world:step(12)
	local adaSight = Senses.sightRadius(world, ada)
	local bramSight = Senses.sightRadius(world, bram)
	d.say(string.format("[t%04d] ---- 12 ticks in the rain ----", world.tick))
	d.note(string.format("Ada (outside): sight radius %.1f, comfort %.0f target, wetness %.2f.", adaSight, Senses.comfort(world, ada).value, ada.wetness))
	local sources = Senses.discomfort(world, ada).sources
	local labels = {}
	for _, f in ipairs(sources) do labels[#labels + 1] = string.format("%s %+d", tostring(f.name or f.label or "factor"), math.floor(f.delta or 0)) end
	d.note("Ada's discomfort: " .. (#labels > 0 and table.concat(labels, ", ") or "none"))
	d.note(string.format("Bram (inside the cottage): sight radius %.1f, comfort %.0f target, sheltered.", bramSight, Senses.comfort(world, bram).value))
	walkTo(d, ada, A.cottage2[1], A.cottage2[2])
	act(d, ada, "rest", {})
	act(d, bram, "sleep", {})
	world:step(10)
	d.note(string.format("Ada takes the cottage next door: sight radius %.1f, comfort %.0f. Both are warm and dry now.", Senses.sightRadius(world, ada), ada.comfort))

	d.section("Morning")
	local targetMorning = 780 -- day 2, 07:12
	if world.tick < targetMorning then world:step(targetMorning - world.tick) end
	world.env.weather = "sunshine"
	world.env.weatherIntensity = 0.8
	world.env.weatherLeft = 180
	world.env.windDir = "east"
	world.env.windStrength = 0.3
	world.env:refresh()
	d.say("[" .. string.format("t%04d", world.tick) .. "] " .. Render.header(world))
	d.note("Day 2. The sun is out; the rain has passed.")
	d.note("Sprouts now: (" .. plantX .. "," .. plantY .. ") " .. Senses.describeCell(world, plantX, plantY) .. "; (" .. seedX .. "," .. seedY .. ") " .. Senses.describeCell(world, seedX, seedY) .. ".")
	-- Wake Bram and Ada with a shout from Ada; Bram hears it from inside the house.
	act(d, ada, "speak", { text = "Good morning, Bram! The sun is back.", volume = "talk" })
	d.note("Heard by Bram  <- Ada  " .. describeSound(firstSpeak(world, bram, ada.id)))
	-- Overnight everyone gets thirsty; Bram walks down to the pond for water.
	walkNextTo(d, bram, pond[1][1], pond[1][2])
	local beforeDrink = bram.hydration
	act(d, bram, "drink", dirData(bram, pond[1][1], pond[1][2]))
	local waterMeal = Senses.taste(bram)
	d.note(string.format("Bram's hydration: %.1f -> %.1f; taste: %s (%s).", beforeDrink, bram.hydration, tostring(waterMeal.flavor), tostring(waterMeal.effect)))

	-- Take Ada's observation first: observing stamps her lastSenseTick, and the
	-- snapshot written below must be the exact state shown in that observation.
	local observation = Api.observation(world, ada)
	local svg = Render.svg(world, { cellSize = 9 })
	local snapshotJson = Json.encode(world:snapshot())
	local hash = world:hash()

	d.section("Final state")
	for _, line in ipairs(string.split(Render.summary(world), "\n")) do d.say(line) end
	d.say("Hash: " .. hash)

	-- Files -------------------------------------------------------------------
	makeDir(outDir)
	local txtPath = outDir .. "/demo.txt"
	local svgPath = outDir .. "/demo.svg"
	local snapPath = outDir .. "/demo-snapshot.json"
	local obsPath = outDir .. "/demo-observation.json"
	fs.writeFile(txtPath, table.concat(d.transcript, "\n") .. "\n")
	fs.writeFile(svgPath, svg)
	fs.writeFile(snapPath, snapshotJson)
	fs.writeFile(obsPath, Json.encode(observation))

	if not d.quiet then
		print("")
		print("Wrote " .. txtPath .. " (" .. #d.transcript .. " lines)")
		print("Wrote " .. svgPath .. " (" .. #svg .. " bytes)")
		print("Wrote " .. snapPath .. " (" .. #snapshotJson .. " bytes, hash " .. hash .. ")")
		print("Wrote " .. obsPath)
	end
	return {
		world = world,
		transcript = d.transcript,
		files = { transcript = txtPath, svg = svgPath, snapshot = snapPath, observation = obsPath },
		hash = hash,
	}
end

Demo.run()

return Demo
