--!nonstrict
-- Clawfield :: element registry.
--
-- Every cell holds up to three things:
--   terrain   grass | water | dirt            (the ground)
--   structure rock | tree | flower | house | ... (stands on the ground)
--   items     apple | seed | axe | ...        (loose objects on the ground)
--
-- One element id can live on more than one layer (a flower can be growing
-- or picked up), which is what makes transforms like flower -> seed natural.

local Elements = {}

Elements.list = {}
Elements.byId = {}
Elements.startingIds = {}
Elements.derivedIds = {}

local function def(spec, derived)
	spec.layers = spec.layers or { "structure" }
	spec.layerSet = {}
	for _, layer in ipairs(spec.layers) do
		spec.layerSet[layer] = true
	end
	spec.tags = spec.tags or {}
	spec.tagSet = {}
	for _, tag in ipairs(spec.tags) do
		spec.tagSet[tag] = true
	end
	spec.walkable = spec.walkable or false
	spec.opaque = spec.opaque or false
	spec.shade = spec.shade or 0
	spec.light = spec.light or 0
	spec.shelter = spec.shelter or 0
	spec.beauty = spec.beauty or 0
	spec.seat = spec.seat or 0
	spec.hardness = spec.hardness or 0
	spec.work = spec.work or 0
	spec.uses = spec.uses or 0
	spec.growthTime = spec.growthTime or 0
	spec.weight = spec.weight or "medium"
	spec.isTool = spec.isTool or false
	spec.color = spec.color or spec.id
	spec.description = spec.description or ""
	Elements.byId[spec.id] = spec
	Elements.list[#Elements.list + 1] = spec.id
	if derived then
		Elements.derivedIds[#Elements.derivedIds + 1] = spec.id
	else
		Elements.startingIds[#Elements.startingIds + 1] = spec.id
	end
	return spec
end

--------------------------------------------------------------------------------
-- The starting elements (eleven, and the hollow since 18 Dec 2026)
--------------------------------------------------------------------------------

def({
	id = "grass",
	name = "grass",
	glyph = ",",
	kind = "terrain",
	layers = { "terrain" },
	walkable = true,
	tags = { "ground", "plant", "regrows" },
	taste = { flavor = "earthy", intensity = 0.2 },
	touch = { texture = "soft", temperature = "cool", soft = true },
	seat = 1,
	description = "Soft meadow grass. Easy to walk on; bare soil regrows into grass when damp.",
})

def({
	id = "water",
	name = "water",
	glyph = "~",
	kind = "terrain",
	layers = { "terrain" },
	walkable = false,
	drinkable = true,
	tags = { "liquid", "drink", "wet" },
	taste = { flavor = "fresh", intensity = 0.5 },
	touch = { texture = "wet", temperature = "cold" },
	description = "Cool fresh water. Too deep to wade through, but you can drink from the bank.",
})

def({
	id = "rock",
	name = "rock",
	glyph = "#",
	kind = "structure",
	layers = { "structure" },
	walkable = false,
	opaque = true,
	hardness = 4,
	tool = "chisel",
	work = 3,
	weight = "heavy",
	tags = { "stone", "heavy", "carveable", "opaque" },
	touch = { texture = "rough", temperature = "cold" },
	description = "A boulder. Too heavy to move alone; a chisel can carve it into a sculpture.",
})

def({
	id = "flower",
	name = "flower",
	glyph = "*",
	kind = "structure",
	layers = { "structure", "item" },
	walkable = true,
	hardness = 1,
	tool = "knife",
	work = 1,
	beauty = 1,
	growthTime = 120,
	weight = "light",
	tags = { "plant", "flower", "pickable", "scented", "beauty" },
	taste = { flavor = "sweet", intensity = 0.6 },
	touch = { texture = "silky", temperature = "cool", soft = true },
	description = "A meadow flower. Smells sweet; a knife harvests its seeds, bare hands can pick it.",
})

def({
	id = "tree",
	name = "apple tree",
	glyph = "T",
	kind = "structure",
	layers = { "structure" },
	walkable = false,
	opaque = true,
	hardness = 3,
	tool = "axe",
	work = 2,
	shade = 0.85,
	beauty = 2,
	fruit = "apple",
	fruitMax = 3,
	tags = { "plant", "wood", "shade", "opaque", "fruit" },
	touch = { texture = "bark", temperature = "cool" },
	description = "An apple tree. It casts shade, drops apples when shaken, and falls to an axe.",
})

def({
	id = "apple",
	name = "apple",
	glyph = "o",
	kind = "item",
	layers = { "item" },
	edible = true,
	weight = "light",
	tags = { "food", "fruit", "edible" },
	taste = { flavor = "sweet", intensity = 0.9 },
	touch = { texture = "smooth", temperature = "cool", soft = true },
	description = "A ripe apple. Eating it restores energy and leaves a seed behind.",
})

def({
	id = "seed",
	name = "seed",
	glyph = "'",
	kind = "item",
	layers = { "item" },
	plantable = true,
	weight = "light",
	tags = { "seed", "plant", "plantable" },
	taste = { flavor = "earthy", intensity = 0.3 },
	touch = { texture = "rough", temperature = "cool" },
	description = "A seed. Plant it in grass or soil; it grows into a flower or a tree.",
})

def({
	id = "axe",
	name = "axe",
	glyph = "/",
	kind = "item",
	layers = { "item" },
	isTool = true,
	power = 3,
	uses = 20,
	tags = { "tool", "sharp", "wood" },
	touch = { texture = "steel", temperature = "cold", sharp = true },
	description = "A felling axe. Chops trees and dismantles houses; too clumsy for stone.",
})

def({
	id = "chisel",
	name = "chisel",
	glyph = "|",
	kind = "item",
	layers = { "item" },
	isTool = true,
	power = 2,
	uses = 15,
	tags = { "tool", "sharp", "stone" },
	touch = { texture = "steel", temperature = "cold", sharp = true },
	description = "A stone chisel. Carves boulders into sculptures and refines finished art.",
})

def({
	id = "knife",
	name = "knife",
	glyph = "-",
	kind = "item",
	layers = { "item" },
	isTool = true,
	power = 1,
	uses = 12,
	tags = { "tool", "sharp", "cut" },
	touch = { texture = "steel", temperature = "cold", sharp = true },
	description = "A small knife. Harvests flowers, cuts grass to soil, and slices fruit.",
})

def({
	id = "house",
	name = "house",
	glyph = "H",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	opaque = false,
	hardness = 2,
	tool = "axe",
	work = 4,
	shelter = 1,
	light = 0.65,
	beauty = 3,
	tags = { "building", "shelter", "warm", "beauty" },
	touch = { texture = "timber", temperature = "warm" },
	description = "A snug timber house. Stand inside for shelter, warmth and lamplight. Two agents must build it.",
})

-- (18 Dec 2026) Natural shelter, scattered over the meadow: nobody builds it, anyone can step in.
def({
	id = "hollow",
	name = "hollow",
	glyph = "^",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	opaque = false,
	hardness = 5,
	shelter = 1,
	tags = { "shelter", "natural" },
	touch = { texture = "rough", temperature = "cool" },
	description = "A hollow under an overhang of rock, half grown over: room for one, out of the rain and wind.",
})

--------------------------------------------------------------------------------
-- Derived elements (grow, drop or get built during play)
--------------------------------------------------------------------------------

def({
	id = "dirt",
	name = "bare soil",
	glyph = ".",
	kind = "terrain",
	layers = { "terrain" },
	walkable = true,
	tags = { "ground", "soil" },
	taste = { flavor = "earthy", intensity = 0.4 },
	touch = { texture = "soft", temperature = "cool", soft = true },
	description = "Bare soil left by cut grass. Grass regrows here when it is damp.",
}, true)

def({
	id = "log",
	name = "log",
	glyph = "=",
	kind = "item",
	layers = { "item" },
	hardness = 2,
	weight = "medium",
	tags = { "wood", "material" },
	touch = { texture = "bark", temperature = "cool" },
	description = "A trimmed log. One of the two materials a house needs.",
}, true)

-- (18 Dec 2026) Fire: sticks fall from trees and feed fires; a brand is a burning stick taken from a fire.
def({
	id = "stick",
	name = "stick",
	glyph = "/",
	kind = "item",
	layers = { "item" },
	weight = "light",
	tags = { "wood", "fuel" },
	touch = { texture = "bark", temperature = "cool" },
	description = "A dry stick fallen from a tree. Fire feeds on sticks lying in it or beside it.",
}, true)

def({
	id = "brand",
	name = "brand",
	glyph = "!",
	kind = "item",
	layers = { "item" },
	weight = "light",
	light = 0.6,
	tags = { "fire", "warm" },
	touch = { texture = "bark", temperature = "hot" },
	description = "A burning stick taken from a fire. Dropped on open ground it starts a fire there; in hand it soon burns out.",
}, true)

def({
	id = "stone",
	name = "stone block",
	glyph = "0",
	kind = "item",
	layers = { "item" },
	hardness = 3,
	weight = "heavy",
	tags = { "stone", "material" },
	touch = { texture = "rough", temperature = "cold" },
	description = "A cut stone block. One of the two materials a house needs.",
}, true)

def({
	id = "stump",
	name = "stump",
	glyph = "t",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	tags = { "wood", "decay" },
	touch = { texture = "bark", temperature = "cool" },
	description = "A felled tree stump. It slowly rots back into the meadow.",
}, true)

def({
	id = "sprout",
	name = "sprout",
	glyph = "v",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	growthTime = 60,
	tags = { "plant", "growing" },
	touch = { texture = "silky", temperature = "cool", soft = true },
	description = "A fresh sprout. It grows taller with light and water.",
}, true)

def({
	id = "sapling",
	name = "sapling",
	glyph = "Y",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	growthTime = 240,
	tags = { "plant", "growing" },
	touch = { texture = "bark", temperature = "cool" },
	description = "A young sapling. In time it becomes a flower or an apple tree.",
}, true)

def({
	id = "sculpture",
	name = "sculpture",
	glyph = "&",
	kind = "structure",
	layers = { "structure" },
	walkable = false,
	opaque = false,
	hardness = 3,
	tool = "chisel",
	beauty = 3,
	polishMax = 3,
	tags = { "stone", "art", "beauty" },
	touch = { texture = "smooth", temperature = "cold" },
	description = "A carved stone sculpture. Beautiful to look at; a chisel can refine it further.",
}, true)

def({
	id = "scaffold",
	name = "scaffold",
	glyph = "%",
	kind = "structure",
	layers = { "structure" },
	walkable = true,
	tags = { "building", "blueprint" },
	touch = { texture = "timber", temperature = "neutral" },
	description = "A half-built house frame. Two different agents must add a log and a stone.",
}, true)

--------------------------------------------------------------------------------
-- Queries
--------------------------------------------------------------------------------

function Elements.get(id)
	return id and Elements.byId[id] or nil
end

function Elements.exists(id)
	return Elements.byId[id] ~= nil
end

function Elements.hasLayer(id, layer)
	local d = Elements.byId[id]
	return d ~= nil and d.layerSet[layer] == true
end

function Elements.hasTag(id, tag)
	local d = Elements.byId[id]
	return d ~= nil and d.tagSet[tag] == true
end

function Elements.isTool(id)
	local d = Elements.byId[id]
	return d ~= nil and d.isTool == true
end

function Elements.glyph(id)
	local d = Elements.byId[id]
	return d and d.glyph or "?"
end

function Elements.name(id)
	local d = Elements.byId[id]
	return d and d.name or tostring(id)
end

function Elements.describe(id)
	local d = Elements.byId[id]
	if not d then return "an unknown thing" end
	return d.description
end

-- Human readable list of starting element names, for prompts and docs.
function Elements.startingNames()
	local names = {}
	for _, id in ipairs(Elements.startingIds) do
		names[#names + 1] = Elements.byId[id].name
	end
	return names
end

-- Sanity check used by the test suite.
function Elements.validate()
	local problems = {}
	for _, id in ipairs(Elements.list) do
		local d = Elements.byId[id]
		if not d.layers or #d.layers == 0 then
			problems[#problems + 1] = id .. " has no layers"
		end
		for _, layer in ipairs(d.layers) do
			if layer ~= "terrain" and layer ~= "structure" and layer ~= "item" then
				problems[#problems + 1] = id .. " has unknown layer " .. tostring(layer)
			end
		end
		if d.work and d.work > 0 and not d.tool then
			problems[#problems + 1] = id .. " needs a tool to be worked"
		end
		if type(d.tool) == "string" and not Elements.exists(d.tool) then
			problems[#problems + 1] = id .. " requires missing tool " .. tostring(d.tool)
		end
		if d.fruit and not Elements.exists(d.fruit) then
			problems[#problems + 1] = id .. " fruits missing item " .. tostring(d.fruit)
		end
		if d.growthTime > 0 and not d.layerSet["structure"] then
			problems[#problems + 1] = id .. " grows but is not a structure"
		end
	end
	return problems
end

return Elements
