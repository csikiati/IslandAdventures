--!nonstrict
-- Clawfield :: renderers.
--
-- Three views of the same state:
--   * ANSI truecolor viewport for a terminal (the "board")
--   * plain text map for logs
--   * SVG export for a browser, which is how the color customization shows off
--
-- Nothing here mutates the world.

local Util = require("./Util")
local Elements = require("./Elements")
local Theme = require("./Theme")

local Render = {}

--------------------------------------------------------------------------------
-- Cell styling
--------------------------------------------------------------------------------

function Render.style(world, x, y, opts)
	opts = opts or {}
	local cell = world:cell(x, y)
	if not cell then
		return " ", { 40, 40, 40 }, { 10, 10, 10 }
	end
	local theme = world.theme
	local glyph = Elements.glyph(cell.terrain)
	local terrainColor = theme:get(cell.terrain)
	local fg, bg = terrainColor.fg, terrainColor.bg

	if cell.structure then
		local color = theme:get(cell.structure)
		glyph = Elements.glyph(cell.structure)
		fg = color.fg
	elseif #cell.items > 0 then
		local item = cell.items[#cell.items]
		local color = theme:get(item)
		glyph = Elements.glyph(item)
		fg = color.fg
	end

	local agent = world:agentAt(x, y)
	if agent then
		glyph = "@"
		fg = theme:agentColor(agent.colorIndex)
	end

	if opts.dim ~= false then
		local light = world.env:lightAt(world, x, y)
		local dim = 0.3 + 0.7 * light
		fg = Theme.scale(fg, dim)
		bg = Theme.scale(bg, 0.45 + 0.55 * light)
	end
	if cell.snow > 0.05 then
		bg = Theme.mix(bg, { 235, 242, 250 }, 0.5 * cell.snow)
	end
	return glyph, fg, bg
end

--------------------------------------------------------------------------------
-- Text helpers
--------------------------------------------------------------------------------

function Render.header(world)
	local env = world.env
	local d = env:describe()
	return string.format(
		"Clawfield | day %d %s %s | %s %d%% | wind %s %.2f | %.1fC | light %.2f | tick %d",
		d.day, d.time, d.season,
		d.weather.kind, math.floor(d.weather.intensity * 100),
		d.wind.dir, d.wind.strength,
		d.temperature, d.light, world.tick
	)
end

function Render.agentLines(world, limit)
	local lines = {}
	local shown = 0
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent then
			shown += 1
			if shown > (limit or 4) then
				lines[#lines + 1] = string.format("... and %d more", world:agentCount() - (limit or 4))
				break
			end
			local hands = #agent.hands > 0 and table.concat(agent.hands, ",") or "-"
			lines[#lines + 1] = string.format(
				"%s@(%d,%d) E%.0f W%.0f C%.0f H%.0f %s [%s]",
				agent.name, agent.x, agent.y,
				agent.energy, agent.hydration, agent.comfort, agent.health,
				agent.status, hands
			)
		end
	end
	return lines
end

function Render.legend(world, mode, perLine)
	mode = mode or "true"
	perLine = perLine or 6
	local lines = {}
	local parts = {}
	for _, id in ipairs(Elements.list) do
		local color = world.theme:get(id)
		parts[#parts + 1] = Theme.fgCode(color.fg, mode) .. Elements.glyph(id) .. Theme.ANSI_RESET
			.. " " .. Elements.name(id)
		if #parts >= perLine then
			lines[#lines + 1] = table.concat(parts, "  ")
			parts = {}
		end
	end
	if #parts > 0 then lines[#lines + 1] = table.concat(parts, "  ") end
	return lines
end

--------------------------------------------------------------------------------
-- Terminal viewport
--------------------------------------------------------------------------------

local function findAgent(world, opts)
	if type(opts.agent) == "table" then return opts.agent end
	if type(opts.agent) == "string" then return world.agents[opts.agent] or world:agentByName(opts.agent) end
	return nil
end

function Render.viewport(world, opts)
	opts = opts or {}
	local mode = opts.color or "true"
	if mode == "none" then return Render.plain(world, opts) end

	local w = math.min(opts.width or 60, world.width)
	local h = math.min(opts.height or 20, world.height)
	local focus = findAgent(world, opts)
	local cx, cy = opts.x, opts.y
	if not (cx and cy) then
		if focus then
			cx, cy = focus.x, focus.y
		else
			cx, cy = math.floor(world.width / 2), math.floor(world.height / 2)
		end
	end
	local x1 = Util.clamp(cx - math.floor(w / 2), 1, world.width - w + 1)
	local y1 = Util.clamp(cy - math.floor(h / 2), 1, world.height - h + 1)

	local lines = { Render.header(world) }
	for y = y1, y1 + h - 1 do
		local row = {}
		for x = x1, x1 + w - 1 do
			local glyph, fg, bg = Render.style(world, x, y, opts)
			row[#row + 1] = Theme.fgCode(fg, mode) .. Theme.bgCode(bg, mode) .. glyph
		end
		row[#row + 1] = Theme.ANSI_RESET
		lines[#lines + 1] = table.concat(row)
	end
	if opts.agents ~= false then
		for _, line in ipairs(Render.agentLines(world, opts.agentLimit)) do
			lines[#lines + 1] = line
		end
	end
	if opts.legend ~= false then
		for _, line in ipairs(Render.legend(world, mode, opts.legendPerLine)) do
			lines[#lines + 1] = line
		end
	end
	return table.concat(lines, "\n")
end

--------------------------------------------------------------------------------
-- Plain text
--------------------------------------------------------------------------------

function Render.plain(world, opts)
	opts = opts or {}
	local w = math.min(opts.width or world.width, world.width)
	local h = math.min(opts.height or world.height, world.height)
	local focus = findAgent(world, opts)
	local cx, cy = opts.x, opts.y
	if not (cx and cy) then
		if focus then
			cx, cy = focus.x, focus.y
		else
			cx, cy = math.floor(world.width / 2), math.floor(world.height / 2)
		end
	end
	local x1 = Util.clamp(cx - math.floor(w / 2), 1, world.width - w + 1)
	local y1 = Util.clamp(cy - math.floor(h / 2), 1, world.height - h + 1)

	local lines = { Render.header(world) }
	for y = y1, y1 + h - 1 do
		local row = {}
		for x = x1, x1 + w - 1 do
			local glyph = Render.style(world, x, y, { dim = false })
			row[#row + 1] = glyph
		end
		lines[#lines + 1] = table.concat(row)
	end
	if opts.agents ~= false then
		for _, line in ipairs(Render.agentLines(world, opts.agentLimit)) do
			lines[#lines + 1] = line
		end
	end
	return table.concat(lines, "\n")
end

function Render.fullMap(world)
	local lines = {}
	for y = 1, world.height do
		local row = {}
		for x = 1, world.width do
			row[#row + 1] = (Render.style(world, x, y, { dim = false }))
		end
		lines[#lines + 1] = table.concat(row)
	end
	return table.concat(lines, "\n")
end

function Render.summary(world)
	local stats = world:statistics()
	local env = world.env:describe()
	local lines = {
		string.format("%s | %s | %dx%d | seed %d | tick %d", world.name, world.scenario, world.width, world.height, world.seed, world.tick),
		string.format("day %d %s %s | %s | %.1fC | wind %s %.2f", env.day, env.time, env.season, env.weather.kind, env.temperature, env.wind.dir, env.wind.strength),
		string.format("agents %d (%d alive)", stats.agents, stats.alive),
	}
	local structureParts = {}
	for _, id in ipairs(Elements.list) do
		local count = stats.structures[id] or 0
		if count > 0 then structureParts[#structureParts + 1] = Elements.name(id) .. " " .. count end
	end
	if #structureParts > 0 then
		lines[#lines + 1] = "structures: " .. table.concat(structureParts, ", ")
	end
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent then
			lines[#lines + 1] = string.format(
				"  %s at (%d,%d) %s | energy %.0f hydration %.0f comfort %.0f health %.0f | hands: %s",
				agent.name, agent.x, agent.y, agent.status,
				agent.energy, agent.hydration, agent.comfort, agent.health,
				#agent.hands > 0 and table.concat(agent.hands, ", ") or "empty"
			)
		end
	end
	return table.concat(lines, "\n")
end

--------------------------------------------------------------------------------
-- SVG export
--------------------------------------------------------------------------------

local function xmlEscape(text)
	text = tostring(text)
	text = text:gsub("&", "&amp;")
	text = text:gsub("<", "&lt;")
	text = text:gsub(">", "&gt;")
	text = text:gsub('"', "&quot;")
	return text
end

function Render.svg(world, opts)
	opts = opts or {}
	local size = opts.cellSize or 10
	local pad = 24
	local mapW = world.width * size
	local mapH = world.height * size
	local legendHeight = 170
	local totalW = mapW + pad * 2
	local totalH = mapH + pad * 2 + legendHeight
	local theme = world.theme

	local parts = {}
	parts[#parts + 1] = string.format(
		'<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">',
		totalW, totalH, totalW, totalH
	)
	parts[#parts + 1] = string.format('<rect width="100%%" height="100%%" fill="%s"/>', Theme.hex(theme:uiColor("night")))
	parts[#parts + 1] = string.format(
		'<text x="%d" y="%d" font-family="monospace" font-size="14" fill="%s">%s</text>',
		pad, 18, Theme.hex(theme:uiColor("text")), xmlEscape(Render.header(world))
	)

	local ox, oy = pad, pad + 8
	for y = 1, world.height do
		for x = 1, world.width do
			local cell = world:cell(x, y)
			local glyph, fg, bg = Render.style(world, x, y, { dim = false })
			local px, py = ox + (x - 1) * size, oy + (y - 1) * size
			parts[#parts + 1] = string.format(
				'<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>',
				px, py, size, size, Theme.hex(bg)
			)
			if glyph ~= "," and glyph ~= "." then
				parts[#parts + 1] = string.format(
					'<text x="%d" y="%d" font-family="monospace" font-size="%d" text-anchor="middle" fill="%s">%s</text>',
					px + size / 2, py + size - 1, size - 1, Theme.hex(fg), xmlEscape(glyph)
				)
			end
			if cell and cell.snow > 0.05 then
				parts[#parts + 1] = string.format(
					'<rect x="%d" y="%d" width="%d" height="%d" fill="#ffffff" opacity="%.2f"/>',
					px, py, size, size, 0.45 * cell.snow
				)
			end
		end
	end

	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent then
			local px = ox + (agent.x - 1) * size + size / 2
			local py = oy + (agent.y - 1) * size + size / 2
			local color = Theme.hex(theme:agentColor(agent.colorIndex))
			parts[#parts + 1] = string.format(
				'<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#ffffff" stroke-width="1.2"/>',
				px, py, size * 0.45, color
			)
			parts[#parts + 1] = string.format(
				'<text x="%.1f" y="%.1f" font-family="monospace" font-size="%d" text-anchor="middle" fill="#101010">@</text>',
				px, py + 2, size - 1
			)
			if opts.agentNames ~= false then
				parts[#parts + 1] = string.format(
					'<text x="%.1f" y="%.1f" font-family="monospace" font-size="8" text-anchor="middle" fill="%s">%s</text>',
					px, py - size * 0.6, Theme.hex(theme:uiColor("text")), xmlEscape(agent.name)
				)
			end
		end
	end

	if opts.nightOverlay ~= false then
		local light = world.env.light
		if light < 0.45 then
			parts[#parts + 1] = string.format(
				'<rect x="%d" y="%d" width="%d" height="%d" fill="#0b1020" opacity="%.2f"/>',
				ox, oy, mapW, mapH, (0.45 - light) * 0.9
			)
		end
	end

	-- Legend
	local legendY = oy + mapH + 24
	parts[#parts + 1] = string.format(
		'<text x="%d" y="%d" font-family="monospace" font-size="12" fill="%s">Elements</text>',
		pad, legendY, Theme.hex(theme:uiColor("text"))
	)
	local col = 0
	local row = 0
	for _, id in ipairs(Elements.list) do
		local color = theme:get(id)
		local lx = pad + col * 180
		local ly = legendY + 14 + row * 16
		parts[#parts + 1] = string.format(
			'<rect x="%d" y="%d" width="10" height="10" fill="%s" stroke="%s" stroke-width="0.5"/>',
			lx, ly - 8, Theme.hex(color.bg), Theme.hex(color.fg)
		)
		parts[#parts + 1] = string.format(
			'<text x="%d" y="%d" font-family="monospace" font-size="10" fill="%s">%s %s</text>',
			lx + 14, ly, Theme.hex(theme:uiColor("muted")), xmlEscape(Elements.glyph(id)), xmlEscape(Elements.name(id))
		)
		col += 1
		if col >= 6 then
			col = 0
			row += 1
		end
	end

	parts[#parts + 1] = "</svg>"
	return table.concat(parts, "\n")
end

return Render

