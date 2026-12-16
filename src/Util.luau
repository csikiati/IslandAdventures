--!nonstrict
-- Clawfield :: small shared helpers
-- Pure Luau: no Roblox APIs, no Lune APIs.

local Util = {}

-- Compass order matters for deterministic iteration and docs.
Util.DIR_ORDER = { "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest" }

Util.DIRS = {
	north = { 0, -1 },
	northeast = { 1, -1 },
	east = { 1, 0 },
	southeast = { 1, 1 },
	south = { 0, 1 },
	southwest = { -1, 1 },
	west = { -1, 0 },
	northwest = { -1, -1 },
}

Util.OPPOSITE = {
	north = "south",
	northeast = "southwest",
	east = "west",
	southeast = "northwest",
	south = "north",
	southwest = "northeast",
	west = "east",
	northwest = "southeast",
}

-- Aliases accepted from agents.
Util.DIR_ALIASES = {
	n = "north", north = "north", up = "north",
	ne = "northeast", northeast = "northeast",
	e = "east", east = "east", right = "east",
	se = "southeast", southeast = "southeast",
	s = "south", south = "south", down = "south",
	sw = "southwest", southwest = "southwest",
	w = "west", west = "west", left = "west",
	nw = "northwest", northwest = "northwest",
}

function Util.dir(name)
	if type(name) ~= "string" then return nil end
	return Util.DIR_ALIASES[string.lower(name)]
end

function Util.delta(dirName)
	local d = Util.DIRS[dirName]
	if not d then return nil end
	return d[1], d[2]
end

function Util.clamp(v, lo, hi)
	if v < lo then return lo end
	if v > hi then return hi end
	return v
end

function Util.lerp(a, b, t)
	return a + (b - a) * t
end

function Util.smooth(t)
	t = Util.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

function Util.round(v, places)
	local m = 10 ^ (places or 0)
	return math.floor(v * m + 0.5) / m
end

function Util.sign(v)
	if v > 0 then return 1 elseif v < 0 then return -1 end
	return 0
end

function Util.dist(x1, y1, x2, y2)
	local dx, dy = x2 - x1, y2 - y1
	return math.sqrt(dx * dx + dy * dy)
end

function Util.chebyshev(x1, y1, x2, y2)
	return math.max(math.abs(x2 - x1), math.abs(y2 - y1))
end

-- Nearest of the 8 compass directions for a step vector.
function Util.dirName(dx, dy)
	if dx == 0 and dy == 0 then return "here" end
	local ang = math.atan2(dy, dx)
	local oct = math.floor((ang + math.pi / 8) / (math.pi / 4)) % 8
	-- atan2: east=0, south=+pi/2, west=pi, north=-pi/2
	local names = { "east", "southeast", "south", "southwest", "west", "northwest", "north", "northeast" }
	return names[oct + 1]
end

function Util.copy(t)
	local out = {}
	for k, v in pairs(t) do out[k] = v end
	return out
end

function Util.shallowEqual(a, b)
	if a == b then return true end
	if type(a) ~= "table" or type(b) ~= "table" then return false end
	for k, v in pairs(a) do
		if b[k] ~= v then return false end
	end
	for k in pairs(b) do
		if a[k] == nil then return false end
	end
	return true
end

function Util.sortedKeys(t)
	local keys = {}
	for k in pairs(t) do keys[#keys + 1] = k end
	table.sort(keys, function(a, b)
		if type(a) == type(b) and (type(a) == "number" or type(a) == "string") then
			return a < b
		end
		return tostring(a) < tostring(b)
	end)
	return keys
end

function Util.timeString(tick, dayLength)
	local minutes = math.floor((tick % dayLength) * 24 * 60 / dayLength)
	local hh = math.floor(minutes / 60)
	local mm = minutes % 60
	return string.format("%02d:%02d", hh, mm)
end

-- FNV-1a 32 bit, used for state hashes.
function Util.fnv1a(str)
	local hash = 2166136261
	for i = 1, #str do
		hash = bit32.bxor(hash, string.byte(str, i))
		hash = (hash * 16777619) % 4294967296
	end
	return string.format("%08x", hash)
end

function Util.bresenham(x0, y0, x1, y1, visit)
	local dx = math.abs(x1 - x0)
	local dy = math.abs(y1 - y0)
	local sx = x0 < x1 and 1 or -1
	local sy = y0 < y1 and 1 or -1
	local err = dx - dy
	local x, y = x0, y0
	while true do
		if not visit(x, y) then return false end
		if x == x1 and y == y1 then return true end
		local e2 = 2 * err
		if e2 > -dy then
			err -= dy
			x += sx
		end
		if e2 < dx then
			err += dx
			y += sy
		end
	end
end

function Util.isInteger(n)
	return type(n) == "number" and n == math.floor(n) and n == n and n ~= math.huge and n ~= -math.huge
end

return Util
