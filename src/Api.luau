--!nonstrict
-- Clawfield :: agent facing API.
--
-- One function builds the observation an LLM sees. One builds API.md from the
-- same registries, so the docs can never drift from the rules.

local Util = require("./Util")
local Elements = require("./Elements")
local Agents = require("./Agents")
local Actions = require("./Actions")
local Senses = require("./Senses")
local Physical = require("./Physical")

local Api = {}

local function handInfo(agent, item)
	local def = Elements.get(item)
	local info = {
		item = item,
		name = def and def.name or item,
		glyph = def and def.glyph or "?",
		tool = def and def.isTool or false,
		edible = def and def.edible or false,
	}
	if def and def.isTool then
		info.usesLeft = Agents.toolWearLeft(agent, item)
	end
	return info
end

function Api.observation(world, agent, opts)
	opts = opts or {}
	if agent.profile == "physical" then
		return Physical.observation(world, agent)
	end
	local perception = Senses.perceive(world, agent, opts)
	local env = world.env
	local hands = {}
	for _, item in ipairs(agent.hands) do
		hands[#hands + 1] = handInfo(agent, item)
	end

	return {
		ok = true,
		world = {
			name = world.name,
			scenario = world.scenario,
			width = world.width,
			height = world.height,
			tick = world.tick,
			seed = world.seed,
		},
		you = {
			id = agent.id,
			name = agent.name,
			x = agent.x,
			y = agent.y,
			facing = agent.facing,
			energy = Util.round(agent.energy, 1),
			hydration = Util.round(agent.hydration, 1),
			comfort = Util.round(agent.comfort, 1),
			health = Util.round(agent.health, 1),
			wetness = Util.round(agent.wetness, 2),
			warmth = Util.round(agent.warmth, 2),
			status = agent.status,
			alive = agent.alive,
			hands = hands,
		},
		time = env:describe(),
		sight = perception.sight,
		hearing = perception.hearing,
		touch = perception.touch,
		taste = perception.taste,
		comfort = perception.comfort,
		discomfort = perception.discomfort,
		actions = Actions.available(world, agent),
		events = perception.events,
	}
end

--------------------------------------------------------------------------------
-- Generated documentation
--------------------------------------------------------------------------------

local function elementNotes(def)
	local notes = {}
	if def.isTool then
		notes[#notes + 1] = "tool (" .. tostring(def.uses or 0) .. " uses)"
	end
	if def.edible then notes[#notes + 1] = "edible" end
	if def.drinkable then notes[#notes + 1] = "drinkable" end
	if def.plantable then notes[#notes + 1] = "plantable" end
	if def.shelter and def.shelter > 0 then notes[#notes + 1] = "shelter" end
	if def.shade and def.shade > 0 then notes[#notes + 1] = "shade " .. def.shade end
	if def.light and def.light > 0 then notes[#notes + 1] = "light " .. def.light end
	if def.tool and def.work and def.work > 0 then
		notes[#notes + 1] = "needs " .. def.work .. " " .. def.tool .. " hits"
	end
	if def.growthTime and def.growthTime > 0 then
		notes[#notes + 1] = "grows in ~" .. def.growthTime .. " ticks"
	end
	if def.beauty and def.beauty > 0 then notes[#notes + 1] = "beautiful" end
	if def.fruit then notes[#notes + 1] = "bears " .. def.fruit end
	if #notes == 0 then notes[#notes + 1] = "-" end
	return table.concat(notes, ", ")
end

function Api.elementsMarkdown()
	local lines = {
		"| glyph | element | layers | notes |",
		"|---|---|---|---|",
	}
	for _, id in ipairs(Elements.list) do
		local def = Elements.get(id)
		lines[#lines + 1] = string.format(
			"| `%s` | %s | %s | %s |",
			def.glyph, def.name, table.concat(def.layers, "+"), elementNotes(def)
		)
	end
	return table.concat(lines, "\n")
end

function Api.actionsMarkdown()
	local lines = {
		"| action | cost | multiplayer | parameters | what it does |",
		"|---|---|---|---|---|",
	}
	for _, entry in ipairs(Actions.catalog()) do
		local params = {}
		for key, example in pairs(entry.params) do
			params[#params + 1] = string.format("`%s` (e.g. %q)", key, tostring(example))
		end
		table.sort(params)
		lines[#lines + 1] = string.format(
			"| `%s` | %s | %s | %s | %s |",
			entry.name, entry.cost, entry.multiplayer and "yes" or "",
			#params > 0 and table.concat(params, ", ") or "-",
			entry.description
		)
	end
	return table.concat(lines, "\n")
end

function Api.apiMarkdown(world)
	local parts = {}
	parts[#parts + 1] = [[
# Clawfield API

You are an embodied agent in **Clawfield**, a 100x100 cell meadow rendered as a
board game. The world is shared with other agents, runs in ticks (one tick is
one game minute), and reacts to weather, light, wind and to what everyone does.

Coordinates are `(x, y)`, with `x` growing east and `y` growing south.
Directions are `north`, `northeast`, `east`, `southeast`, `south`, `southwest`,
`west`, `northwest`.

## The loop

1. `POST /join?name=YourName` returns `{"session": "...", "agent_id": "..."}`.
2. `GET /observe` with header `X-Session: <session>` returns everything you can
   see, hear, feel, taste and how comfortable you are.
3. `POST /input` with header `X-Session: <session>` and a JSON body
   `{"type": "Walk", "data": {"dir": "north"}}` performs one action.
   The response contains the action result and a fresh observation.

Movement is part of the action set: `walk` one cell, `run` up to two cells
in a straight line (2 energy, louder, wears grass down faster), or `stay` put
(optionally with `{"dir": "east"}` to face a way). Older names still work:
`move`/`go`/`step` mean `walk`, `wait`/`idle`/`noop` mean `stay`,
`sprint`/`dash` mean `run`.

Generated NPCs (Ada, Bram, Cleo, ...) roam on their own: every few ticks they
walk, run, rest, drink from the lake or sleep at night, so their `x`/`y` change
over time even when nobody acts. Agents that join over HTTP stay where they are
until their own commands move them.

The simulation advances on its own. Acting does not stop time.

## Observation

```json
{
  "you": { "name": "Ada", "x": 50, "y": 50, "energy": 98, "comfort": 71,
           "hands": [{"item": "axe", "usesLeft": 20}] },
  "time": { "day": 1, "time": "07:12", "season": "spring",
            "weather": {"kind": "rain", "intensity": 0.6},
            "wind": {"dir": "northwest", "strength": 0.4},
            "light": 0.52, "temperature": 11.4 },
  "sight": { "radius": 5, "ascii": "...", "cells": [ ... ] },
  "hearing": { "sounds": [ ... ] },
  "touch": { "cells": [ ... ], "hands": [ ... ] },
  "taste": { ... },
  "comfort": { "value": 62, "status": "uneasy", "factors": [ ... ] },
  "discomfort": { "sources": [ ... ] },
  "actions": [ { "action": "use", "item": "axe", "dir": "north", "hint": "chop the tree" } ],
  "events": [ ... ]
}
```

`sight.ascii` is a local map centred on you; `@` is you, letters and punctuation
are elements, and a space is unseen. `sight.cells` has the same cells as data.

## Actions

]]
	parts[#parts + 1] = Api.actionsMarkdown()
	parts[#parts + 1] = [[

Action names are case insensitive (`Walk`, `walk` and `move` all work). The
`actions` list in every observation is the authoritative, concrete list of what
you can do right now, including which direction and which item (`walk` and
`run` for every reachable direction, `stay` for holding your ground).

## Elements

]]
	parts[#parts + 1] = Api.elementsMarkdown()
	parts[#parts + 1] = [[

## Senses

* **Sight** is limited by light and blocked by trees, boulders and other opaque
  things. At night it shrinks to a couple of cells unless you stand in a lit
  house.
* **Hearing** is limited by loudness, wind and weather. Speech is carried
  downwind and muffled by rain; a whisper only reaches an adjacent cell.
* **Touch** describes the four neighbouring cells and whatever is in your hands
  (texture, temperature, sharpness).
* **Taste** is the memory of your last meal or drink.
* **Fire**: a burning cell is marked `fire` (its strength) in sight; you hear it crackle within 7 cells, and touch
  feels its heat.
* **Comfort** is a number from 0 to 100 with named factors (shelter, wet, cold,
  hungry, dark, beauty, noise). **Discomfort** lists the negative factors.
* **Health** falls when comfort stays near zero, when you freeze, or when you
  are hurt. It regenerates slowly when you are rested, fed and dry.

## Multiplayer

* `build` places a house frame in an adjacent cell. One agent adds a **log**,
  another agent adds a **stone block**. Two different agents and both materials
  are required. The frame decays if nobody finishes it.
* `lift` braces an adjacent boulder. A second agent must call `lift` on the same
  boulder within a few ticks; then it moves one cell away from the first agent.
* `give` hands an item to an adjacent agent.
* `speak` is heard by everyone within range; the `volume` can be `whisper`,
  `talk` or `shout`.

## Useful patterns

* Find a tool: `look`, then `take` the axe/chisel/knife from the ground.
* Get food: `use` a tree with bare hands to shake an apple loose, `take` it, `eat` it.
* Make a house: chop a tree with an axe for a log, carve a boulder with a chisel
  for a stone block, then `build` the same empty cell from two sides.
* Survive weather: rain and snow soak you; stand in a house or a hollow (a natural shelter) to dry off and warm up.
  Among trees you are half out of the rain and wind. Moving warms you for a while, and so does company.
* Eat and drink near at hand: `eat` with nothing edible in hand bites an apple lying or hanging within reach;
  after rain you can `drink` from a puddle (`puddle: true` in what you see) where you stand or beside you. Springs are scattered over the meadow.
* Fire: lightning sets heaps of fallen sticks burning. Beside a fire you are warmer, dry fast and can see in the
  dark; standing in it burns. `take` from a fire gives a burning `brand`; `drop` it on open ground ahead to start a
  fire there; sticks dropped beside a fire feed it.

## The physical view (`profile: "physical"`)

Join with `{"name": "...", "profile": "physical"}` (or `?profile=physical`) to observe the world as a body
would: through quantities only. Nothing in this view names an element, an agent, an event or a feeling, and the
world does not judge comfort for it. It is meant for agents that must learn what things are from how they look,
sound, feel and taste, and from what follows.

* Positions are in the body's own frame: `f` cells ahead (negative: behind), `r` cells to the right (negative: left).
* `sight.cells[]`: `ground` colour as seen (fixed physical colours times the light there), `light`, and when
  present `thing` (colour `c`, height `h`, `view` = blocks the view, `way` = blocks the way, `spots` = small
  coloured things on it), `loose[]` (colour, height), `body` (another body: colour, height, `turned` = its facing
  in your frame), `snow`, `glow` (something that gives its own light and flickers: colour, height).
* `hearing.sounds[]`: `f`, `r` (unit direction), `level`, `pitch`, `length`, `grain`. Your own sounds come from
  `f = r = 0`. Speech sounds like its words, with no speaker named. A crackle is a sound too. Also `rain`, `wind`
  (`level`, from `f`, `r`), `hum`.
* `touch`: `cells[]` (here and the four sides: `ground` and `thing` with `hard`, `rough`, `soft`, `sharp`, `wet`,
  `temp`; `loose` count and sharpness; `snow`), `hands[]` (the same qualities and `mass`).
* `taste` (last thing swallowed): `sweet`, `earthy`, `fresh`, `intensity`, `ago` ticks.
* `skin`: `air` and `felt` temperature, `wet`, `rain`, `snow`, `sun`, `wind` on the skin, ambient `light`.
* `body`: `energy`, `hydration`, `stomach`, `reserve`, `mouth` (how dry, 0-1), `health`, `hurt`, `held`, `alive`, `last` (`ok`, `ago`: whether the last act worked).
* `POST /input` answers a physical agent with `ok`, `tick` and the new observation only (with `"quiet": true`,
  just `ok` and `tick`). Directions may be given in your own frame: `ahead`, `ahead-right`, `right`,
  `behind-right`, `behind`, `behind-left`, `left`, `ahead-left`.
* A physical body's health follows physical conditions only: it suffers when thirst runs dry, when freezing while
  wet, or with no energy left, and mends when watered, fed and warm. It never falls below 1: a physical body suffers but does not die. It pays a tenth of the energy for each act (a step 0.1, a run 0.2): it acts every few ticks, not once every few minutes.

## Operator endpoints

`GET /snapshot`, `GET /state`, `GET /render`, `GET /map.svg`, `GET /live/data`
and `/admin/*` require the operator token. They are not part of the agent API.

Operators can watch the world live in a browser at `GET /live` (or `/` from a
browser). The page is self-contained, works offline, draws the board with emoji
or classic glyphs, and polls `GET /live/data` with the operator token printed
at server startup. Use `POST /admin/tick`, `/admin/pause`, `/admin/weather`,
`/admin/theme` and `/admin/setcolor` to steer or recolor it.
]]
	return table.concat(parts, "\n")
end

return Api

