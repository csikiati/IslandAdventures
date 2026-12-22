--!nonstrict
-- Clawfield :: host-agnostic HTTP routing.
--
-- This module knows nothing about sockets. It takes a plain request table
--   { method, path, query, headers, body }
-- and returns a plain response table
--   { status, headers, body }
-- so the whole protocol can be tested from the Luau CLI. The Lune entry point
-- (server.luau) only parses sockets, calls Server:handle and runs the ticker.

local Util = require("./Util")
local Json = require("./Json")
local Theme = require("./Theme")
local Environment = require("./Environment")
local World = require("./World")
local Worldgen = require("./Worldgen")
local Api = require("./Api")
local Physical = require("./Physical")
local Render = require("./Render")
local Agents = require("./Agents")
local Actions = require("./Actions")
local Web = require("./Web")

local Server = {}
Server.__index = Server

Server.VERSION = "clawfield/1"
Server.MAX_BODY = 8 * 1024 * 1024
Server.MAX_AGENTS = 16

local JSON_HEADERS = {
	["Content-Type"] = "application/json; charset=utf-8",
	["Cache-Control"] = "no-store",
}

local function json(status, payload)
	return { status = status, headers = JSON_HEADERS, body = Json.encode(payload) }
end

local function fail(status, message, extra)
	local body = { ok = false, error = message }
	if extra then
		for k, v in pairs(extra) do body[k] = v end
	end
	return json(status, body)
end

local function text(status, body, contentType)
	return {
		status = status,
		headers = {
			["Content-Type"] = contentType .. "; charset=utf-8",
			["Cache-Control"] = "no-store",
		},
		body = body,
	}
end

local function header(headers, name)
	if type(headers) ~= "table" then return nil end
	local direct = headers[name]
	if direct ~= nil then return direct end
	local wanted = string.lower(name)
	for k, v in pairs(headers) do
		if type(k) == "string" and string.lower(k) == wanted then return v end
	end
	return nil
end

local function bearer(headers)
	local auth = header(headers, "authorization")
	if type(auth) ~= "string" then return nil end
	return string.match(auth, "^[Bb]earer%s+(.+)$")
end

local function queryInt(query, key, default, lo, hi)
	local raw = query[key]
	local n = tonumber(raw)
	if not n then return default end
	n = math.floor(n)
	if lo and n < lo then n = lo end
	if hi and n > hi then n = hi end
	return n
end

local function queryBool(query, key, default)
	local raw = query[key]
	if raw == nil then return default end
	if raw == false or raw == "0" or raw == "false" or raw == "no" then return false end
	return true
end

local function cleanName(raw)
	if type(raw) ~= "string" then return nil end
	local name = raw:gsub("%c", ""):gsub("^%s+", ""):gsub("%s+$", "")
	if #name == 0 or #name > 24 then return nil end
	return name
end

local function decodeBody(body)
	if body == nil or body == "" then return {} end
	if type(body) ~= "string" then return nil, "body must be text" end
	if #body > Server.MAX_BODY then return nil, "payload too large" end
	local trimmed = body:match("^%s*(.-)%s*$")
	if not trimmed:match("^[%[{]") then
		-- A bare action word in /input is convenient for curl users.
		return { type = trimmed }
	end
	local value, err = Json.decode(body)
	if value == nil or value == Json.null then return nil, err or "invalid JSON" end
	if type(value) ~= "table" then return nil, "expected a JSON object" end
	return value
end

local function addColors(colors, source, prefix)
	for id, color in pairs(source) do
		if type(color) == "string" then
			colors[prefix and (prefix .. "_" .. id) or id] = color
		end
	end
	return colors
end

--------------------------------------------------------------------------------
-- Construction
--------------------------------------------------------------------------------

function Server.new(world, opts)
	opts = opts or {}
	local self = setmetatable({}, Server)
	self.world = world
	self.operatorToken = opts.operatorToken or ""
	self.savePath = opts.savePath
	self.tickInterval = opts.tickInterval or 500
	self.paused = opts.paused or false
	self.maxAgents = opts.maxAgents or Server.MAX_AGENTS
	self.startedAt = opts.startedAt or 0
	self.fs = opts.fs -- { read = fn(path) -> string?, write = fn(path, contents) -> bool?, err }
	self.requestCount = 0
	self.lastError = nil
	return self
end

