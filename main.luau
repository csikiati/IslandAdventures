--!nonstrict
-- Clawfield :: command line entry point (Lune).
--
--   lune run main.luau serve [options]   start the HTTP server for AI agents
--   lune run main.luau demo  [options]   run the scripted two-agent story
--   lune run main.luau api   [--out F]   regenerate API.md from the live registries
--   lune run main.luau help
--
-- Core tests run on the plain Luau CLI:  luau tests/run.luau
-- Lune smoke tests:                      lune run tests/http_smoke.luau

local process = require("@lune/process")
local fs = require("@lune/fs")

local World = require("./src/World")
local Api = require("./src/Api")
local Config = require("./src/Config")

local args = process.args or {}
local command = args[1] or "help"

local USAGE = [[
Clawfield - a 100x100 cell world for multiplayer AI simulations

Usage:
  lune run main.luau serve [options]    Start the HTTP server (alias for `lune run server.luau`)
  lune run main.luau demo  [options]    Run the scripted two-agent demo
  lune run main.luau api   [--out FILE] Regenerate API.md from the registries
  lune run main.luau help               Show this text

Serve options:
  --config FILE       Load settings from FILE (default: ./world.toml if present)
  --no-config         Ignore world.toml and use defaults + flags only
  --port N            TCP port to listen on (default 4780)
  --host ADDR         Address to bind (default 127.0.0.1)
  --seed N            World seed (default 1)
  --scenario NAME     meadow | island | village | arena (default meadow)
  --agents N          Number of generated NPC agents, 0 for none (default 3)
  --palette NAME      meadow | dusk | paper | contrast | mono (default meadow)
  --color ID=#hex     Override one element's foreground color (repeatable)
  --tick MS           Milliseconds per world tick (default 500)
  --paused            Start paused (use POST /admin/resume)
  --operator TOKEN    Operator token for /state /snapshot /render /live/data /admin/* (random if omitted)
  --save FILE         Default snapshot path for POST /admin/save
  --resume FILE       Restore a snapshot at startup
  --max-agents N      Maximum connected agents (default 16)
  --quiet             Do not print the startup banner

Command line flags override values from world.toml.

Demo options:
  --seed N            World seed for the demo (default 7)
  --out DIR           Output directory (default out)
  --palette NAME      Palette name (default meadow)
  --quiet             Do not print the transcript

Live web map: the server prints a clickable /live?token=... URL on startup.
Agent API: GET /api.md once the server is running. Docs: README.md, docs/SPEC.md.
]]

local function parseFlags(list, startAt, spec)
	local opts = {}
	local i = startAt
	local positionals = {}
	while i <= #list do
		local token = list[i]
		if string.sub(token, 1, 2) == "--" then
			local name, inline = string.match(token, "^%-%-([^=]+)=?(.*)$")
			local kind = spec[name]
			if kind == "bool" then
				opts[name] = true
				i += 1
			elseif kind == "list" then
				local value = inline ~= "" and inline or list[i + 1]
				if inline == "" then i += 2 else i += 1 end
				opts[name] = opts[name] or {}
				table.insert(opts[name], value)
			else
				local value = inline ~= "" and inline or list[i + 1]
				if inline == "" then i += 2 else i += 1 end
				if name == "color" then
					opts.color = opts.color or {}
					table.insert(opts.color, value)
				else
					opts[name] = value
				end
			end
		else
			positionals[#positionals + 1] = token
			i += 1
		end
	end
	return opts, positionals
end

local function fail(message)
	print("clawfield: " .. message)
	print("Run `lune run main.luau help` for usage.")
	process.exit(1)
end

local function loadConfigFile(opts)
	if opts["no-config"] then return {} end
	local explicit = opts.config ~= nil
	local path = opts.config or "world.toml"
	if not fs.isFile(path) then
		if explicit then fail("config file not found: " .. tostring(path)) end
		return {}
	end
	local ok, text = pcall(fs.readFile, path)
	if not ok then fail("could not read config " .. path .. ": " .. tostring(text)) end
	local parsed, problem = Config.parseToml(text)
	if not parsed then fail("could not parse " .. path .. ": " .. tostring(problem)) end
	return parsed
end

local function numberOr(value, fallback, label)
	if value == nil then return fallback end
	local n = tonumber(value)
	if not n then fail(label .. " must be a number, got '" .. tostring(value) .. "'") end
	return n
end

local function mergeColors(target, source, origin)
	if source == nil then return end
	if type(source) ~= "table" then fail(origin .. " colors must be a table of element -> color") end
	local Elements = require("./src/Elements")
	for id, spec in pairs(source) do
		if not Elements.exists(id) then fail(origin .. " sets an unknown element '" .. tostring(id) .. "'") end
		if not Config.validColor(spec) then
			fail(origin .. " color for '" .. tostring(id) .. "' is not #rrggbb or { fg = ..., bg = ... }")
		end
		target[id] = spec
	end
end

local function commandServe(rest)
	local opts = parseFlags(rest, 1, {
		seed = "value", scenario = "value", agents = "value", palette = "value",
		port = "value", host = "value", tick = "value", paused = "bool",
		operator = "value", save = "value", resume = "value", quiet = "bool",
		["max-agents"] = "value", color = "list", help = "bool",
		config = "value", ["no-config"] = "bool",
	})
	if opts.help then print(USAGE) return end
	local file = loadConfigFile(opts)
	local fServer = type(file.server) == "table" and file.server or {}
	local fWorld = type(file.world) == "table" and file.world or {}
	local fTheme = type(file.theme) == "table" and file.theme or {}

	local colors = {}
	mergeColors(colors, fWorld.colors, "world.toml [world.colors]")
	mergeColors(colors, fTheme.colors, "world.toml [theme.colors]")
	mergeColors(colors, fTheme.elements, "world.toml [theme.elements]")
	if opts.color then
		for _, pair in ipairs(opts.color) do
			local id, hex = string.match(pair, "^([^=]+)=(.+)$")
			if not id then fail("--color expects ID=#hex, got '" .. tostring(pair) .. "'") end
			if not Config.validColor(hex) then fail("--color expects ID=#hex, got '" .. tostring(pair) .. "'") end
			colors[id] = hex
		end
	end
	if next(colors) == nil then colors = nil end

	local pausedFile = fServer.paused
	if pausedFile == nil then pausedFile = fWorld.paused end
	local resumeFile = fServer.resume_path or fWorld.resume_path
	local saveFile = fServer.save_path or fWorld.save_path
	local operatorFile = fServer.operator_token or fWorld.operator_token
	local tickStart = fWorld.tick and math.floor(numberOr(fWorld.tick, 180, "world.tick")) or nil

	local config = {
		seed = numberOr(opts.seed, numberOr(fWorld.seed, 1, "world.seed"), "--seed"),
		scenario = opts.scenario or fWorld.scenario or "meadow",
		agents = numberOr(opts.agents, numberOr(fWorld.agents, 3, "world.agents"), "--agents"),
		palette = opts.palette or fWorld.palette or fTheme.palette or "meadow",
		colors = colors,
		port = numberOr(opts.port, numberOr(fServer.port, 4780, "server.port"), "--port"),
		host = opts.host or fServer.host or "127.0.0.1",
		tick = numberOr(opts.tick, numberOr(fServer.tick_ms, numberOr(fServer.tick, 500, "server.tick_ms"), "--tick"), "--tick"),
		paused = opts.paused ~= nil and opts.paused or (pausedFile and true or false),
		operatorToken = opts.operator or operatorFile,
		savePath = opts.save or saveFile,
		resumePath = opts.resume or resumeFile,
		quiet = opts.quiet ~= nil and opts.quiet or (fServer.quiet and true or false),
		maxAgents = numberOr(opts["max-agents"], numberOr(fServer.max_agents, 16, "server.max_agents"), "--max-agents"),
		tickStart = tickStart,
	}
	local Host = require("./server")
	local ok, host = pcall(Host.new, config)
	if not ok then fail(tostring(host)) end
	local started, problem = pcall(host.start, host)
	if not started then fail(tostring(problem)) end
	-- net.serve keeps the Lune event loop alive until /admin/shutdown or Ctrl+C.
	-- After /admin/shutdown we exit explicitly, so a client that keeps an HTTP
	-- connection open cannot hold the process up.
	local task = require("@lune/task")
	task.spawn(function()
		while host.running do
			task.wait(0.05)
		end
		task.wait(0.05)
		process.exit(0)
	end)
	return host
end

local function commandDemo(rest)
	require("./demo")
end

local function commandApi(rest)
	local opts = parseFlags(rest, 1, { out = "value", stdout = "bool" })
	local world = World.new({ seed = 1, palette = "meadow" })
	local markdown = Api.apiMarkdown(world)
	local path = opts.out or "API.md"
	if opts.stdout then
		print(markdown)
	else
		fs.writeFile(path, markdown)
		print(string.format("wrote %s (%d bytes, %d elements, %d actions)", path, #markdown, #require("./src/Elements").list, #require("./src/Actions").catalog()))
	end
end

if command == "serve" then
	commandServe({ table.unpack(args, 2) })
elseif command == "demo" then
	commandDemo({ table.unpack(args, 2) })
elseif command == "api" then
	commandApi({ table.unpack(args, 2) })
elseif command == "help" or command == "--help" or command == "-h" then
	print(USAGE)
elseif command == "--version" then
	print("clawfield/1")
else
	fail("unknown command '" .. tostring(command) .. "'")
end
