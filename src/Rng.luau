--!nonstrict
-- Clawfield :: deterministic xorshift32 random numbers.
-- math.random is host dependent; this stream is not, so worlds replay exactly.

local Rng = {}
Rng.__index = Rng

local TWO32 = 4294967296

local function normalizeSeed(seed)
	local n = tonumber(seed) or 1
	n = math.floor(n) % TWO32
	if n < 0 then n += TWO32 end
	if n == 0 then n = 0x9E3779B9 end
	return n
end

function Rng.new(seed)
	local self = setmetatable({}, Rng)
	self:reseed(seed)
	return self
end

function Rng:reseed(seed)
	self.state = normalizeSeed(seed)
	-- Warm up so nearby seeds diverge immediately.
	for _ = 1, 8 do self:next() end
end

function Rng:next()
	local x = self.state
	x = bit32.bxor(x, bit32.lshift(x, 13))
	x = bit32.bxor(x, bit32.rshift(x, 17))
	x = bit32.bxor(x, bit32.lshift(x, 5))
	self.state = x
	return x
end

function Rng:float()
	return self:next() / TWO32
end

-- Inclusive integer range.
function Rng:int(lo, hi)
	if hi < lo then lo, hi = hi, lo end
	return lo + (self:next() % (hi - lo + 1))
end

function Rng:chance(p)
	return self:float() < p
end

function Rng:pick(list)
	if #list == 0 then return nil end
	return list[self:int(1, #list)]
end

function Rng:shuffle(list)
	for i = #list, 2, -1 do
		local j = self:int(1, i)
		list[i], list[j] = list[j], list[i]
	end
	return list
end

-- Weighted choice from { {value=..., weight=...}, ... }
function Rng:weighted(entries)
	local total = 0
	for _, e in ipairs(entries) do total += e.weight end
	if total <= 0 then return entries[1] and entries[1].value end
	local roll = self:float() * total
	for _, e in ipairs(entries) do
		roll -= e.weight
		if roll <= 0 then return e.value end
	end
	return entries[#entries].value
end

function Rng:save()
	return self.state
end

function Rng:load(state)
	self.state = normalizeSeed(state)
end

return Rng
