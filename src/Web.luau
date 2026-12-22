--!nonstrict
-- Clawfield :: live web map.
--
-- Two jobs:
--   * Web.data(world, info) builds the compact JSON snapshot the browser polls
--     from GET /live/data (terrain as a string, only interesting cells, rounded
--     agent stats, recent events, resolved theme colors).
--   * Web.page() returns a single self-contained HTML document (inline CSS and
--     JS, no network assets) that draws the board on a canvas and lets an
--     operator watch and steer the world.
--
-- Nothing here mutates the world.

local Json = require("./Json")
local Elements = require("./Elements")
local Fire = require("./Fire")
local Theme = require("./Theme")
local WebStyle = require("./WebStyle")
local WebCore = require("./WebCore")
local WebBoard = require("./WebBoard")
local WebInput = require("./WebInput")
local WebDom = require("./WebDom")
local WebUi = require("./WebUi")

local Web = {}

-- Icon mode uses common emoji so the board reads like a board game. Systems
-- without a color emoji font can switch to Glyphs mode, which uses the same
-- ASCII glyphs as the terminal renderer.
Web.emoji = {
	grass = "🌿", water = "🌊", dirt = "🟫",
	rock = "🪨", flower = "🌸", tree = "🌳", house = "🏠", hollow = "⛰️", log = "🪵",
	stone = "🧱", stump = "🪵", sprout = "🌱", sapling = "🌲", sculpture = "🗿", scaffold = "🚧",
	apple = "🍎", seed = "🌰", axe = "🪓", chisel = "⛏️", knife = "🔪",
	stick = "🥢", brand = "🪔", fire = "🔥",
}

function Web.icon(id)
	return Web.emoji[id] or Elements.glyph(id) or "?"
end

local TERRAIN_CHAR = { grass = "g", water = "w", dirt = "d" }
local EVENT_KEYS = { "seq", "kind", "tick", "x", "y", "text", "agent", "volume", "loud", "range", "item", "target", "name", "by", "action" }

local function publicEvent(ev)
	local out = {}
	for _, key in ipairs(EVENT_KEYS) do
		local value = ev[key]
		if type(value) == "string" or type(value) == "number" or type(value) == "boolean" then
			out[key] = value
		end
	end
	if out.kind == nil then out.kind = "event" end
	return out
end

local function publicAgent(agent)
	local hands = Json.array({})
	for i, item in ipairs(agent.hands or {}) do hands[i] = item end
	local wear = {}
	for item, left in pairs(agent.toolWear or {}) do wear[item] = left end
	return {
		id = agent.id,
		name = agent.name,
		colorIndex = agent.colorIndex or 1,
		x = agent.x,
		y = agent.y,
		facing = agent.facing or "south",
		energy = math.floor((agent.energy or 100) * 10 + 0.5) / 10,
		hydration = math.floor((agent.hydration or 100) * 10 + 0.5) / 10,
		comfort = math.floor((agent.comfort or 0) * 10 + 0.5) / 10,
		health = math.floor((agent.health or 0) * 10 + 0.5) / 10,
		wetness = math.floor((agent.wetness or 0) * 100 + 0.5) / 100,
		status = agent.status or "comfortable",
		alive = agent.alive ~= false,
		hands = hands,
		toolWear = wear,
		actions = agent.actions or 0,
		joinedAt = agent.joinedAt or 0,
	}
end

local function themePublic(theme)
	local elements = {}
	for _, id in ipairs(Elements.list) do
		local color = theme:get(id)
		elements[id] = { fg = Theme.hex(color.fg), bg = Theme.hex(color.bg) }
	end
	local fire = theme:get("fire")
	elements.fire = { fg = Theme.hex(fire.fg), bg = Theme.hex(fire.bg) }
	local agents = Json.array({})
	local list = theme.agents or {}
	for i = 1, #list do agents[i] = Theme.hex(list[i]) end
	local ui = {}
	for name, rgb in pairs(theme.ui or {}) do ui[name] = Theme.hex(rgb) end
	return {
		palette = theme.palette or "meadow",
		overrides = theme.overrides or {},
		elements = elements,
		agents = agents,
		ui = ui,
	}
end

