--!nonstrict
-- Clawfield :: Lune HTTP host.
--
--   lune run server.luau [--port 4780] [--seed 7] [--scenario meadow]
--                        [--agents 3] [--palette meadow] [--resume save.json]
--                        [--save save.json] [--tick 500] [--operator tok]
--                        [--quiet]
--
-- All routing lives in src/Server.luau; this file owns the socket, the ticker
-- and file access. Run it directly or through `lune run main.luau serve ...`.

local net = require("@lune/net")
local task = require("@lune/task")
local fs = require("@lune/fs")

local Util = require("./src/Util")
local Json = require("./src/Json")
local World = require("./src/World")
local Worldgen = require("./src/Worldgen")
local Server = require("./src/Server")

local Host = {}
Host.__index = Host

local function makeToken()
	local seed = tostring(os.clock()) .. ":" .. tostring({}) .. ":" .. tostring(math.random(1, 2147483646))
	return "op_" .. Util.fnv1a(seed) .. Util.fnv1a(seed .. "salt")
end

-- config: port, host, seed, scenario, agents, palette, colors, tick (ms),
--         paused, operatorToken, savePath, resumePath, quiet, maxAgents
function Host.new(config)
	config = config or {}
	local self = setmetatable({}, Host)
	self.config = config
	self.quiet = config.quiet or false
	self.running = false
	self.connections = 0

	local fsBridge = {
		read = function(path)
			local ok, data = pcall(fs.readFile, path)
			if not ok then return nil, tostring(data) end
			return data
		end,
		write = function(path, contents)
			local ok, problem = pcall(fs.writeFile, path, contents)
			if not ok then return false, tostring(problem) end
			return true
		end,
	}

	local world
	if config.resumePath then
		local raw, readErr = fsBridge.read(config.resumePath)
		if not raw then
			error("could not read snapshot '" .. config.resumePath .. "': " .. tostring(readErr))
		end
		local snap, decodeErr = Json.decode(raw)
		if not snap then
			error("snapshot '" .. config.resumePath .. "' is not valid JSON: " .. tostring(decodeErr))
		end
		local ok, restored = pcall(World.restore, snap)
		if not ok then error("could not restore snapshot: " .. tostring(restored)) end
		world = restored
		-- (17 Dec 2026) a world saved before the ground was kept whole may hold cut-off patches: join them now
		local opened = Worldgen.connect(world)
		if opened > 0 then print(string.format("[clawfield] opened %d cells to join cut-off ground", opened)) end
		-- (23 Dec 2026) and a saved meadow may have glades without a fruit tree in sight
		local planted = world.scenario == "meadow" and Worldgen.orchard(world) or 0
		if planted > 0 then print(string.format("[clawfield] planted %d trees where none was in sight", planted)) end
		if config.palette then world.theme:setPalette(config.palette) end
		if config.colors then world.theme:apply(config.colors) end
	else
		local scenario = config.scenario or "meadow"
		if not Worldgen.scenarios[scenario] then
			error("unknown scenario '" .. tostring(scenario) .. "' (meadow, island, village, arena)")
		end
		world = World.new({
			seed = config.seed or 1,
			scenario = scenario,
			palette = config.palette or "meadow",
			colors = config.colors,
			tick = config.tickStart,
		})
		local count = config.agents
		if count == nil then count = 3 end
		Worldgen.generate(world, scenario, count > 0 and count or false)
	end

	self.world = world
	self.api = Server.new(world, {
		operatorToken = config.operatorToken or makeToken(),
		savePath = config.savePath,
		tickInterval = config.tick or 500,
		paused = config.paused or false,
		maxAgents = config.maxAgents,
		fs = fsBridge,
	})
	self.port = config.port or 4780
	self.bindHost = config.host or "127.0.0.1"
	return self
end

function Host:log(message)
	if not self.quiet then
		print("[clawfield] " .. message)
	end
end

function Host:start()
	if self.running then return self end
	self.running = true
	local api = self.api

	local ok, netServer = pcall(net.serve, self.port, function(request)
		self.connections += 1
		local req = {
			method = request.method,
			path = request.path,
			query = request.query or {},
			headers = request.headers or {},
			body = request.body,
		}
		local handled, response = pcall(api.handle, api, req)
		if not handled then
			api.lastError = tostring(response)
			self:log("error on " .. tostring(req.method) .. " " .. tostring(req.path) .. ": " .. tostring(response))
			return {
				status = 500,
				headers = { ["Content-Type"] = "application/json; charset=utf-8" },
				body = Json.encode({ ok = false, error = "internal error" }),
			}
		end
		if req.path == "/admin/shutdown" and response.status == 200 then
			task.delay(0.05, function() self:stop() end)
		end
		return response
	end, { hostname = self.bindHost })
	if not ok then
		self.running = false
		error("could not listen on " .. self.bindHost .. ":" .. tostring(self.port) .. ": " .. tostring(netServer))
	end
	self.netServer = netServer

	-- Auto tick: the world advances on its own clock, independent of requests.
	-- Measure wall time between wakeups instead of assuming task.wait(0.02) is
	-- exact: on Windows Lune wakes every ~31ms for a 20ms wait, and counting
	-- fixed 20ms slices made the world run ~35% slow.
	task.spawn(function()
		local last = os.clock()
		local elapsed = 0
		while self.running do
			task.wait(0.02)
			local now = os.clock()
			local delta = (now - last) * 1000
			last = now
			if self.running then
				if api.paused then
					elapsed = 0
				else
					elapsed += delta
					local interval = math.max(10, api.tickInterval)
					if elapsed >= interval then
						local steps = math.min(math.floor(elapsed / interval), 25)
						elapsed -= steps * interval
						-- Drop any backlog left by a pause or a very slow interval.
						if elapsed > interval * 25 then elapsed = 0 end
						-- api.world, not self.world: /admin/load and /admin/reset replace it.
						local stepped, err = pcall(api.world.step, api.world, steps)
						if not stepped then
							api.lastError = tostring(err)
							self:log("tick failed: " .. tostring(err))
						end
					end
				end
			end
		end
	end)

	self:log(string.format(
		"listening on http://%s:%d | world %s (%s) seed %s | %dx%d tick %d | %d agent(s) | tick every %dms%s",
		self.bindHost, self.port, self.world.name, self.world.scenario, tostring(self.world.seed),
		self.world.width, self.world.height, self.world.tick, self.world:agentCount(), api.tickInterval,
		api.paused and " (paused)" or ""
	))
	self:log("operator token: " .. api.operatorToken .. "  (send as X-Operator; /state /snapshot /render /map.svg /live/data /admin/*)")
	local displayHost = self.bindHost
	if displayHost == "0.0.0.0" or displayHost == "::" or displayHost == "" then displayHost = "127.0.0.1" end
	self:log(string.format("live map: http://%s:%d/live?token=%s", displayHost, self.port, api.operatorToken))
	self:log("agents: POST /join?name=You then GET /observe and POST /input with X-Session. Docs: GET /api.md")
	return self
end

function Host:stop()
	if not self.running and not self.netServer then return end
	self.running = false
	if self.netServer then
		local handle = self.netServer
		self.netServer = nil
		local stopped, problem = pcall(function() handle:stop() end)
		if not stopped then self:log("stop error: " .. tostring(problem)) end
	end
	self:log("stopped at tick " .. tostring(self.api.world.tick))
end

-- Returns the process exit code. Blocks until the server stops.
function Host:serve()
	self:start()
	-- Lune keeps running while the server handle is alive; nothing else to do.
	return self
end

return Host
