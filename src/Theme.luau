--!nonstrict
-- Clawfield :: colors.
--
-- Colors are data, never hardcoded in the renderer. A theme is a palette name
-- plus per-element overrides, so a run can be re-skinned live and a snapshot
-- restores exactly the same colors.

local Util = require("./Util")
local Elements = require("./Elements")

local Theme = {}

local function hexToRgb(hex)
	hex = tostring(hex):gsub("#", "")
	if #hex == 3 then
		hex = hex:sub(1, 1):rep(2) .. hex:sub(2, 2):rep(2) .. hex:sub(3, 3):rep(2)
	end
	local n = tonumber(hex, 16)
	if not n or #hex ~= 6 then return { 255, 0, 255 } end
	return {
		math.floor(n / 65536) % 256,
		math.floor(n / 256) % 256,
		n % 256,
	}
end

local function rgbToHex(rgb)
	return string.format("#%02x%02x%02x", rgb[1], rgb[2], rgb[3])
end

local function clampChannel(v)
	return math.floor(Util.clamp(v, 0, 255) + 0.5)
end

local function mix(a, b, t)
	return {
		clampChannel(Util.lerp(a[1], b[1], t)),
		clampChannel(Util.lerp(a[2], b[2], t)),
		clampChannel(Util.lerp(a[3], b[3], t)),
	}
end

local function scale(rgb, f)
	return { clampChannel(rgb[1] * f), clampChannel(rgb[2] * f), clampChannel(rgb[3] * f) }
end

local function luminance(rgb)
	return (0.2126 * rgb[1] + 0.7152 * rgb[2] + 0.0722 * rgb[3]) / 255
end

local function grayscale(rgb)
	local l = clampChannel(luminance(rgb) * 255)
	return { l, l, l }
end

local function saturate(rgb, amount)
	local gray = grayscale(rgb)
	return mix(gray, rgb, amount)
end

local function parseColor(spec, fallback)
	if spec == nil then return fallback end
	if type(spec) == "string" then
		return hexToRgb(spec)
	end
	if type(spec) == "table" then
		if spec[1] and spec[2] and spec[3] then
			return { clampChannel(spec[1]), clampChannel(spec[2]), clampChannel(spec[3]) }
		end
		if spec.r and spec.g and spec.b then
			return { clampChannel(spec.r), clampChannel(spec.g), clampChannel(spec.b) }
		end
		if spec.hex then return hexToRgb(spec.hex) end
	end
	return fallback
end

Theme.parseColor = parseColor
Theme.hex = rgbToHex
Theme.mix = mix
Theme.scale = scale
Theme.luminance = luminance

--------------------------------------------------------------------------------
-- Base palette (meadow)
--------------------------------------------------------------------------------

local BASE = {
	grass = { "#7cc24a", "#29451f" },
	water = { "#59c7f0", "#123c5c" },
	dirt = { "#a07a52", "#463222" },
	rock = { "#c2c2c2", "#3b3b3b" },
	tree = { "#3f9a55", "#29451f" },
	flower = { "#ff74b0", "#29451f" },
	apple = { "#e8574f", "#29451f" },
	seed = { "#e3c97b", "#29451f" },
	axe = { "#d7dee2", "#29451f" },
	chisel = { "#b9c4cb", "#29451f" },
	knife = { "#f2f5f7", "#29451f" },
	house = { "#e0a267", "#5a3a22" },
	hollow = { "#8d8270", "#3b352b" },
	log = { "#b07a4d", "#29451f" },
	stick = { "#9c7a55", "#29451f" },
	brand = { "#ff8a2a", "#29451f" },
	fire = { "#ff7a1a", "#3a2a12" },      -- not an element: a burning cell, shown on the map
	stone = { "#a8a8a8", "#29451f" },
	stump = { "#8f6a48", "#29451f" },
	sprout = { "#a5d96b", "#29451f" },
	sapling = { "#6fc46f", "#29451f" },
	sculpture = { "#e8e8e8", "#29451f" },
	scaffold = { "#d8b23c", "#29451f" },
}