function Server:isOperator(request)
	local token = self.operatorToken
	if type(token) ~= "string" or #token == 0 then return false end
	local supplied = header(request.headers, "x-operator")
		or header(request.headers, "x-session")
		or bearer(request.headers)
		or request.query.operator
		or request.query.token
	return type(supplied) == "string" and supplied == token
end

function Server:sessionToken(request)
	return header(request.headers, "x-session") or bearer(request.headers) or request.query.session
end

function Server:agentFor(request)
	local token = self:sessionToken(request)
	if type(token) ~= "string" then return nil end
	local id = self.world.sessions[token]
	if not id then return nil end
	local agent = self.world.agents[id]
	if not agent then return nil end
	return agent, token
end

function Server:issueSession(agentId)
	local world = self.world
	local token
	repeat
		token = string.format("s%08x%08x", world.rng:next(), world.rng:next())
	until not world.sessions[token]
	world.sessions[token] = agentId
	return token
end

function Server:summary()
	return {
		ok = true,
		name = self.world.name,
		format = Server.VERSION,
		tick = self.world.tick,
		paused = self.paused,
		tickInterval = self.tickInterval,
		agents = self.world:agentCount(),
		scenario = self.world.scenario,
		size = { self.world.width, self.world.height },
	}
end

--------------------------------------------------------------------------------
-- Agent endpoints
--------------------------------------------------------------------------------

function Server:join(request)
	local body = {}
	if type(request.body) == "string" and #request.body > 0 and request.body:match("^%s*{") then
		local parsed, err = decodeBody(request.body)
		if not parsed then return fail(400, "invalid JSON: " .. tostring(err)) end
		body = parsed
	end
	local name = cleanName(body.name or request.query.name or request.query.agent)
	if not name then return fail(400, "give a name: POST /join?name=Ada or {\"name\": \"Ada\"}") end
	if self.world:agentCount() >= self.maxAgents then
		return fail(403, "the world is full (" .. self.maxAgents .. " agents)")
	end
	local opts = { name = name }
	if body.x and body.y then
		opts.x = tonumber(body.x) or tonumber(request.query.x)
		opts.y = tonumber(body.y) or tonumber(request.query.y)
	end
	local facing = body.facing or request.query.facing
	if facing then opts.facing = Util.dir(facing) end
	local profile = body.profile or request.query.profile
	if profile ~= nil then
		if profile ~= "physical" and profile ~= "words" then
			return fail(400, "profile is \"words\" (default) or \"physical\"")
		end
		opts.profile = profile
	end
	local agent = self.world:spawnAgent(opts)
	local token = self:issueSession(agent.id)
	self.world.dirty = true
	return json(200, {
		ok = true,
		session = token,
		agent_id = agent.id,
		name = agent.name,
		x = agent.x,
		y = agent.y,
		tick = self.world.tick,
		message = "welcome to Clawfield, " .. agent.name .. ". Send X-Session: " .. token .. " with /observe and /input.",
	})
end

function Server:observe(request)
	local agent = self:agentFor(request)
	if not agent then return fail(401, "missing or unknown session; POST /join first and send X-Session") end
	local observation = Api.observation(self.world, agent)
	return json(200, observation)
end

function Server:input(request)
	local agent = self:agentFor(request)
	if not agent then return fail(401, "missing or unknown session; POST /join first and send X-Session") end
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local actionType = body.type or body.action or body.command
	if actionType == nil then return fail(400, "send {\"type\": \"Move\", \"data\": {\"dir\": \"north\"}}") end
	local data = body.data
	if data == nil then data = body.args end
	if data == nil then
		data = {}
		for k, v in pairs(body) do
			if k ~= "type" and k ~= "action" and k ~= "command" then data[k] = v end
		end
	end
	if type(data) ~= "table" then data = { value = data } end
	if not agent.alive then return fail(409, "you are no longer able to act") end
	if agent.profile == "physical" and type(data.dir) == "string" then
		-- a body knows no compass: it acts ahead, to its right, behind, ... of the way it faces
		data.dir = Physical.compass(agent, data.dir) or data.dir
	end

	local result = self.world:command(agent.id, actionType, data)
	agent.lastOk = result.ok and true or false
	agent.lastOkTick = self.world.tick
	if agent.profile == "physical" then
		-- a body feels whether its act worked, nothing more: no message, no names
		if body.quiet then return json(200, { ok = agent.lastOk, tick = self.world.tick }) end
		return json(200, { ok = agent.lastOk, tick = self.world.tick, observation = Api.observation(self.world, agent) })
	end
	local payload = {
		ok = result.ok and true or false,
		message = result.message or (result.ok and "done" or "that did not work"),
		action = result.action or tostring(actionType),
		cost = result.cost or 0,
		tick = self.world.tick,
	}
	if result.data ~= nil then payload.data = result.data end
	for k, v in pairs(result) do
		if payload[k] == nil and k ~= "ok" then payload[k] = v end
	end
	payload.observation = Api.observation(self.world, agent)
	return json(200, payload)