function Web.data(world, info)
	info = info or {}
	local terrain = table.create(world.width * world.height)
	local records = Json.array({})
	local idx = 0
	for i, cell in ipairs(world.cells) do
		idx = i - 1
		terrain[i] = TERRAIN_CHAR[cell.terrain] or "g"
		if (cell.moisture or 0) >= world.PUDDLE and cell.terrain ~= "water" then
			local px, py = world:coords(i)
			if world:puddleAt(px, py) then terrain[i] = "w" end          -- a puddle shows as water
		end
		local rec = nil
		local function ensure()
			if not rec then
				rec = { i = idx }
				records[#records + 1] = rec
			end
			return rec
		end
		if cell.structure then ensure().s = cell.structure
		elseif (cell.fire or 0) > 0 then ensure().s = "fire" end      -- a burning cell shows as a fire
		if #cell.items > 0 then
			local items = {}
			for k, item in ipairs(cell.items) do items[k] = item end
			ensure().items = items
		end
		if (cell.snow or 0) > 0.005 then ensure().snow = math.floor(cell.snow * 100 + 0.5) / 100 end
		if (cell.growth or 0) > 0 then ensure().growth = math.floor(cell.growth * 100 + 0.5) / 100 end
		if (cell.fruit or 0) > 0 then ensure().fruit = cell.fruit end
		if (cell.polish or 0) > 0 then ensure().polish = cell.polish end
		if (cell.work or 0) > 0 then ensure().work = cell.work end
		if cell.blueprint and cell.structure == "scaffold" then ensure().blueprint = "house" end
	end

	local agents = Json.array({})
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent then agents[#agents + 1] = publicAgent(agent) end
	end

	local events = Json.array({})
	for _, ev in ipairs(world.events:recent(200)) do        -- the page keeps its own longer history (by seq)
		events[#events + 1] = publicEvent(ev)
	end

	local elements = {}
	local order = Json.array({})
	for i, id in ipairs(Elements.list) do
		local def = Elements.get(id)
		local layers = {}
		for k, layer in ipairs(def.layers or {}) do layers[k] = layer end
		elements[id] = {
			name = def.name or id,
			glyph = def.glyph or "?",
			icon = Web.icon(id),
			layers = layers,
		}
		order[i] = id
	end
	-- a burning cell is not an element, but the map and its legend show it as one
	elements.fire = { name = "fire", glyph = "f", icon = Web.icon("fire"), layers = { "structure" } }
	order[#order + 1] = "fire"

	local palettes = Json.array(Theme.paletteNames())
	local env = world.env:describe()
	local counts = world:statistics()
	local burning = 0
	for _ in pairs(Fire.burning(world)) do burning += 1 end
	counts.structures.fire = burning

	return {
		ok = true,
		name = world.name,
		scenario = world.scenario,
		seed = world.seed,
		width = world.width,
		height = world.height,
		tick = world.tick,
		paused = info.paused and true or false,
		tickInterval = info.tickInterval or 500,
		maxAgents = info.maxAgents or 16,
		time = env,
		terrain = table.concat(terrain),
		records = records,
		agents = agents,
		events = events,
		counts = counts,
		order = order,
		elements = elements,
		theme = themePublic(world.theme),
		palettes = palettes,
	}
end

local HEAD = [====[<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="description" content="Clawfield live world map: a 100x100 board-game style meadow for multiplayer AI simulations.">
<link rel="icon" href="data:image/svg+xml,%3Csvg viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E%F0%9F%8C%BE%3C/text%3E%3C/svg%3E">
<title>Clawfield · live map</title>
<style>
]====]

local BODY = [====[
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <div class="brand-mark" aria-hidden="true">🌾</div>
    <div>
      <h1>Clawfield <span class="live-pill" id="livePill" data-mode="auth"><span class="dot"></span><span id="statusText">locked</span></span></h1>
      <p class="sub" id="worldLine">live world · connecting…</p>
    </div>
  </div>
  <div class="chips">
    <span class="chip" id="chipTick">…</span>
    <span class="chip" id="chipTime">…</span>
    <span class="chip" id="chipWeather">…</span>
    <span class="chip" id="chipTemp">…</span>
    <span class="chip" id="chipWind">…</span>
    <span class="chip" id="chipLight">…</span>
  </div>
</header>

<main class="layout">
  <section class="board-col">
    <div class="map-card">
      <div class="map-toolbar">
        <div class="seg" role="group" aria-label="Icon style">
          <button type="button" class="segbtn active" id="modeEmoji" aria-pressed="true" title="Show emoji icons">😀 Icons</button>
          <button type="button" class="segbtn" id="modeGlyph" aria-pressed="false" title="Show classic ASCII glyphs"># Glyphs</button>
        </div>
        <div class="toolbar-spacer"></div>
        <div class="zoom-group" role="group" aria-label="Zoom">
          <button type="button" class="tbtn" id="zoomOut" title="Zoom out" aria-label="Zoom out">−</button>
          <span class="zoom-label" id="zoomLabel">1.0×</span>
          <button type="button" class="tbtn" id="zoomIn" title="Zoom in" aria-label="Zoom in">+</button>
          <button type="button" class="tbtn wide" id="zoomFit" title="Fit the whole board">Fit</button>
        </div>
      </div>
      <div class="map-wrap" id="mapWrap" tabindex="0" aria-label="World board. Drag to pan, scroll to zoom, click a cell to inspect.">
        <canvas id="mapCanvas"></canvas>
        <canvas id="fxCanvas" aria-hidden="true"></canvas>
        <div class="hint">Drag to pan · scroll to zoom · click a cell · double-click to zoom in</div>
        <div class="tooltip" id="tooltip" hidden></div>
        <div class="board-loading" id="boardLoading" hidden><div class="spinner"></div><span>Connecting…</span></div>
        <div class="auth" id="authPanel" hidden>
          <form class="auth-card" id="authForm" autocomplete="off">
            <div class="auth-mark" aria-hidden="true">🔑</div>
            <h2>Operator access</h2>
            <p>This live map streams the whole world, so it asks for the operator token printed when the server starts. The token stays in this browser only.</p>
            <label class="sr-only" for="tokenInput">Operator token</label>
            <input id="tokenInput" type="password" placeholder="op_…" spellcheck="false" autocapitalize="off" autocomplete="off">
            <button type="submit" class="btn primary">Open the live map</button>
            <p class="auth-err" id="authError" role="alert"></p>
          </form>
        </div>
        <div class="toast" id="toast" role="status" aria-live="polite"></div>
      </div>
      <div class="map-foot"><span class="selection" id="selectionLine">Tip: click an agent token or card to zoom in · click a cell to inspect · drag to pan · scroll to zoom.</span></div>
    </div>
  </section>

  <aside class="side-col">
    <section class="panel">
      <div class="panel-head"><h2>Operator desk</h2><span class="muted" id="connState">not connected</span></div>
      <div class="controls">
        <button type="button" class="btn primary" id="btnPause" disabled title="Pause the world ticker">⏸ Pause</button>
        <button type="button" class="btn" id="btnStep1" disabled title="Advance one tick">+1 tick</button>
        <button type="button" class="btn" id="btnStep10" disabled title="Advance ten ticks">+10</button>
        <button type="button" class="btn" id="btnStep60" disabled title="Advance sixty ticks (one game hour)">+60</button>
      </div>
      <div class="field-grid">
        <label class="field">Speed
          <select id="speedSelect" disabled>
            <option value="2000">0.25× · 2000 ms</option>
            <option value="1000">0.5× · 1000 ms</option>
            <option value="500" selected>1× · 500 ms</option>
            <option value="250">2× · 250 ms</option>
            <option value="125">4× · 125 ms</option>
            <option value="50">10× · 50 ms</option>
            <option value="25">20× · 25 ms</option>
          </select>
        </label>
        <label class="field">Weather
          <select id="weatherSelect" disabled>
            <option value="sunshine">☀️ Sunshine</option>
            <option value="cloudy">☁️ Cloudy</option>
            <option value="rain">🌧️ Rain</option>
            <option value="storm">⛈️ Storm</option>
            <option value="snow">❄️ Snow</option>
          </select>
        </label>
        <label class="field">Palette
          <select id="paletteSelect" disabled></select>
        </label>
        <div class="field">Session
          <button type="button" class="btn ghost" id="btnForget" disabled title="Forget the saved operator token">Forget token</button>
        </div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head"><h2>Inhabitants</h2><span class="muted" id="agentCount">—</span></div>
      <div class="agents" id="agentsList"><p class="empty">Connect to see who lives in the meadow.</p></div>
    </section>

    <section class="panel">
      <div class="panel-head"><h2>Cell inspector</h2><button type="button" class="linkbtn" id="clearPick" hidden>Clear</button></div>
      <div id="inspector"><p class="empty">Click any cell on the board to inspect it. Hover for a quick tooltip.</p></div>
    </section>

    <section class="panel">
      <div class="panel-head"><h2>Events</h2><span class="muted" id="eventCount"></span></div>
      <div class="ev-filters">
        <select id="evWho" aria-label="Show events of"><option value="">Everyone</option></select>
        <select id="evKind" aria-label="Show events of kind"><option value="">All events</option></select>
        <button type="button" class="ev-pause" id="evPause" title="Hold the list still (events keep being collected)">⏸</button>
      </div>
      <div class="events" id="eventsList"><p class="empty">Nothing has happened yet.</p></div>
    </section>

    <section class="panel">
      <div class="panel-head"><h2>Elements &amp; colors</h2><span class="muted">pick a swatch</span></div>
      <div class="legend" id="legend"><p class="empty">Legend loads with the world.</p></div>
    </section>
  </aside>
</main>

<script>
(function () {
'use strict';
]====]

local TAIL = [====[
})();
</script>
</body>
</html>
]====]

function Web.script()
	return table.concat({
		"(function () {\n'use strict';\n",
		WebCore, "\n", WebBoard, "\n", WebInput, "\n", WebDom, "\n", WebUi,
		"\n})();\n",
	})
end

function Web.page()
	return table.concat({ HEAD, WebStyle, BODY, WebCore, "\n", WebBoard, "\n", WebInput, "\n", WebDom, "\n", WebUi, TAIL })
end

return Web