local AGENTS = {
	"#ff8a65", "#64b5f6", "#ba68c8", "#ffd54f", "#4db6ac",
	"#f06292", "#aed581", "#9575cd", "#ffb74d", "#90a4ae",
}

local UI = {
	text = "#e9eef2",
	muted = "#9aa4ad",
	good = "#7bd88f",
	warn = "#ffcc66",
	bad = "#ff6b6b",
	rain = "#5aa9e6",
	snow = "#ffffff",
	sun = "#ffd54f",
	wind = "#b0bec5",
	night = "#0b1020",
	paper = "#f6f1e3",
}

Theme.palettes = {
	meadow = { elements = BASE, agents = AGENTS, ui = UI },
	dusk = { elements = BASE, agents = AGENTS, ui = UI, variant = "dusk" },
	paper = { elements = BASE, agents = AGENTS, ui = UI, variant = "paper" },
	contrast = { elements = BASE, agents = AGENTS, ui = UI, variant = "contrast" },
	mono = { elements = BASE, agents = AGENTS, ui = UI, variant = "mono" },
}

local function variantColor(rgb, bg, kind)
	if kind == "dusk" then
		if bg then
			return mix(scale(rgb, 0.72), hexToRgb("#1b2a4a"), 0.18)
		end
		return scale(mix(rgb, hexToRgb("#1b2a4a"), 0.22), 0.9)
	elseif kind == "paper" then
		if bg then
			return mix(hexToRgb("#f6f1e3"), rgb, 0.16)
		end
		return mix(scale(rgb, 0.55), hexToRgb("#2b2b2b"), 0.45)
	elseif kind == "contrast" then
		if bg then
			return hexToRgb("#0a0a0a")
		end
		return scale(saturate(rgb, 1.55), 1.15)
	elseif kind == "mono" then
		if bg then
			local g = clampChannel(18 + luminance(rgb) * 22)
			return { g, g, g }
		end
		return grayscale(rgb)
	end
	return rgb
end

--------------------------------------------------------------------------------
-- Theme object
--------------------------------------------------------------------------------

local ThemeMT = {}
ThemeMT.__index = Theme

function Theme.new(paletteName, overrides)
	local self = setmetatable({}, ThemeMT)
	self.palette = Theme.palettes[paletteName] and paletteName or "meadow"
	self.overrides = {}
	self.colors = {}
	self.agents = {}
	self.ui = {}
	self:reset()
	if overrides then self:apply(overrides) end
	return self
end

