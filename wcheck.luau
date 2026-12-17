local World = require("./src/World")
local Worldgen = require("./src/Worldgen")
local w = World.new({ seed = 1 })
Worldgen.generate(w, "meadow", 3)
local function wet()
	local n, kinds = 0, {}
	for y = 1, w.height do for x = 1, w.width do
		local c = w:cell(x, y)
		if c.terrain == "water" and #c.items > 0 then n += 1; for _, it in ipairs(c.items) do kinds[it] = (kinds[it] or 0) + 1 end end
	end end
	local s = {}
	for k, v in pairs(kinds) do s[#s + 1] = k .. "=" .. v end
	return n, table.concat(s, " ")
end
print(w.tick, wet())
for k = 1, 6 do w:step(5000); print(w.tick, wet()) end
