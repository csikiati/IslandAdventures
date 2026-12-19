--!nonstrict
-- Live HTTP smoke test for the Lune host.
--   lune run tests/http_smoke.luau
-- Starts a real server on a local port, drives it over HTTP like an agent
-- would, checks the auto-tick loop, saves/restores and shuts it down.

local net = require("@lune/net")
local task = require("@lune/task")
local process = require("@lune/process")
local Json = require("../src/Json")
local Host = require("../server")

local PORT = tonumber((process.args or {})[1] or "") or 47821
local BASE = "http://127.0.0.1:" .. PORT
local failures = 0

local function check(condition, message)
	if condition then
		print("ok   " .. message)
	else
		failures += 1
		print("FAIL " .. message)
	end
end

local function request(method, path, opts)
	opts = opts or {}
	local res = net.request({
		url = BASE .. path,
		method = method,
		headers = opts.headers,
		body = opts.body ~= nil and Json.encode(opts.body) or nil,
	})
	local decoded = nil
	if type(res.headers["content-type"]) == "string" and res.headers["content-type"]:find("json", 1, true) then
		decoded = Json.decode(res.body)
	end
	return res, decoded
end

local host = Host.new({
	port = PORT,
	seed = 11,
	scenario = "meadow",
	agents = 2,
	tick = 30, -- fast auto tick for the test
	operatorToken = "smoke-op",
	savePath = "clawfield-smoke-save.json",
	quiet = true,
})
host:start()
task.wait(0.25)

local health, healthBody = request("GET", "/health")
check(health.statusCode == 200 and healthBody.ok == true, "GET /health answers")
check(healthBody.scenario == "meadow" and healthBody.size[1] == 100 and healthBody.size[2] == 100, "world is a 100x100 meadow")

local docs, docsBody = request("GET", "/api.md")
check(docs.statusCode == 200 and docs.body:find("Clawfield API", 1, true) ~= nil, "GET /api.md serves the agent manual")

-- Live web map (public HTML; the data stream is operator protected).
local live, _ = request("GET", "/live")
check(live.statusCode == 200 and type(live.headers["content-type"]) == "string" and live.headers["content-type"]:find("text/html", 1, true) ~= nil, "GET /live serves the HTML map")
check(live.body:find('id="mapCanvas"', 1, true) ~= nil and live.body:find('id="authPanel"', 1, true) ~= nil, "the live page has the board and the operator auth panel")
check(live.body:find("http://", 1, true) == nil and live.body:find("https://", 1, true) == nil, "the live page is self-contained (no CDN or external assets)")
local browserRoot, _ = request("GET", "/", { headers = { ["Accept"] = "text/html,application/xhtml+xml" } })
check(browserRoot.statusCode == 200 and browserRoot.body:find('id="livePill"', 1, true) ~= nil, "browsers asking for HTML at / get the live map")
local liveNoAuth, _ = request("GET", "/live/data")
check(liveNoAuth.statusCode == 401, "GET /live/data without the operator token is rejected")

-- Auto tick: the world should advance on its own.
local tick0 = healthBody.tick
local beforeTick, beforeBody = request("GET", "/state", { headers = { ["X-Operator"] = "smoke-op" } })
task.wait(0.4)
local afterTick, afterBody = request("GET", "/state", { headers = { ["X-Operator"] = "smoke-op" } })
check(afterBody.tick >= beforeBody.tick + 4, "auto tick advances the world (" .. beforeBody.tick .. " -> " .. afterBody.tick .. ")")
check(afterBody.paused == false, "server is running")

-- Join and act as an agent. (The generated world already has agents named
-- Ada and Bram, so pick a fresh name.)
local join, joined = request("POST", "/join?name=Zed")
check(join.statusCode == 200 and joined.ok == true and joined.session ~= nil, "POST /join issues a session")
local auth = { ["X-Session"] = joined.session, ["Content-Type"] = "application/json" }
check(joined.name == "Zed" and joined.agent_id ~= nil, "join returns the agent identity")

