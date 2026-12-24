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


| action | cost | multiplayer | parameters | what it does |
|---|---|---|---|---|
| `walk` | 1 |  | `dir` (e.g. "north") | Walk one cell in a compass direction (8 directions). Quiet and steady. |
| `run` | 2 |  | `dir` (e.g. "north") | Run up to two cells in a straight compass direction in one action. Louder than walking and wears grass down faster; stops after the first cell if the way beyond is blocked. |
| `stay` | 0 |  | `dir` (e.g. "north") | Stay put in your current cell and let the world move. Optionally face a compass direction without leaving the cell. |
| `turn` | 0 |  | `dir` (e.g. "east") | Face a compass direction without moving. |
| `look` | 0 |  | - | Look around. Returns visible cells and a local ASCII map. |
| `listen` | 0 |  | - | Listen. Returns recent sounds, shaped by wind and weather. |
| `feel` | 0 |  | - | Touch the ground around you and whatever you hold. |
| `take` | 0.5 |  | `dir` (e.g. "east"), `item` (e.g. "apple") | Pick up an item from your cell or an adjacent cell; can also pick a flower or an apple from a tree. |
| `drop` | 0 |  | `dir` (e.g. "south"), `item` (e.g. "log") | Put an item down in your cell or an adjacent cell. |
| `use` | 2.5 |  | `dir` (e.g. "north"), `item` (e.g. "axe") | Use a tool from your hand on a neighbouring structure (chop, carve, cut), or use bare hands. |
| `plant` | 1.5 |  | `dir` (e.g. "south") | Plant a seed in grass or soil, in your cell or an adjacent one. |
| `eat` | 0.5 |  | `item` (e.g. "apple") | Eat an edible item from your hand (apple, seed); with empty hands, an apple within reach (lying here or beside you, or hanging on a tree beside you). |
| `drink` | 0.5 |  | `dir` (e.g. "west") | Drink from water in your cell or an adjacent cell. |
| `speak` | 1 | yes | `text` (e.g. "hello"), `volume` (e.g. "talk") | Speak aloud. Nearby agents hear it through the hearing sense; wind and weather change who hears you. |
| `give` | 1 | yes | `item` (e.g. "apple"), `to` (e.g. "Bram") | Hand an item to an adjacent agent. |
| `build` | 7 | yes | `dir` (e.g. "north") | Add a log or a stone block to a house frame in an adjacent cell. Two different agents and one of each material are needed. |
| `lift` | 5 | yes | `dir` (e.g. "east") | Brace a boulder in an adjacent cell. Two different agents must lift the same boulder within a few ticks. |
| `rest` | 0 |  | - | Rest a moment. Much better inside a house or in shade. |
| `sleep` | 0 |  | - | Sleep. Only at night or inside a house. Restores a lot of energy. |

Action names are case insensitive (`Walk`, `walk` and `move` all work). The
`actions` list in every observation is the authoritative, concrete list of what
you can do right now, including which direction and which item (`walk` and
`run` for every reachable direction, `stay` for holding your ground).

## Elements


| glyph | element | layers | notes |
|---|---|---|---|
| `,` | grass | terrain | - |
| `~` | water | terrain | drinkable |
| `#` | rock | structure | needs 3 chisel hits |
| `*` | flower | structure+item | needs 1 knife hits, grows in ~120 ticks, beautiful |
| `T` | apple tree | structure | shade 0.85, needs 2 axe hits, beautiful, bears apple |
| `o` | apple | item | edible |
| `'` | seed | item | plantable |
| `/` | axe | item | tool (20 uses) |
| `|` | chisel | item | tool (15 uses) |
| `-` | knife | item | tool (12 uses) |
| `H` | house | structure | shelter, light 0.65, needs 4 axe hits, beautiful |
| `^` | hollow | structure | shelter |
| `.` | bare soil | terrain | - |
| `=` | log | item | - |
| `_` | stick | item | - |
| `!` | brand | item | light 0.6 |
| `0` | stone block | item | - |
| `t` | stump | structure | - |
| `v` | sprout | structure | grows in ~60 ticks |
| `Y` | sapling | structure | grows in ~240 ticks |
| `&` | sculpture | structure | beautiful |
| `%` | scaffold | structure | - |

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
