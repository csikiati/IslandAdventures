--!nonstrict
-- Clawfield :: the physical view.
--
-- An agent that joins with profile "physical" observes the world as a body would: through quantities, never
-- through words. Nothing in this view names an element, an agent, an event or a feeling; a test scans every
-- physical observation for names. What a thing is must be learnt from how it looks, sounds, feels and tastes,
-- and from what follows. The world reports only physical conditions; what is pleasant or not is for the body's
-- owner (the agent's own mind) to make of them, so the world's comfort and its factors are left out here.
--
-- Positions are given in the body's own frame: f = how far ahead (negative behind), r = how far to the right
-- (negative to the left), in cells. Colours are fixed physical colours (not the display theme), as seen: scaled by
-- the light falling there.

local Util = require("./Util")
local Elements = require("./Elements")
local Fire = require("./Fire")
local Agents = require("./Agents")
local Env = require("./Environment")
local Senses = require("./Senses")

local Physical = {}

Physical.PROFILES = { physical = true, words = true }

local function rgb(hex)
	hex = hex:gsub("#", "")
	local n = tonumber(hex, 16)
	return { math.floor(n / 65536) % 256 / 255, math.floor(n / 256) % 256 / 255, n % 256 / 255 }
end

-- Fixed physical qualities of each element. h: height (cells), mass (kg), hard/rough/soft/sharp/wet: 0..1,
-- heat: temperature offset against the air (C), taste: sweet, earthy, fresh, intensity.
Physical.QUALITIES = {
	grass = { color = rgb("#7cc24a"), h = 0, hard = 0.1, rough = 0.2, soft = 0.8, heat = 0 },
	water = { color = rgb("#59c7f0"), h = 0, hard = 0, rough = 0, soft = 1, wet = 1, heat = -5,
		taste = { sweet = 0, earthy = 0, fresh = 1, intensity = 0.5 } },
	dirt = { color = rgb("#a07a52"), h = 0, hard = 0.3, rough = 0.5, soft = 0.6, heat = 0 },
	rock = { color = rgb("#c2c2c2"), h = 1.5, mass = 500, hard = 1, rough = 0.8, heat = -2 },
	flower = { color = rgb("#ff74b0"), h = 0.4, mass = 0.05, hard = 0.05, soft = 0.9, heat = 0,
		taste = { sweet = 0.6, earthy = 0.1, fresh = 0.2, intensity = 0.6 } },
	tree = { color = rgb("#3f9a55"), h = 5, mass = 800, hard = 0.7, rough = 0.8, heat = -1 },
	apple = { color = rgb("#e8574f"), h = 0.1, mass = 0.2, hard = 0.3, soft = 0.4, heat = 0,
		taste = { sweet = 0.9, earthy = 0, fresh = 0.3, intensity = 0.9 } },
	seed = { color = rgb("#e3c97b"), h = 0.02, mass = 0.01, hard = 0.6, rough = 0.3, heat = 0,
		taste = { sweet = 0, earthy = 0.8, fresh = 0, intensity = 0.3 } },
	axe = { color = rgb("#d7dee2"), h = 0.1, mass = 2, hard = 1, rough = 0.1, sharp = 1, heat = -2 },
	chisel = { color = rgb("#b9c4cb"), h = 0.05, mass = 0.5, hard = 1, rough = 0.1, sharp = 1, heat = -2 },
	knife = { color = rgb("#f2f5f7"), h = 0.03, mass = 0.3, hard = 1, rough = 0.1, sharp = 1, heat = -2 },
	house = { color = rgb("#e0a267"), h = 3.5, mass = 5000, hard = 0.7, rough = 0.5, heat = 5 },
	hollow = { color = rgb("#8d8270"), h = 1.8, mass = 5000, hard = 0.9, rough = 0.7, heat = 2 },
	log = { color = rgb("#b07a4d"), h = 0.4, mass = 30, hard = 0.7, rough = 0.8, heat = -1 },
	stick = { color = rgb("#9c7a55"), h = 0.1, mass = 0.3, hard = 0.6, rough = 0.7 },
	brand = { color = rgb("#ff8a2a"), h = 0.15, mass = 0.3, hard = 0.6, rough = 0.7, heat = 40 },
	stone = { color = rgb("#a8a8a8"), h = 0.3, mass = 25, hard = 1, rough = 0.7, heat = -2 },
	stump = { color = rgb("#8f6a48"), h = 0.5, mass = 200, hard = 0.7, rough = 0.8, heat = -1 },
	sprout = { color = rgb("#a5d96b"), h = 0.15, mass = 0.02, hard = 0.05, soft = 0.9, heat = 0 },
	sapling = { color = rgb("#6fc46f"), h = 1.5, mass = 5, hard = 0.5, rough = 0.5, heat = 0 },
	sculpture = { color = rgb("#e8e8e8"), h = 1.8, mass = 400, hard = 1, rough = 0.2, heat = -2 },
	scaffold = { color = rgb("#d8b23c"), h = 2.5, mass = 60, hard = 0.6, rough = 0.6, heat = 0 },
}
Physical.BODY = { color = rgb("#c9a68c"), h = 1.7 }    -- every agent's body looks alike

local function q(id)
	return Physical.QUALITIES[id] or { color = { 0.5, 0.5, 0.5 }, h = 0, hard = 0.5 }
end

local function r2(v) return Util.round(v, 2) end
local function r1(v) return Util.round(v, 1) end

local function seen(color, light)
	return { r2(color[1] * light), r2(color[2] * light), r2(color[3] * light) }
end

-- The body's frame: forward along facing, right to its right.
function Physical.frame(agent)
	local fx, fy = Util.delta(agent.facing or "south")
	local len = math.sqrt(fx * fx + fy * fy)
	fx, fy = fx / len, fy / len
	return function(dx, dy)
		return r2(dx * fx + dy * fy), r2(dx * -fy + dy * fx)
	end
end

-- Directions in the body's own frame, clockwise from the way it faces, and the compass direction each one is now.
Physical.RELATIVE = { "ahead", "ahead-right", "right", "behind-right", "behind", "behind-left", "left", "ahead-left" }

function Physical.compass(agent, rel)
	local turn = table.find(Physical.RELATIVE, string.lower(rel))
	if not turn then return nil end
	local at = table.find(Util.DIR_ORDER, agent.facing or "south") or 5
	return Util.DIR_ORDER[(at - 1 + turn - 1) % 8 + 1]
end

--------------------------------------------------------------------------------
-- Sight
--------------------------------------------------------------------------------

function Physical.sight(world, agent)
	local env = world.env
	local radius = Senses.sightRadius(world, agent)
	local toBody = Physical.frame(agent)
	local cells = {}
	for y = agent.y - radius, agent.y + radius do
		for x = agent.x - radius, agent.x + radius do
			local dx, dy = x - agent.x, y - agent.y
			local dist = math.sqrt(dx * dx + dy * dy)
			local cell = world:cell(x, y)
			if cell and dist <= radius + 0.35 and not (dx == 0 and dy == 0) then
				local light = env:lightAt(world, x, y)
				if (light >= 0.09 or dist <= 1.5) and Senses.lineOfSight(world, agent, x, y) then
					local f, r = toBody(dx, dy)
					local entry = { f = f, r = r, d = r1(dist), light = r2(light),
						ground = seen(q(world:puddleAt(x, y) and "water" or cell.terrain).color, light) }     -- a puddle looks like water
					if cell.structure then
						local s = q(cell.structure)
						local def = Elements.get(cell.structure)
						local grown = (cell.growth or 1)
						if cell.structure == "tree" or cell.structure == "house" or cell.structure == "rock" or cell.structure == "hollow" then grown = 1 end
						entry.thing = {
							c = seen(s.color, light),
							h = r2(s.h * math.max(grown, 0.2)),
							view = def and def.opaque or false,
							way = not (def and def.walkable),
						}
						if cell.structure == "tree" and (cell.fruit or 0) > 0 then
							entry.thing.spots = { c = seen(q("apple").color, light), n = cell.fruit }
						end
					end
					if (cell.fire or 0) > 0 then
						-- a flame gives its own light: its colour is not dimmed by the dark; it flickers
						local s = Fire.strength(cell)
						local flick = 0.85 + 0.15 * math.sin(world.tick * 1.7 + x * 3.1 + y * 5.3)
						entry.glow = { c = { r2(1.0 * flick), r2(0.55 * flick), r2(0.15 * flick) }, h = r2(0.3 + 0.7 * s) }
					end
					if #cell.items > 0 then
						entry.loose = {}
						for _, item in ipairs(cell.items) do
							local it = q(item)
							entry.loose[#entry.loose + 1] = { c = seen(it.color, light), h = r2(it.h) }
						end
					end
					if cell.snow > 0.05 then entry.snow = r2(cell.snow) end
					local other = world:agentAt(x, y)
					if other and other.id ~= agent.id then
						local of, orr = toBody(Util.delta(other.facing or "south"))
						entry.body = { c = seen(Physical.BODY.color, light), h = Physical.BODY.h, turned = { f = of, r = orr } }
					end
					cells[#cells + 1] = entry
				end
			end
		end
	end
	return { radius = radius, cells = cells }
end

--------------------------------------------------------------------------------
-- Hearing
--------------------------------------------------------------------------------

-- How each kind of sound sounds: pitch 0..1 (low..high) and length 0..1. Speech sounds as its own text does.
Physical.SOUNDS = {
	move = { 0.15, 0.1 }, trample = { 0.2, 0.1 }, take = { 0.5, 0.1 }, drop = { 0.3, 0.1 },
	chop = { 0.35, 0.3 }, carve = { 0.7, 0.3 }, cut = { 0.8, 0.15 }, shake = { 0.45, 0.25 },
	pick = { 0.6, 0.1 }, plant = { 0.25, 0.15 }, eat = { 0.5, 0.2 }, drink = { 0.3, 0.25 },
	rest = { 0.1, 0.3 }, sleep = { 0.1, 0.5 }, give = { 0.55, 0.1 }, build = { 0.3, 0.35 },
	house = { 0.2, 0.8 }, lift = { 0.15, 0.4 }, ["break"] = { 0.9, 0.2 }, death = { 0.1, 0.6 },
	damage = { 0.6, 0.2 },
}

local function soundOf(ev)
	if ev.kind == "speak" and type(ev.text) == "string" then
		local h = tonumber(Util.fnv1a(ev.text), 16)
		return { (h % 997) / 996, math.min(#ev.text / 20, 1), (math.floor(h / 997) % 991) / 990 }
	end
	local s = Physical.SOUNDS[ev.kind]
	if s then return { s[1], s[2], 0 } end
	local h = tonumber(Util.fnv1a(tostring(ev.kind)), 16)
	return { (h % 997) / 996, 0.2, 0 }
end

local function windFactor(env, dx, dy)
	local wdx, wdy = env:windVector()
	local len = math.sqrt(dx * dx + dy * dy)
	if len == 0 or (wdx == 0 and wdy == 0) then return 1 end
	local dot = ((-dx) * wdx + (-dy) * wdy) / (len * math.sqrt(wdx * wdx + wdy * wdy))
	return Util.clamp(1 + 0.45 * dot * env.windStrength, 0.55, 1.6)
end

function Physical.hearing(world, agent)
	local env = world.env
	local mask = Env.WEATHER_SOUND[env.weather] or 1
	local toBody = Physical.frame(agent)
	local sounds = {}
	for _, ev in ipairs(world.events:since(world.tick - 2)) do
		local loud = ev.loud or 0
		if loud > 0 then
			local own = ev.agent == agent.id
			local dx, dy = ev.x - agent.x, ev.y - agent.y
			local dist = own and 0 or math.sqrt(dx * dx + dy * dy)
			local range = (ev.range or (2 + 10 * loud)) * (own and 1 or windFactor(env, dx, dy)) * mask
			if dist <= range * 1.7 then
				local level = loud * Util.clamp(1 - dist / (range * 1.7), 0, 1)
				local sig = soundOf(ev)
				local f, r = 0, 0
				if dist > 0 then
					f, r = toBody(dx / dist, dy / dist)
				end
				sounds[#sounds + 1] = { f = f, r = r, level = r2(level), pitch = r2(sig[1]), length = r2(sig[2]),
					grain = r2(sig[3]) }
			end
		end
	end
	for _, c in ipairs(Fire.crackles(world, agent.x, agent.y, 7)) do     -- fires crackle
		if c.level > 0.005 then
			local f, r = 0, 0
			if c.dist > 0 then f, r = toBody(c.dx / c.dist, c.dy / c.dist) end
			sounds[#sounds + 1] = { f = f, r = r, level = r2(c.level * mask), pitch = 0.8, length = 0.3, grain = 0.6 }
		end
	end
	local wdx, wdy = env:windVector()
	local wf, wr = 0, 0
	if wdx ~= 0 or wdy ~= 0 then
		local l = math.sqrt(wdx * wdx + wdy * wdy)
		wf, wr = toBody(-wdx / l, -wdy / l)       -- where the wind comes from
	end
	return {
		sounds = sounds,
		rain = r2(env.rain * mask),
		wind = { level = r2(env.windStrength * mask), f = wf, r = wr },
		hum = r2((env.weather == "sunshine" and env.phase == "day") and env.sun * 0.3 or 0),
	}
end

--------------------------------------------------------------------------------
-- Touch, taste, skin, body
--------------------------------------------------------------------------------

local function feel(id, extraHeat, env)
	local s = q(id)
	return { hard = r2(s.hard or 0), rough = r2(s.rough or 0), soft = r2(s.soft or 0), sharp = r2(s.sharp or 0),
		wet = r2(s.wet or 0), temp = r1(env.temperature + (s.heat or 0) + (extraHeat or 0)) }
end

function Physical.touch(world, agent)
	local env = world.env
	local toBody = Physical.frame(agent)
	local out = { cells = {}, hands = {} }
	local function inspect(dx, dy)
		local cell = world:cell(agent.x + dx, agent.y + dy)
		if not cell then return end
		local f, r = toBody(dx, dy)
		local snowHeat = cell.snow > 0.1 and -8 * cell.snow or 0
		local fireHeat = (cell.fire or 0) > 0 and 40 * Fire.strength(cell) or 0
		local under = world:puddleAt(agent.x + dx, agent.y + dy) and "water" or cell.terrain
		local e = { f = f, r = r, ground = feel(under, snowHeat + fireHeat, env) }
		e.ground.wet = r2(math.max(e.ground.wet, cell.moisture or 0))
		if cell.structure then e.thing = feel(cell.structure, 0, env) end
		if #cell.items > 0 then
			local sharp, n = 0, 0
			for _, item in ipairs(cell.items) do
				n += 1
				sharp = math.max(sharp, q(item).sharp or 0)
			end
			e.loose = { n = n, sharp = sharp }
		end
		if cell.snow > 0.1 then e.snow = r2(cell.snow) end
		out.cells[#out.cells + 1] = e
	end
	inspect(0, 0)
	inspect(0, -1); inspect(1, 0); inspect(0, 1); inspect(-1, 0)
	for _, item in ipairs(agent.hands) do
		local h = feel(item, 0, env)
		h.mass = q(item).mass or 0.1
		out.hands[#out.hands + 1] = h
	end
	return out
end

function Physical.taste(world, agent)
	local meal = agent.lastMeal
	if not meal then return nil end
	local t = q(meal.item).taste or { sweet = 0, earthy = 0, fresh = 0, intensity = 0.3 }
	return { sweet = t.sweet, earthy = t.earthy, fresh = t.fresh, intensity = t.intensity,
		ago = world.tick - (meal.tick or world.tick) }
end

function Physical.skin(world, agent)
	local env = world.env
	local sheltered = Agents.sheltered(world, agent)
	local cover = Agents.cover(world, agent)
	local shade = Agents.shade(world, agent)
	return {
		air = r1(env.temperature),
		felt = r1(env:feltTemperature(agent.wetness, sheltered, cover) + Fire.heatAt(world, agent.x, agent.y)
			+ Agents.bodyHeat(world, agent)),
		wet = r2(agent.wetness),
		rain = r2(env.rain * (1 - cover)),
		snow = r2(env.snow * (1 - cover)),
		sun = r2(sheltered and 0 or env.sun * env.light * (1 - shade)),
		wind = r2(env.windStrength * (1 - cover)),
		light = r2(env:lightAt(world, agent.x, agent.y)),
	}
end

function Physical.body(world, agent)
	return {
		energy = r1(agent.energy),
		hydration = r1(agent.hydration),
		stomach = r2(agent.stomach or 0),
		reserve = r2(agent.reserve or 0),
		mouth = r2(agent.mouth or 0),
		health = r1(agent.health),
		hurt = r2(agent.hurt or 0),
		held = #agent.hands,
		alive = agent.alive,
		last = agent.lastOk ~= nil and { ok = agent.lastOk, ago = world.tick - (agent.lastOkTick or world.tick) } or nil,
	}
end

function Physical.observation(world, agent)
	agent.lastSenseTick = world.tick
	return {
		ok = true,
		tick = world.tick,
		sight = Physical.sight(world, agent),
		hearing = Physical.hearing(world, agent),
		touch = Physical.touch(world, agent),
		taste = Physical.taste(world, agent),
		skin = Physical.skin(world, agent),
		body = Physical.body(world, agent),
	}
end

return Physical