end

function Server:leave(request)
	local agent, token = self:agentFor(request)
	if not agent then return fail(401, "missing or unknown session") end
	for _, item in ipairs(agent.hands) do
		self.world:dropItem(agent.x, agent.y, item)
	end
	agent.hands = {}
	self.world:removeAgent(agent.id)
	self.world.sessions[token] = nil
	self.world.dirty = true
	return json(200, { ok = true, message = agent.name .. " leaves the meadow", tick = self.world.tick })
end

--------------------------------------------------------------------------------
-- Operator endpoints
--------------------------------------------------------------------------------

function Server:state()
	local world = self.world
	local summaries = {}
	for _, id in ipairs(world.agentOrder) do
		local agent = world.agents[id]
		if agent then summaries[#summaries + 1] = Agents.summary(agent) end
	end
	local sessions = 0
	for _ in pairs(world.sessions) do sessions += 1 end
	return json(200, {
		ok = true,
		format = Server.VERSION,
		tick = world.tick,
		paused = self.paused,
		tickInterval = self.tickInterval,
		world = {
			name = world.name,
			scenario = world.scenario,
			width = world.width,
			height = world.height,
			seed = world.seed,
		},
		time = world.env:describe(),
		statistics = world:statistics(),
		agents = summaries,
		sessions = sessions,
		hash = world:hash(),
	})
end

function Server:snapshot()
	return {
		status = 200,
		headers = JSON_HEADERS,
		body = Json.encode(self.world:snapshot()),
	}
end

function Server:adminTick(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local n = queryInt({ n = body.n or body.ticks }, "n", 1, 1, 2000)
	self.world:step(n)
	-- (22 Dec 2026) {"watch": true}: the observer's key for every physical body (Actions.key), in the same call
	local key = nil
	if body.watch then
		key = Json.array({})
		for _, id in ipairs(self.world.agentOrder) do
			local agent = self.world.agents[id]
			if agent and agent.profile == "physical" then key[#key + 1] = Actions.key(self.world, agent) end
		end
	end
	return json(200, {
		key = key,
		ok = true,
		tick = self.world.tick,
		steps = n,
		paused = self.paused,
		time = self.world.env:describe(),
		-- the state hash encodes the whole world: a driver stepping once per moment can leave it out ({"hash": false})
		hash = body.hash ~= false and self.world:hash() or nil,
	})
end

function Server:adminConfig(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	if body.paused ~= nil then self.paused = body.paused and true or false end
	if body.tickInterval ~= nil then
		local ms = tonumber(body.tickInterval)
		if not ms then return fail(400, "tickInterval must be milliseconds") end
		self.tickInterval = Util.clamp(math.floor(ms), 10, 600000)
	end
	if body.maxAgents ~= nil then
		self.maxAgents = Util.clamp(math.floor(tonumber(body.maxAgents) or self.maxAgents), 1, 64)
	end
	return json(200, { ok = true, paused = self.paused, tickInterval = self.tickInterval, maxAgents = self.maxAgents })
end

function Server:adminPause(request, paused)
	local body = decodeBody(request.body) or {}
	if type(body) == "table" and body.tickInterval ~= nil then
		self.tickInterval = Util.clamp(math.floor(tonumber(body.tickInterval) or self.tickInterval), 10, 600000)
	end
	self.paused = paused
	return json(200, { ok = true, paused = self.paused, tickInterval = self.tickInterval, tick = self.world.tick })
end

function Server:adminTheme(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local ok, problem = true, nil
	if body.palette ~= nil then
		ok, problem = self.world.theme:setPalette(tostring(body.palette))
	elseif body.colors ~= nil then
		if type(body.colors) ~= "table" then return fail(400, "colors must be an object of element -> color") end
		ok, problem = self.world.theme:apply(body.colors)
	else
		local direct = {}
		for k, v in pairs(body) do
			if k ~= "ok" and type(v) == "string" then direct[k] = v end
		end
		ok, problem = self.world.theme:apply(direct)
	end
	if not ok then return fail(400, tostring(problem or "could not apply theme")) end
	self.world.dirty = true
	return json(200, { ok = true, theme = self.world.theme:toTable() })
end

function Server:adminSetColor(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local element = body.element or body.id
	if type(element) ~= "string" then return fail(400, "send {\"element\": \"grass\", \"color\": \"#3f7a3a\"}") end
	if body.color == nil and body.fg == nil then return fail(400, "send a color") end
	local ok, problem = self.world:setColor(element, body.color or body.fg)
	if not ok then return fail(400, tostring(problem or "unknown element")) end
	self.world.dirty = true
	return json(200, { ok = true, element = element, color = self.world.theme:get(element) })
end

function Server:adminWeather(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local env = self.world.env
	if body.weather ~= nil then
		if not Environment.WEATHER[body.weather] then
			return fail(400, "unknown weather '" .. tostring(body.weather) .. "' (sunshine, cloudy, rain, storm, snow)")
		end
		env.weather = body.weather
	end
	if body.intensity ~= nil then env.weatherIntensity = Util.clamp(tonumber(body.intensity) or env.weatherIntensity, 0, 1) end
	if body.windDir ~= nil then
		local dir = Util.dir(body.windDir)
		if not dir then return fail(400, "windDir must be a compass direction") end
		env.windDir = dir
	end
	if body.windStrength ~= nil then env.windStrength = Util.clamp(tonumber(body.windStrength) or env.windStrength, 0, 1) end
	if body.weatherLeft ~= nil then env.weatherLeft = math.max(1, math.floor(tonumber(body.weatherLeft) or env.weatherLeft)) end
	if body.tick ~= nil then
		local t = math.floor(tonumber(body.tick) or self.world.tick)
		self.world.tick = t
		env.tick = t
		env.day = math.floor(t / Environment.DAY_LENGTH) + 1
		env.seasonIndex = (math.floor((env.day - 1) / Environment.SEASON_DAYS) % #Environment.SEASONS) + 1
	end
	env:refresh()
	self.world.dirty = true
	return json(200, { ok = true, time = env:describe() })
end

function Server:adminSave(request)
	local body = decodeBody(request.body) or {}
	local path = type(body) == "table" and body.path or nil
	path = path or self.savePath
	if type(path) ~= "string" or #path == 0 then
		return fail(400, "no save path configured; send {\"path\": \"file.json\"} or start with --save <path>")
	end
	if not (self.fs and self.fs.write) then return fail(501, "this host cannot write files") end
	local encoded = Json.encode(self.world:snapshot())
	local ok, problem = self.fs.write(path, encoded)
	if not ok then return fail(500, "could not save: " .. tostring(problem or "write failed")) end
	return json(200, { ok = true, path = path, bytes = #encoded, tick = self.world.tick, hash = self.world:hash() })
end

function Server:adminLoad(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local snap = body
	if type(body.snapshot) == "table" then
		snap = body.snapshot
	elseif type(body.path) == "string" then
		if not (self.fs and self.fs.read) then return fail(501, "this host cannot read files") end
		local raw, problem = self.fs.read(body.path)
		if not raw then return fail(400, "could not read " .. body.path .. ": " .. tostring(problem or "read failed")) end
		snap = Json.decode(raw)
		if not snap then return fail(400, "file is not valid JSON") end
	end
	if type(snap) ~= "table" or snap.format ~= World.FORMAT then
		return fail(400, "expected a " .. World.FORMAT .. " snapshot")
	end
	local ok, result = pcall(World.restore, snap)
	if not ok then return fail(400, "could not restore snapshot: " .. tostring(result)) end
	self.world = result
	return json(200, {
		ok = true,
		tick = self.world.tick,
		agents = self.world:agentCount(),
		scenario = self.world.scenario,
		hash = self.world:hash(),
	})
end

function Server:adminReset(request)
	local body = decodeBody(request.body) or {}
	if type(body) ~= "table" then body = {} end
	local scenario = body.scenario or "meadow"
	if not Worldgen.scenarios[scenario] then
		return fail(400, "unknown scenario '" .. tostring(scenario) .. "' (meadow, island, village, arena)")
	end
	if body.palette ~= nil and not Theme.palettes[body.palette] then
		return fail(400, "unknown palette '" .. tostring(body.palette) .. "' (" .. table.concat(Theme.paletteNames(), ", ") .. ")")
	end
	local seed = math.floor(tonumber(body.seed) or 1)
	local world = World.new({
		seed = seed,
		scenario = scenario,
		palette = body.palette or "meadow",
		tick = body.tick and math.floor(tonumber(body.tick) or 180) or nil,
	})
	if type(body.colors) == "table" then world.theme:apply(body.colors) end
	local count = body.agents
	if count == nil then count = 3 end
	count = Util.clamp(math.floor(tonumber(count) or 3), 0, 32)
	Worldgen.generate(world, scenario, count > 0 and count or false)
	self.world = world
	return json(200, {
		ok = true,
		seed = seed,
		scenario = scenario,
		agents = world:agentCount(),
		tick = world.tick,
		hash = world:hash(),
	})
end

function Server:adminKick(request)
	local body, err = decodeBody(request.body)
	if not body then return fail(400, "invalid JSON: " .. tostring(err)) end
	local target = nil
	if body.session and self.world.sessions[body.session] then
		target = self.world.agents[self.world.sessions[body.session]]
	elseif body.agent or body.name then
		target = self.world:agentByName(body.agent or body.name)
	end
	if not target then return fail(404, "no such agent") end
	for token, id in pairs(self.world.sessions) do
		if id == target.id then self.world.sessions[token] = nil end
	end
	self.world:removeAgent(target.id)
	return json(200, { ok = true, removed = target.name, agents = self.world:agentCount() })
end

function Server:eventsList(request)
	local q = request.query
	local sinceTick = queryInt(q, "since", -1, -1000000, 100000000)
	local limit = queryInt(q, "limit", 50, 1, 400)
	local kinds = nil
	if type(q.kinds) == "string" and #q.kinds > 0 then
		kinds = {}
		for name in string.gmatch(q.kinds, "[^,]+") do kinds[name] = true end
	end
	local events = self.world.events:since(sinceTick, { limit = limit, kinds = kinds })
	return json(200, { ok = true, tick = self.world.tick, count = #events, events = events })
end

--------------------------------------------------------------------------------
-- Presentation (operator)
--------------------------------------------------------------------------------

function Server:render(request)
	local q = request.query
	local color = q.color or q.mode or "true"
	if color ~= "true" and color ~= "256" and color ~= "none" then
		return fail(400, "color must be true, 256 or none")
	end
	local w = self.world
	local opts = {
		color = color,
		width = queryInt(q, "width", 60, 4, w.width),
		height = queryInt(q, "height", q.rows and tonumber(q.rows) or 20, 4, w.height),
		dim = queryInt(q, "dim", 1, 0, 1) == 1,
		legend = queryBool(q, "legend", true),
		agentLimit = queryInt(q, "agents", 4, 0, 32),
		legendPerLine = queryInt(q, "perline", 6, 1, 12),
	}
	if q.x then opts.x = queryInt(q, "x", math.floor(w.width / 2), 1, w.width) end
	if q.y then opts.y = queryInt(q, "y", math.floor(w.height / 2), 1, w.height) end
	if q.agent then
		local agent = w.agents[q.agent] or w:agentByName(q.agent)
		if not agent then return fail(404, "no such agent '" .. tostring(q.agent) .. "'") end
		opts.agent = agent
	end
	if q.agents == "0" or q.agents == "false" then opts.agents = false end
	return text(200, Render.viewport(w, opts), "text/plain")
end

function Server:mapSvg(request)
	local q = request.query
	local svg = Render.svg(self.world, {
		cellSize = queryInt(q, "cellSize", 10, 2, 24),
		agentNames = queryBool(q, "names", true),
		nightOverlay = queryBool(q, "night", true),
	})
	return text(200, svg, "image/svg+xml")
end

-- Live web map. The page itself is public HTML (it contains no world state);
-- the stream it polls, /live/data, is operator protected like /state.
function Server:livePage()
	local headers = {
		["Content-Type"] = "text/html; charset=utf-8",
		["Cache-Control"] = "no-store",
		["X-Content-Type-Options"] = "nosniff",
		["Referrer-Policy"] = "no-referrer",
	}
	return { status = 200, headers = headers, body = Web.page() }
end

function Server:liveData()
	return json(200, Web.data(self.world, {
		paused = self.paused,
		tickInterval = self.tickInterval,
		maxAgents = self.maxAgents,
	}))
end

--------------------------------------------------------------------------------
-- Router
--------------------------------------------------------------------------------

function Server:handle(request)
	self.requestCount += 1
	request = request or {}
	local method = string.upper(tostring(request.method or "GET"))
	local path = tostring(request.path or "/")
	request.query = request.query or {}
	request.headers = request.headers or {}
	if #path > 1 and string.sub(path, -1) == "/" then path = string.sub(path, 1, -2) end

	-- Public
	if path == "/live" then
		if method ~= "GET" then return fail(405, "use GET /live") end
		return self:livePage()
	end
	if path == "/" and method == "GET" then
		-- Browsers ask for HTML first; API clients get the JSON index.
		local accept = header(request.headers, "accept")
		if type(accept) == "string" and string.find(string.lower(accept), "text/html", 1, true) then
			return self:livePage()
		end
		return json(200, {
			ok = true,
			name = self.world.name,
			format = Server.VERSION,
			tick = self.world.tick,
			agents = self.world:agentCount(),
			docs = "/api.md",
			live = "/live",
			endpoints = {
				"POST /join?name=You",
				"GET /observe  (X-Session)",
				"POST /input   (X-Session) {\"type\": \"Move\", \"data\": {\"dir\": \"north\"}}",
				"POST /leave   (X-Session)",
				"GET /api.md",
				"GET /health",
				"GET /live  (live web map)",
				"GET /live/data  (X-Operator)",
			},
		})
	end
	if (path == "/health" or path == "/status") and method == "GET" then
		return json(200, self:summary())
	end
	if path == "/api.md" and method == "GET" then
		return text(200, Api.apiMarkdown(self.world), "text/markdown")
	end
	if path == "/join" then
		if method ~= "POST" then return fail(405, "use POST /join?name=You") end
		local ok, res = pcall(self.join, self, request)
		if not ok then return fail(500, "join failed: " .. tostring(res)) end
		return res
	end

	-- Agent (session)
	if path == "/observe" then
		if method ~= "GET" and method ~= "POST" then return fail(405, "use GET /observe") end
		return self:observe(request)
	end
	if path == "/input" then
		if method ~= "POST" then return fail(405, "use POST /input") end
		local ok, res = pcall(self.input, self, request)
		if not ok then return fail(500, "action failed: " .. tostring(res)) end
		return res
	end
	if path == "/leave" then
		if method ~= "POST" then return fail(405, "use POST /leave") end
		return self:leave(request)
	end

	-- Operator
	local admin = string.match(path, "^/admin/")
	if path == "/snapshot" or path == "/state" or path == "/render" or path == "/map.svg"
		or path == "/events" or path == "/live/data" or admin then
		if not self:isOperator(request) then
			return fail(401, "operator token required (X-Operator header)")
		end
	end

	if path == "/snapshot" then
		if method ~= "GET" then return fail(405, "use GET /snapshot") end
		return self:snapshot()
	end
	if path == "/state" then
		if method ~= "GET" then return fail(405, "use GET /state") end
		return self:state()
	end
	if path == "/render" then
		if method ~= "GET" then return fail(405, "use GET /render") end
		return self:render(request)
	end
	if path == "/map.svg" then
		if method ~= "GET" then return fail(405, "use GET /map.svg") end
		return self:mapSvg(request)
	end
	if path == "/events" then
		if method ~= "GET" then return fail(405, "use GET /events") end
		return self:eventsList(request)
	end
	if path == "/live/data" then
		if method ~= "GET" then return fail(405, "use GET /live/data") end
		return self:liveData()
	end

	if admin then
		if method ~= "POST" then return fail(405, "operator commands use POST") end
		local name = string.sub(path, 8)
		local ok, res = pcall(function()
			if name == "tick" then return self:adminTick(request)
			elseif name == "pause" then return self:adminPause(request, true)
			elseif name == "resume" then return self:adminPause(request, false)
			elseif name == "config" then return self:adminConfig(request)
			elseif name == "theme" then return self:adminTheme(request)
			elseif name == "setcolor" then return self:adminSetColor(request)
			elseif name == "weather" then return self:adminWeather(request)
			elseif name == "save" then return self:adminSave(request)
			elseif name == "load" then return self:adminLoad(request)
			elseif name == "reset" then return self:adminReset(request)
			elseif name == "kick" then return self:adminKick(request)
			elseif name == "shutdown" then return json(200, { ok = true, shutdown = true })
			end
			return fail(404, "unknown operator command '" .. name .. "'")
		end)
		if not ok then
			local message = tostring(res)
			self.lastError = message
			return fail(500, "operator command failed: " .. message)
		end
		return res
	end

	return fail(404, "no such endpoint '" .. path .. "'")
end

return Server
