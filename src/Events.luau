--!nonstrict
-- Clawfield :: event log.
-- Everything that happens is recorded here: speech, tool noise, growth,
-- weather turns. Hearing reads it; agents observe a slice of it.

local Events = {}
Events.__index = Events

function Events.new(limit)
	return setmetatable({
		items = {},
		limit = limit or 400,
		seq = 0,
	}, Events)
end

function Events:add(ev)
	self.seq += 1
	ev.seq = self.seq
	self.items[#self.items + 1] = ev
	while #self.items > self.limit do
		table.remove(self.items, 1)
	end
	return ev.seq
end

-- Events strictly newer than tick, optionally filtered.
function Events:since(tick, opts)
	opts = opts or {}
	local out = {}
	local limit = opts.limit or 200
	local kinds = opts.kinds
	for _, ev in ipairs(self.items) do
		if ev.tick > tick then
			local keep = true
			if kinds and not kinds[ev.kind] then keep = false end
			if keep and opts.x and opts.y and opts.radius then
				local dx, dy = ev.x - opts.x, ev.y - opts.y
				if dx * dx + dy * dy > opts.radius * opts.radius then keep = false end
			end
			if keep then out[#out + 1] = ev end
		end
	end
	if #out > limit then
		local tail = {}
		for i = #out - limit + 1, #out do tail[#tail + 1] = out[i] end
		return tail
	end
	return out
end

function Events:recent(n)
	local out = {}
	local start = math.max(1, #self.items - (n or 10) + 1)
	for i = start, #self.items do out[#out + 1] = self.items[i] end
	return out
end

function Events:last(kind)
	for i = #self.items, 1, -1 do
		if self.items[i].kind == kind then return self.items[i] end
	end
	return nil
end

function Events:prune(tick, maxAge)
	local keep = {}
	for _, ev in ipairs(self.items) do
		if tick - ev.tick <= maxAge then keep[#keep + 1] = ev end
	end
	self.items = keep
end

function Events:clear()
	self.items = {}
end

function Events:toTable()
	local items = {}
	for _, ev in ipairs(self.items) do
		items[#items + 1] = ev
	end
	return { seq = self.seq, items = items }
end

function Events.fromTable(tbl, limit)
	local self = Events.new(limit or 400)
	tbl = tbl or {}
	self.seq = tbl.seq or 0
	for _, ev in ipairs(tbl.items or {}) do
		self.items[#self.items + 1] = ev
	end
	return self
end

return Events