function Theme:reset()
	local p = Theme.palettes[self.palette]
	local kind = p.variant
	self.colors = {}
	local ids = table.clone(Elements.list)
	ids[#ids + 1] = "fire"           -- a burning cell: not an element, but drawn on the map
	for _, id in ipairs(ids) do
		local pair = BASE[id] or { "#ff00ff", "#000000" }
		local fg = hexToRgb(pair[1])
		local bg = hexToRgb(pair[2])
		if kind then
			fg = variantColor(fg, false, kind)
			bg = variantColor(bg, true, kind)
		end
		self.colors[id] = { fg = fg, bg = bg }
	end
	self.agents = {}
	for i, hex in ipairs(p.agents) do
		self.agents[i] = hexToRgb(hex)
	end
	self.ui = {}
	for name, hex in pairs(p.ui) do
		self.ui[name] = hexToRgb(hex)
	end
	-- Re-apply explicit overrides after a palette change.
	for id, spec in pairs(self.overrides) do
		self:set(id, spec)
	end
end

function Theme:get(id)
	return self.colors[id] or self.colors.rock or { fg = { 255, 0, 255 }, bg = { 0, 0, 0 } }
end

function Theme:agentColor(index)
	if #self.agents == 0 then return { 255, 255, 255 } end
	local i = ((index - 1) % #self.agents) + 1
	return self.agents[i]
end

function Theme:uiColor(name)
	return self.ui[name] or { 255, 255, 255 }
end

-- spec: "#rrggbb" (fg only) | {fg=..., bg=...} | {r,g,b}
function Theme:set(id, spec)
	local current = self.colors[id] or { fg = { 255, 255, 255 }, bg = { 0, 0, 0 } }
	local fg, bg = current.fg, current.bg
	if type(spec) == "string" or (type(spec) == "table" and (spec[1] or spec.r or spec.hex)) then
		fg = parseColor(spec, fg)
	elseif type(spec) == "table" then
		fg = parseColor(spec.fg, fg)
		bg = parseColor(spec.bg, bg)
	end
	self.colors[id] = { fg = fg, bg = bg }
	self.overrides[id] = { fg = rgbToHex(fg), bg = rgbToHex(bg) }
	return true
end

function Theme:setPalette(name)
	if not Theme.palettes[name] then return false, "unknown palette '" .. tostring(name) .. "'" end
	self.palette = name
	self.overrides = {}
	self:reset()
	return true
end

-- Accepts {palette=..., elements={...}, agents={...}, ui={...}} or a flat map.
function Theme:apply(tbl)
	if type(tbl) ~= "table" then return false, "theme must be a table" end
	if tbl.palette then
		local ok, err = self:setPalette(tbl.palette)
		if not ok then return false, err end
	end
	local elements = tbl.elements or tbl.colors
	if type(elements) == "table" then
		for id, spec in pairs(elements) do
			if Elements.exists(id) then
				self:set(id, spec)
			elseif type(spec) == "table" then
				-- allow setting an unknown id's colors anyway
				self:set(id, spec)
			end
		end
	end
	for id, spec in pairs(tbl) do
		if id ~= "palette" and id ~= "elements" and id ~= "colors" and id ~= "agents" and id ~= "ui" then
			if Elements.exists(id) then
				self:set(id, spec)
			end
		end
	end
	if type(tbl.agents) == "table" then
		self.agents = {}
		for i, spec in ipairs(tbl.agents) do
			self.agents[i] = parseColor(spec, { 255, 255, 255 })
		end
	end
	if type(tbl.ui) == "table" then
		for name, spec in pairs(tbl.ui) do
			self.ui[name] = parseColor(spec, self.ui[name] or { 255, 255, 255 })
		end
	end
	return true
end

function Theme:toTable()
	return {
		palette = self.palette,
		overrides = self.overrides,
	}
end

function Theme.fromTable(tbl)
	tbl = tbl or {}
	local theme = Theme.new(tbl.palette or "meadow")
	if tbl.overrides then
		for id, spec in pairs(tbl.overrides) do
			theme:set(id, spec)
		end
	end
	return theme
end

function Theme.paletteNames()
	local names = {}
	for name in pairs(Theme.palettes) do names[#names + 1] = name end
	table.sort(names)
	return names
end

--------------------------------------------------------------------------------
-- Terminal color helpers
--------------------------------------------------------------------------------

local function to256(rgb)
	local r = math.floor(rgb[1] / 51 + 0.5)
	local g = math.floor(rgb[2] / 51 + 0.5)
	local b = math.floor(rgb[3] / 51 + 0.5)
	return 16 + 36 * r + 6 * g + b
end

function Theme.fgCode(rgb, mode)
	if mode == "none" then return "" end
	if mode == "256" then return string.format("\27[38;5;%dm", to256(rgb)) end
	return string.format("\27[38;2;%d;%d;%dm", rgb[1], rgb[2], rgb[3])
end

function Theme.bgCode(rgb, mode)
	if mode == "none" then return "" end
	if mode == "256" then return string.format("\27[48;5;%dm", to256(rgb)) end
	return string.format("\27[48;2;%d;%d;%dm", rgb[1], rgb[2], rgb[3])
end

Theme.ANSI_RESET = "\27[0m"

return Theme