local observe, seen = request("GET", "/observe", { headers = auth })
check(observe.statusCode == 200 and seen.you.name == "Zed", "GET /observe returns the observation")
check(seen.sight and seen.sight.ascii and #seen.actions > 0, "observation has a local map and actions")

local moved, moveResult = request("POST", "/input", { headers = auth, body = { type = "Move", data = { dir = "east" } } })
check(moved.statusCode == 200, "POST /input is accepted")
if moveResult.ok then
	check(moveResult.observation.you.x == joined.x + 1, "the agent moved one cell east")
else
	-- A tree or boulder could be east after worldgen; any refusal is still a valid answer.
	check(type(moveResult.message) == "string", "blocked move explains itself: " .. tostring(moveResult.message))
end

local stayed, stayResult = request("POST", "/input", { headers = auth, body = { type = "stay" } })
check(stayed.statusCode == 200 and stayResult.ok == true and stayResult.action == "stay", "stay action works over HTTP without moving")
local ran, ranResult = request("POST", "/input", { headers = auth, body = { type = "run", data = { dir = "north" } } })
check(ran.statusCode == 200 and ranResult.action == "run" and type(ranResult.ok) == "boolean", "run action answers over HTTP")

local spoke, speakResult = request("POST", "/input", { headers = auth, body = { type = "shout", text = { value = "hello meadow" } } })
check(spoke.statusCode == 200 and speakResult.action == "speak", "action aliases work over HTTP (shout -> speak)")

local unauth = request("GET", "/observe")
check(unauth.statusCode == 401, "observe without a session is rejected")

-- Operator surface.
local forbidden = request("GET", "/snapshot")
check(forbidden.statusCode == 401, "snapshot without the operator token is rejected")
local op = { ["X-Operator"] = "smoke-op" }
local state, stateBody = request("GET", "/state", { headers = op })
check(state.statusCode == 200 and stateBody.agents ~= nil and stateBody.hash ~= nil, "GET /state works for the operator")

local snap, snapBody = request("GET", "/snapshot", { headers = op })
check(snap.statusCode == 200 and snapBody.format == "clawfield/1", "GET /snapshot returns a clawfield/1 snapshot")
local savedHash = stateBody.hash

local liveDataRes, liveData = request("GET", "/live/data", { headers = op })
check(liveDataRes.statusCode == 200 and liveData.ok == true, "GET /live/data works for the operator")
check(#liveData.terrain == 10000 and #liveData.order == #require("../src/Elements").list + 1, "live payload carries the 100x100 terrain and every element (and fire, shown as one)")
check(#liveData.agents == 3 and liveData.agents[1].name ~= nil, "live payload lists the inhabitants")
check(liveData.theme.elements.grass.fg ~= nil and liveData.elements.tree.icon ~= nil, "live payload carries resolved colors and icons")
check(type(liveData.paused) == "boolean" and type(liveData.tickInterval) == "number" and liveData.time.weather.kind ~= nil, "live payload carries operator and environment state")

local paused, pausedBody = request("POST", "/admin/pause", { headers = op })
check(paused.statusCode == 200 and pausedBody.paused == true, "POST /admin/pause pauses")
local t1 = pausedBody.tick
task.wait(0.2)
local state2, state2Body = request("GET", "/state", { headers = op })
check(state2Body.tick == t1, "paused world does not advance")

local ticked, tickedBody = request("POST", "/admin/tick", { headers = op, body = { n = 25 } })
check(ticked.statusCode == 200 and tickedBody.tick == t1 + 25, "POST /admin/tick steps exactly n ticks while paused")

local saved, savedBody = request("POST", "/admin/save", { headers = op })
check(saved.statusCode == 200 and savedBody.hash ~= nil, "POST /admin/save writes the snapshot to disk")

local loaded, loadedBody = request("POST", "/admin/load", { headers = op, body = { path = "clawfield-smoke-save.json" } })
check(loaded.statusCode == 200 and loadedBody.hash == savedBody.hash, "POST /admin/load restores the saved world")

local restored, restoredObs = request("GET", "/observe", { headers = auth })
check(restored.statusCode == 200 and restoredObs.you.name == "Zed", "sessions survive snapshot save and load")

local themed, themeBody = request("POST", "/admin/theme", { headers = op, body = { palette = "paper" } })
check(themed.statusCode == 200 and themeBody.theme.palette == "paper", "POST /admin/theme switches palette")
local painted, paintBody = request("POST", "/admin/setcolor", { headers = op, body = { element = "water", color = "#3355aa" } })
check(painted.statusCode == 200 and paintBody.color.fg ~= nil, "POST /admin/setcolor overrides one element color")

local render, renderBody = request("GET", "/render?color=none&width=40&height=14&agent=Zed", { headers = op })
check(render.statusCode == 200 and render.body:find("Clawfield", 1, true) ~= nil, "GET /render returns a text viewport")
local ansi = request("GET", "/render?color=256&width=24&height=8", { headers = op })
check(ansi.statusCode == 200 and ansi.body:find("\27%[", 1) ~= nil, "GET /render?color=256 returns ANSI colors")

local svg, _ = request("GET", "/map.svg?cellSize=6", { headers = op })
check(svg.statusCode == 200 and svg.body:sub(1, 4) == "<svg" and type(svg.headers["content-type"]) == "string", "GET /map.svg returns SVG")

local events, eventsBody = request("GET", "/events?limit=20", { headers = op })
check(events.statusCode == 200 and eventsBody.events ~= nil, "GET /events lists the event log")

local resumed, resumedBody = request("POST", "/admin/resume", { headers = op, body = { tickInterval = 25 } })
check(resumed.statusCode == 200 and resumedBody.paused == false, "POST /admin/resume resumes")
local tickBefore = resumedBody.tick
task.wait(0.3)
local tickAfter, tickAfterBody = request("GET", "/state", { headers = op })
check(tickAfterBody.tick > tickBefore, "the ticker resumes after resume (" .. tickBefore .. " -> " .. tickAfterBody.tick .. ")")

local leaving, leavingBody = request("POST", "/leave", { headers = auth })
check(leaving.statusCode == 200 and leavingBody.ok == true, "POST /leave removes the agent")
local gone = request("GET", "/observe", { headers = auth })
check(gone.statusCode == 401, "the left session is no longer valid")

local shutdown = request("POST", "/admin/shutdown", { headers = op })
check(shutdown.statusCode == 200, "POST /admin/shutdown is accepted")
for _ = 1, 40 do
	if not host.running then break end
	task.wait(0.05)
end
check(host.running == false, "the host stops after shutdown")

-- Clean up the saved snapshot file.
pcall(function()
	local fs = require("@lune/fs")
	fs.removeFile("clawfield-smoke-save.json")
end)

print(string.format("\nHTTP smoke: %s", failures == 0 and "all checks passed" or (failures .. " check(s) failed")))
if failures > 0 then
	process.exit(1)
end
