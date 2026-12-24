# Clawfield Specification

Version `clawfield/1`. This document describes the simulation model, rules, formulas, protocol, configuration and snapshot format implemented in `src/`. The agent-facing summary is generated into `API.md` (`lune run main.luau api`) from the same registries, so tables here and there describe the same 22 elements and 19 actions.

Sections marked *(Dec 2026)* describe changes made for the ELEMER study (a world livable by a body that does not
plan): the ground kept whole, rot, springs and hollows, puddles, cover, a milder sky, the body's own warmth, fire,
eating within reach, and physical bodies.

## 1. Model overview

- **Board**: rectangular grid, default `100 x 100` = 10,000 cells. Coordinates are 1-based: `x` grows east (1..100), `y` grows south (1..100). Cell index is `(y - 1) * width + x`.
- **Layers per cell**: one `terrain`, zero or one `structure`, and a list of loose `items` (max 4; `World:dropItem` overflows to the first neighbour with room that is ground or a tree cell, never water or a rock). One element id may live on several layers (a `flower` is both a structure and an item).
- **Agents**: up to any number (population cap applies to `/join`: default 16, NPCs included). Each stands on one cell, blocks it, and has two hand slots.
- **Time**: discrete ticks. One tick is one game minute; a day is 600 ticks. The world advances on a real-time ticker (`server.tick_ms`, default 500 ms) independently of requests, or manually via `POST /admin/tick`.
- **Tick order** (`World:step`): `tick += 1` -> `Environment:step` (weather/wind update, emits `weather` event on change) -> `Physics.step` (all cells in row-major order) -> `Fire.step` (§4.1) -> for each alive agent in join order: `Agents.passive`, then `Actions.roam` if the agent is a roaming NPC (§5.3) -> event log pruned to the last 120 ticks. Events older than the log capacity (400) are dropped from the front.
- **Commands**: an action runs immediately at the current tick through `World:command` -> `Actions.run`, never advances time, and may itself emit events (noise, speech, breakage).
- **Purity**: `src/` is pure Luau (no Roblox or Lune APIs). `server.luau` (Lune host) and `main.luau` (CLI) are thin shells.

### 1.1 Cell fields

| Field | Default | Meaning |
|---|---|---|
| `terrain` | `"grass"` | `grass`, `water`, `dirt` |
| `structure` | `nil` | standing element id or nil |
| `items` | `{}` | loose item ids, max 4 |
| `moisture` | `0.4` | 0..1 soil moisture |
| `snow` | `0` | 0..1 snow cover |
| `growth` | `0` | growth progress 0..1 (also `1` on mature structures) |
| `variant` | `nil` | what a sapling becomes: `"flower"` (default) or `"tree"` |
| `fruit` | `0` | apples on a tree (0..3) |
| `work` | `0` | accumulated tool hits on a tree/rock/house |
| `polish` | `0` | sculpture refinement steps (0..3) |
| `trample` | `0` | grass wear before it turns to dirt (threshold 1) |
| `age` | `0` | ticks a stump has existed |
| `blueprint` | `nil` | `{ progress, helpers = {[agentId]=true}, wood, stone, tick }` for a scaffold |
| `fire` | `nil` | ticks of fuel left when the cell is burning (max 600) *(Dec 2026)* |
| `spring` | `nil` | `true` on a spring: a water cell that never dries *(Dec 2026)* |
| `flooded` | `nil` | `true` on water that spread over land; it recedes in dry weather *(Dec 2026)* |

Snapshot serialization omits fields equal to their defaults (except `structure`/`items` when present).

### 1.2 Agent fields

`id` (e.g. `a1`, `a2`, ...), `name`, `colorIndex` (cycles the 10 agent colors), `x`, `y`, `facing` (compass direction, default `south`), `energy` (0..100, starts 100), `hydration` (0..100, starts 100), `comfort` (0..100, starts 70), `health` (0..100, starts 100), `wetness` (0..1), `warmth` (0..1), `hurt` (decays 0.01/tick), `hands` (up to `handLimit = 2`), `toolWear` (`{ [itemId] = usesLeft }`), `lastMeal`, `lastSpeech`, `alive`, `joinedAt`, `actions`, `lastSenseTick`, `spawnX`, `spawnY`, `wander` (boolean, default `false`; `true` on generated NPCs that roam by themselves, §5.3), `roamIn` (integer, ticks until the next autonomous action; default 0), `profile` (`"words"` default or `"physical"`, §16), `lastOk`, `lastOkTick`. Not kept in snapshots *(Dec 2026)*: `exertion` (0..1, warmth from moving), `settled` (tick of the last rest or sleep), `brandLeft` (ticks a held brand still burns).

Spawn: if the requested cell (`x, y` from `/join` body) is missing or not free, `World:findSpawn` searches expanding Chebyshev rings (radius 8 around the requested cell, else map centre) for the first free cell. A duplicate name is suffixed `-N`.

A cell is **free** when its terrain is walkable, it has no non-walkable structure, and no living/connected agent occupies it.

## 2. Elements

`src/Elements.luau` defines 22 elements: the 11 required starting elements and the hollow, plus 10 derived ones.

### 2.1 Starting elements

| Id | Name | Glyph | Layers | Walkable | Opaque | Key properties | Touch | Taste |
|---|---|---|---|---|---|---|---|---|
| `grass` | grass | `,` | terrain | yes | - | tags ground/plant/regrows; seat 1 | soft, cool | earthy 0.2 |
| `water` | water | `~` | terrain | no | - | drinkable; liquid/drink/wet | wet, cold | fresh 0.5 |
| `rock` | rock | `#` | structure | no | yes | hardness 4, tool `chisel`, `work` 3 hits, heavy; stone/heavy/carveable/opaque | rough, cold | - |
| `flower` | flower | `*` | structure + item | yes | no | hardness 1, tool `knife`, 1 hit, beauty 1, growthTime 120, light, pickable/scented | silky, cool, soft | sweet 0.6 |
| `tree` | apple tree | `T` | structure | no | yes | hardness 3, tool `axe`, 2 hits, shade 0.85, beauty 2, fruit `apple`, fruitMax 3 | bark, cool | - |
| `apple` | apple | `o` | item | - | - | edible, light, food/fruit | smooth, cool, soft | sweet 0.9 |
| `seed` | seed | `'` | item | - | - | plantable, light | rough, cool | earthy 0.3 |
| `axe` | axe | `/` | item | - | - | tool, power 3, 20 uses, sharp/wood | steel, cold, sharp | - |
| `chisel` | chisel | `|` | item | - | - | tool, power 2, 15 uses, sharp/stone | steel, cold, sharp | - |
| `knife` | knife | `-` | item | - | - | tool, power 1, 12 uses, sharp/cut | steel, cold, sharp | - |
| `house` | house | `H` | structure | yes | no | hardness 2, tool `axe`, 4 hits, shelter 1, light 0.65, beauty 3; building/shelter/warm | timber, warm | - |
| `hollow` | hollow | `^` | structure | yes | no | hardness 5, shelter 1; shelter/natural. A hollow under an overhang of rock, half grown over *(Dec 2026)* | rough, cool | - |

### 2.2 Derived elements

| Id | Name | Glyph | Layers | Walkable | Key properties |
|---|---|---|---|---|---|
| `dirt` | bare soil | `.` | terrain | yes | ground/soil; regrows to grass when damp |
| `log` | log | `=` | item | - | wood/material; house material |
| `stone` | stone block | `0` | item | - | stone/material, heavy; house material |
| `stump` | stump | `t` | structure | yes | wood/decay; rots after 600 ticks |
| `sprout` | sprout | `v` | structure | yes | plant/growing; growthTime 60 |
| `sapling` | sapling | `Y` | structure | yes | plant/growing; growthTime 240; becomes flower or tree |
| `sculpture` | sculpture | `&` | structure | no | not opaque, hardness 3, tool `chisel`, beauty 3, polishMax 3; stone/art/beauty |
| `scaffold` | scaffold | `%` | structure | yes | building/blueprint; unfinished house frame |
| `stick` | stick | `_` | item | - | light, wood/fuel; falls from trees, feeds fires, rots in ~8000 ticks *(Dec 2026)* |
| `brand` | brand | `!` | item | - | light, light 0.6, fire/warm; a burning stick taken from a fire, burns out in hand in 90 ticks *(Dec 2026)* |

Sensory data for derived elements: dirt earthy 0.4 / soft cool; log bark cool; stone rough cold; stump bark cool; sprout silky cool soft; sapling bark cool; sculpture smooth cold; scaffold timber neutral; stick bark cool; brand bark hot. Water's `touch` is wet/cold; its temperature offset is listed in section 6.3.

## 3. Time and environment

`src/Environment.luau`. One tick = one game minute; `DAY_LENGTH = 600`; clock string = `HH:MM` with `minutes = floor((tick % 600) * 1440 / 600)` (each tick is 2.4 minutes), so tick 180 is `07:12`.

### 3.1 Day phases

| `t = tick % 600` | Phase | Daylight curve |
|---|---|---|
| `0 .. 124` | night | 0.08 |
| `125 .. 174` | dawn | `0.08 + 0.92 * smooth((t - 125) / 50)` |
| `175 .. 449` | day | 1.00 |
| `450 .. 499` | dusk | `1 - 0.92 * smooth((t - 450) / 50)` |
| `500 .. 599` | night | 0.08 |

`smooth(u) = u*u*(3 - 2u)` clamped to 0..1.

- `day = floor(tick / 600) + 1`
- `seasonIndex = floor((day - 1) / 5) % 4 + 1`; seasons `spring`, `summer`, `autumn`, `winter` (5 days each). Season base temperatures *(Dec 2026, each 5 degrees milder)*: +7, +13, +3, -7.

### 3.2 Weather

| Weather | Light factor | Temp delta | `sun` factor | Sight factor | Sound factor |
|---|---|---|---|---|---|
| `sunshine` | 1.00 | +3.0 | 1.00 | 1.00 | 1.00 |
| `cloudy` | 0.78 | 0.0 | 0.35 | 0.95 | 1.00 |
| `rain` | 0.60 | -2.5 | 0.10 | 0.82 | 0.80 |
| `storm` | 0.45 | -4.0 | 0.05 | 0.68 | 0.62 |
| `snow` | 0.72 | -7.0 | 0.20 | 0.72 | 0.85 |

- Initial weather is `sunshine`, intensity 0.7, duration `weatherLeft = rng:int(140, 260)`, wind `east` strength 0.3, tick 180 (or `world.tick`), day 1, spring.
- Every tick `weatherLeft -= 1`; at 0, `changeWeather()` picks from the season's weighted table, sets `weatherIntensity = 0.4 + 0.6 * rng:float()` and `weatherLeft = rng:int(120, 320)`. A storm raises wind strength to at least 0.7. A change of kind emits a `weather` event (loud 0.2).
- Seasonal weights (`kind: weight`, *Dec 2026*: rain or snow about a quarter of the time): spring sunshine 4, cloudy 3, rain 2, storm 0.7, snow 0.3; summer sunshine 7, cloudy 2, rain 1, storm 0.8; autumn sunshine 4, cloudy 3.5, rain 2, storm 0.7, snow 0.3; winter sunshine 3, cloudy 4, rain 1, storm 0.5, snow 2.
- Every tick divisible by 7, `changeWind()`: 55% chance to rotate `windDir` by one step (+/-1 in N, NE, E, SE, S, SW, W, NW order); `windStrength += (rng:float() - 0.5) * 0.18`, clamped 0.05..1; storms force at least 0.7. Wind direction is where the wind blows *towards* (`windVector` returns the compass delta).

Derived each refresh (`Env:refresh`):

```
temperature = SEASON_TEMP[season] + 12 + phaseOffset + weather.temp * intensity - 3 * windStrength
              phaseOffset: day +5, night -4 (was -7 before Dec 2026), dawn/dusk 0
light       = clamp(daylightCurve * weather.light * (0.9 + 0.1 * intensity), 0, 1)
sun         = weather.sun * intensity
rain        = intensity  if weather is rain or storm, else 0
snow        = intensity  if weather is snow, else 0
```

Light at a cell (`Env:lightAt`): let `shade` and `emission` be the structure's `shade` and `light` (0 if none). `light = env.light * (1 - shade)`; if `emission > 0`, `light = max(light, emission * (0.75 + 0.25 * env.light))`; if `cell.snow > 0.15`, `light += 0.06 * cell.snow * env.light`; clamp 0..1. Only the apple tree shades (0.85) and only the house emits light (0.65). Firelight *(Dec 2026)*: `light = max(light, Fire.lightAt)` where the nearest fire within Chebyshev 4 gives `0.9 * strength * (1 - d/5)`.

Felt temperature (`Env:feltTemperature(wetness, sheltered, cover)`): `t = temperature`; if `wetness > 0.25`, `t -= 4 * wetness`; if sheltered `t += 3`, else `t -= 2 * windStrength * (1 - cover)`. An agent's felt temperature *(Dec 2026)* adds `Fire.heatAt` (the nearest fire: +10 x strength within Chebyshev 1, +5 x strength at 2) and `Agents.bodyHeat` (§5.1).

`Env:describe()` returns `{ tick, time, day, season, phase, weather = { kind, intensity }, wind = { dir, strength }, light, temperature, rain, snow, sunshine }` with rounding (2 decimals, temperature 1 decimal).

## 4. Simplified physics (`src/Physics.luau`)

No rigid bodies, impulses or collision solving. One pass over all cells in row-major order each tick:

1. **Moisture**: water cells are always `moisture = 1`. Other cells: `moisture += rain * 0.02 - (0.0012 + 0.0035 * sun) * (1 - 0.6 * shade)` where `shade` is the cell structure's shade (0.85 for a tree); clamp 0..1.
2. **Snow**: if `temperature < 2` and `snow > 0`: `cell.snow += snow * 0.02` (clamp 0..1). Else if `temperature > 2`: `cell.snow -= 0.0025 * (1 + sun)` (clamp 0..1).
3. **Bare soil regrows**: if terrain is `dirt`, `moisture > 0.35`, and `rng:chance(0.0015)`: terrain becomes `grass`, `trample = 0`, emit `grow`.
4. **Growth** (`sprout`, `sapling`, `flower`):
   ```
   light  = env:lightAt(world, x, y)
   rate   = 1 / max(1, def.growthTime)          -- sprout 60, sapling 240, flower 120
   factor = (0.4 + light) * (0.25 + min(1, moisture * 1.5)) * (0.5 + 0.5 * sun)
   growth += rate * factor
   ```
   At `growth >= 1`: `sprout -> sapling` (growth reset 0); `sapling -> variant` (default `flower`; `tree` saplings get at least 1 apple); a mature `flower` stays a flower with `growth = 1`.
5. **Trees**: if `fruit < 3` and `rng:chance(0.004)`, `fruit += 1`. If `fruit > 0`, fewer than 4 items on the cell, and `rng:chance(0.0015)`: `fruit -= 1`, drop an `apple`, emit `drop`. *(Dec 2026)* With probability `0.0004 * (0.5 + windStrength)` a `stick` falls onto open ground beside the tree. A sapling that would grow into a tree where `World:keepsGroundWhole` says no stays a flower.
6. **Stumps**: `age += 1`; at `age > 600` the stump is removed and a `decay` event is emitted.
7. **Scaffolds**: if `world.tick - blueprint.tick > 150`, the scaffold and blueprint are removed and `decay` is emitted. `blueprint.tick` is refreshed whenever someone adds a material.
8. **Seed shed**: a mature flower with room for items sheds a `seed` into its own cell with probability `0.0015 + 0.004 * windStrength` per tick.
9. **Water edges** (water cells only):
   - Spread: with probability 0.0006, pick a random cardinal direction; if the neighbour is `grass` with `moisture > 0.75`, no structure, no items and no agent, and *(Dec 2026)* `World:keepsGroundWhole` (closing it would not cut the ground in two: its ground neighbours stay connected, checked by a breadth-first search), it becomes `water` with moisture 1, snow 0 and `flooded = true`.
   - A spring never dries. *(Dec 2026)* Flood water recedes: a `flooded` cell with `sun > 0.3`, no agent and ground beside it becomes grass (moisture 0.8) with probability `1/1500`.
   - Dry: if `sun > 0.5` and probability 0.00025 and at most one of the four cardinal neighbours is water, and *(Dec 2026)* ground is beside it, the cell becomes `grass` with moisture 0.8.
   - Before December 2026 lakes only grew: the meadow lost about 600 cells of ground every 30,000 ticks.
10. **Wind drift**: if the cell has items, `windStrength > 0.55`, and `rng:chance((windStrength - 0.5) * 0.05)`: the first item is moved one cell along the wind vector, provided it is `weight == "light"` (apple, seed, flower) and the target has walkable terrain, no structure, fewer than 4 items and no agent.

11. **Rot** *(Dec 2026)*: items lying in water are carried off. Elsewhere each loose `apple` rots with probability `1/1200` per tick (about two world days), each `seed` is lost with `1/2400`, each `stick` rots with `1/8000`.

RNG draws happen in this exact order, so a seed plus the same commands always produces the same world.

### 4.1 Fire (`src/Fire.luau`) *(Dec 2026)*

Burning cells are kept as a set (`world.fires`, rebuilt from `cell.fire` after a restore). Per tick, for each:

```
fire = fire - 1 - rain - snow
if fire < 60: take a stick lying in the cell, else on a cardinal neighbour: fire += 180
if fire > 240 and rng:chance(0.01): a random cardinal neighbour with a stick, not burning and able to burn,
                                    gives up the stick and starts burning (180)
if fire <= 0: the fire goes out (event `decay`, "a fire goes out"); else fire = min(600, fire)
strength = clamp(fire / 60, 0, 1)
```

- **Where**: a fire burns only on open ground (`Fire.canBurn`: ground, no structure, not water). It never spreads to
  grass or trees.
- **Lightning**: in a storm with probability `0.04 * weatherIntensity` per tick, and on a summer day in sunshine with
  `0.005 * weatherIntensity` (dry lightning): up to 200 random cells are tried for one with a stick on open ground;
  it starts burning (180) and a `weather` event "lightning strikes; something catches fire" (loud 1, range 40) is
  emitted. Over 60,000 test ticks about 1.3 fires burned at a time on average (up to 14 when a strike spreads through
  heaps of sticks).
- **Brands**: a held `brand` burns `1 + 3 * rain` per tick from `brandLeft = 90`, and is gone at 0.
- **Effects**: `Fire.heatAt` (felt temperature, §3), `Fire.lightAt` (§3), drying (§5.1), standing in a fire (§5.1),
  `Fire.crackles` (hearing, §6.2 and §16: level `0.35 * strength * (1 - dist/8)` within 7 cells).

## 5. Agents: passive simulation and comfort

`src/Agents.luau`. Actions drive deliberate behaviour; this section runs every tick for each alive agent, after physics.

### 5.1 Per-tick update

```
sheltered = the agent's own cell has a structure with shelter > 0 (house, hollow)
cover     = 1 if sheltered, 0.5 among two or more trees in the 3x3 around it, else 0      (Dec 2026)
heat      = Fire.heatAt(agent cell)                                                     (Dec 2026)
wetGain   = (rain * 0.012 + snow * 0.006) * (1 - cover)
dryRate   = 0.003 + 0.02 * cover + sun * 0.006 + (0.007 when neither raining nor snowing) + 0.004 * heat
wetness   = clamp(wetness + wetGain - dryRate, 0, 1)
exertion  = exertion * 0.95
felt      = env:feltTemperature(wetness, sheltered, cover) + heat + Agents.bodyHeat
energy    = clamp(energy - 0.02, 0, 100)
hydration = clamp(hydration - 0.035, 0, 100)
target    = clamp(sum(comfort factors), 0, 100)
comfort   = clamp(comfort + (target - comfort) * 0.08, 0, 100)
warmth    = clamp((felt + 10) / 30, 0, 1)
health   += (see below), clamped 0..100
hurt      = max(0, hurt - 0.01)
status    = see thresholds
if health <= 0 and alive: alive = false, emit "death"
```

*(24 Dec 2026)* A physical body also has `mouth` (0..1, how dry the mouth is): it rises by `Agents.MOUTH_DRIES` (1/300) a tick, and any drink sets it to 0. It has no effect on health; it is felt (the physical view's `body.mouth`) and it decides, with hydration, whether the body can drink.

Health change per tick (first matching rule):

| Condition | Delta |
|---|---|
| `comfort < 12` | -0.05 |
| else `felt < 1` and `wetness > 0.5` | -0.05 |
| else `energy <= 0` | -0.02 |
| else `comfort > 85` and `hydration > 50` and `energy > 50` | +0.02 |

A **physical body** (`profile = "physical"`, §16) follows physical conditions only *(Dec 2026)*: −0.05 when
hydration is 0; else −0.05 when felt < 1 and wetness > 0.5; else −0.02 when energy is 0; else +0.06 when
hydration > 30, energy > 30 and warmth > 0.3. Its health never falls below `Agents.PHYSICAL_FLOOR = 1`
(also through `Agents.damage`): it suffers but does not die.

Standing in a fire *(Dec 2026)*: `health -= 0.3 * strength`, `hurt += 0.2` (at most 3).

`Agents.bodyHeat` *(Dec 2026)*, degrees of warmth the body makes or finds: `4 * exertion` (a successful `walk`
adds 0.25 to `exertion`, a `run` 0.5, capped at 1), `+2.5` for each other living agent in the 3x3 around it (two at
most), `+4` within 30 ticks of a successful `rest` or `sleep` while sheltered.

Status: `health <= 25` -> `failing`; else `comfort >= 85` -> `rested`; `>= 65` -> `comfortable`; `>= 45` -> `uneasy`; `>= 25` -> `distressed`; otherwise `miserable`.

`Agents.damage(world, agent, amount, cause)` subtracts health, adds 1 to `hurt`, emits `damage`, and can kill. No action currently calls it directly; it is available to custom rules and tests.

### 5.2 Comfort factors

Each factor is `{ id, label, delta, severity }`; the comfort target is the clamped sum.

| Id | Label | Delta | Severity | Condition |
|---|---|---|---|---|
| `base` | alive and standing | +55 | 0 | always |
| `shelter` | sheltered indoors | +20 | 0 | standing on a cell with shelter > 0 |
| `shade` | shade from the sun | `+5 * shade` | 0 | `shade` = max structure shade in the 3x3 around the agent (tree 0.85) |
| `freezing` | freezing cold | -22 | 3 | felt temperature < 2 |
| `cold` | cold air | -10 | 2 | felt < 10 (and >= 2) |
| `heat` | stifling heat | -8 | 2 | felt > 30 |
| `wet` | soaked through | `-14 * wetness` | 2 | wetness > 0.2 |
| `hungry` | very hungry | -12 | 2 | energy < 25 |
| `peckish` | peckish | -4 | 1 | energy < 50 (and >= 25) |
| `thirsty` | parched | -12 | 2 | hydration < 25 |
| `dry` | dry throat | -3 | 1 | hydration < 50 (and >= 25) |
| `dark` | fear of the dark | -10 | 2 | local light < 0.18 and not sheltered |
| `hurt` | a fresh wound | -8 | 3 | hurt > 0 |
| `beauty` | something beautiful nearby | `+3 * min(beauty, 3) / 3` | 0 | beauty = best `def.beauty + cell.polish` in the 3x3 around the agent (flower 1, tree 2, house/sculpture 3) |
| `noise` | a startling shout | -5 | 1 | another agent emitted a `speak` event with `volume >= 0.8` within Chebyshev distance 3 in the last 2 ticks |

### 5.3 Built-in roaming autopilot (generated NPCs)

NPCs created by `Worldgen.spawnAgents` have `wander = true`; agents that join over HTTP have `wander = false` and never move unless commanded. After `Agents.passive`, `World:step` calls `Actions.roam(world, agent)` for each alive agent with `wander` set. The autopilot is deterministic (it draws from the world RNG) and acts through `Actions.run`, so its actions cost energy, trample grass, emit events and count in `agent.actions` exactly like external commands.

- `agent.roamIn` counts down by one per tick; the NPC acts when it is 1 or less. After each autonomous action it is reset to `rng:int(6, 16)`, so an NPC acts roughly every 6-16 ticks. Generated NPCs start with `roamIn = rng:int(2, 12)`.
- Choice order on each autonomous action:
  1. `energy < 40`: `sleep` when it is night or the NPC is sheltered, otherwise `rest`.
  2. `hydration < 55`: if a cardinal neighbour is water, `drink` toward it; else when `hydration < 48`, walk one step along the shortest passable path (breadth-first, up to 18 steps, 8-way, blocked by water, non-walkable structures and other agents) toward a cell next to fresh water.
  3. Night (`env.phase == "night"`): 50% chance to `sleep`.
  4. Otherwise roll `r = rng:float()`: `walk` to a random passable neighbouring cell for `r < 0.58`; `run` that way for `0.58 <= r < 0.72`; `rest` for `r < 0.86`; `stay` (half the time facing a random direction) for `r < 0.94`; otherwise `turn` to a random direction. When no neighbour is passable, the walk/run options fall through to `rest`.
- `Actions.roam` returns the action result (with `result.action`) when it acted, or `nil` while waiting and for non-roaming agents. It is not callable as an agent action and is not listed in `Actions.catalog()` or `Actions.available()`.

## 6. Senses (`src/Senses.luau`)

`World:perceive(agent, opts)` returns `{ sight, hearing, touch, taste, comfort, discomfort, events }` and sets `agent.lastSenseTick = world.tick`. Because `lastSenseTick` is part of the snapshot, perceiving changes the state hash. `events` is the event log slice strictly newer than the previous `lastSenseTick` (default `tick - 10`), capped at 25 entries.

### 6.1 Sight

- **Weather factor**: `Env.WEATHER_SIGHT[weather]` (1.0 sunshine, 0.95 cloudy, 0.82 rain, 0.68 storm, 0.72 snow).
- **Effective light**: `localLight = env:lightAt(agent cell)`; `effectiveLight = max(env.light, localLight * 0.8)`.
- **Radius**: `clamp(floor(1.5 + 7.5 * effectiveLight * weatherFactor), 1, cap)`, `cap = opts.radius or 12`.
  - Typical values: full daylight radius 8-9 (sunshine), down to ~6 in a storm; at night outside radius 2 in sunshine/cloudy, 1 in rain/storm/snow; inside a lit house at night radius 4 in sunshine, 3 in rain. The house lamp raises local light to about 0.5.
- **Window**: square `x in [ax - r, ax + r]`, `y in [ay - r, ay + r]`, rows top (north) to bottom (south).
- **Line of sight**: Bresenham line from the agent's cell to the target cell; the endpoints are ignored; any intermediate cell whose structure is opaque (`rock`, `tree`) blocks the view.
- **Cell visibility**: `dist <= radius + 0.35`, line of sight clear, and (`lightAt(target) >= 0.09` or `dist <= 1.5`). Invisible cells are spaces in the ASCII row and absent from `cells`. The agent's own cell is always `@`.
- **Glyph precedence**: terrain glyph -> structure glyph -> last item on the ground -> `@` for an agent. Item-only cells keep the terrain's background color.
- **Per-cell entry**: `x`, `y`, `d` (Euclidean distance, 1 decimal), `terrain`, `light`, optional `structure`, `growth` (for unfinished non-tree structures; flower growth is 1 when mature), `apples` (trees), `items` (array), `snow` (when > 0.05), `fire` (strength 0..1 when burning, *Dec 2026*), `agents` (names on that cell).
- **Return**: `{ radius, light = env.light, bounds = {x1,y1,x2,y2}, ascii, cells, agents }` where `agents` lists *other* visible agents as `{ id, name, x, y, dir, d }`.

### 6.2 Hearing

Considers events with `ev.tick > world.tick - 2` (the current and previous tick), `ev.loud > 0`, not emitted by the listener.

```
dx, dy     = ev.x - agent.x, ev.y - agent.y
dist       = sqrt(dx*dx + dy*dy)
baseRange  = ev.range or (2 + 10 * loud)
windFactor = clamp(1 + 0.45 * dot * windStrength, 0.55, 1.6)
             dot = ((-dx)*wdx + (-dy)*wdy) / (dist * |windVector|)   -- sound travelling with the wind is positive
range      = baseRange * windFactor * WEATHER_SOUND[weather]
audible    if dist <= range * 1.7
clear      if dist <= range, otherwise faint
```

- A faint sound has its `text` replaced by `"indistinct speech"` (text hidden). Entries: `{ tick, kind, from, dir, dist, clarity, text?, voice? }`. `dir` is the compass direction from listener to source.
- `voice` for `speak`: `shout` when event volume >= 0.8, `whisper` when <= 0.4, else `talk`.
- Speech ranges: `whisper` loud 0.35 range 2; `talk` loud 0.55 range 6; `shout` loud 0.9 range 12. With no wind and clear weather a whisper is clear within 2 cells and faint out to 3.4; a shout is clear within 12 and faint out to 20.4.
- Ambient sounds are appended when applicable: `weather` rain patter (`rain > 0.15`), `weather` snow muffling (`snow > 0.15`), `weather` wind rustling (`windStrength > 0.45`, with `dir = windDir`), `nature` insects humming (sunshine during day), and *(Dec 2026)* `fire` "a fire crackles" for each fire within 7 cells (`dir`, `dist`; clear within 3, faint beyond).
- Return: `{ sounds = { ... } }`.

### 6.3 Touch

Inspects five cells in order: `here`, `north`, `east`, `south`, `west`. Each entry: `where, x, y, terrain, texture, soft` (terrain), optional `structure, structureTexture, sharp`, optional `items = { { item, texture, sharp } }`, `snow` (when > 0.1), and `temperature = round(env.temperature + offset, 1)`.

Offsets: terrain water -5, grass/dirt 0; structure house +5, hollow +2, rock -2, tree -1, sculpture -2; snow `-8 * cell.snow` when `snow > 0.1`; a burning cell `+40 * strength` and `fire = true` *(Dec 2026)*.

`hands` lists each held item: `{ item, texture, temperature, sharp, soft }`.

### 6.4 Taste

Returns `agent.lastMeal` (`{ item, flavor, intensity, tick, effect? }`) or `{ note = "nothing recent; your mouth is dry" }`. Meals come from `eat` (apple: sweet, 0.9, "sweet and filling"; seed: earthy, 0.3, "gritty and earthy") and `drink` (water: fresh, 0.5, "cool and clean").

### 6.5 Comfort and discomfort

`comfort` returns `{ value = round(agent.comfort,1), target = round(clamped factor sum,1), status = agent.status, factors }`. `discomfort` returns `{ sources }` containing the negative-delta factors sorted by severity descending, then delta ascending (most negative first).

## 7. Actions (`src/Actions.luau`)

Requests use `POST /input` with `{"type": name, "data": { ... }}`. Names and aliases are case-insensitive. `data` accepts aliases in parentheses below.

**Direction parameters**: `dir` (`direction`, `value`, `to`) accepts `north`(`n`,`up`), `northeast`(`ne`), `east`(`e`,`right`), `southeast`(`se`), `south`(`s`,`down`), `southwest`(`sw`), `west`(`w`,`left`), `northwest`(`nw`). Target cell for cell-addressed actions is `x, y` if both given, else the adjacent cell in `dir`, else the agent's own cell, unless stated otherwise.

**Physical effort** *(Dec 2026)*: an agent with `profile = "physical"` pays `Actions.PHYSICAL_EFFORT = 0.1` of every energy cost (a step 0.1, a run 0.2): it acts every few ticks, not once every few minutes.

**Energy**: an action that spends energy fails with a "too tired" message when `energy < cost` and does not mutate the world. `stay`, `turn`, `look`, `listen`, `feel`, `take`, `drop`, `rest`, `sleep`, `give` do not check or deduct energy. `walk` costs 1; `run` costs 2 whether it covers one or two cells (checked before moving). The catalog `cost` values shown in `API.md` are: `take` 0.5 and `give` 1 nominal, but no deduction happens; `use` is listed as 2.5, while bare-hand use actually costs 0.5.

**Tool wear**: each successful tool application decrements `agent.toolWear[tool]` (starts at the tool's `uses`: axe 20, chisel 15, knife 12). At 0 the tool is removed from the hand, a `break` event (loud 0.5) is emitted, and the wear entry is cleared so a fresh tool starts whole. Failed attempts (wrong target) do not wear the tool. Wear is keyed by agent and item id.

**Event loudness** (used by hearing): move 0.25 when walking and 0.6 when running, trample 0.2, take 0.15-0.2, drop 0.1, chop 0.6-0.9, carve 0.4-0.7, cut 0.3, shake 0.35, pick 0.15, plant 0.15, eat 0.1-0.15, drink 0.15, rest/sleep 0.05, give 0.2, build 0.85 (completion event `house` 1.0), lift 0.55 (move event 0.8), speech as above, break 0.5, death 0.6, damage 0.4. `stay` and `turn` emit no event.

### 7.1 Action reference

| Action | Energy | Parameters | Effect |
|---|---|---|---|
| `walk` (`move`, `go`, `step`) | 1 | `dir` | Movement, steady pace. Sets facing, then steps one cell. Fails at the edge, into non-walkable terrain, into a non-walkable structure or into another agent. Stepping onto grass adds 0.34 `trample`; at >= 1 the grass becomes `dirt` (`trample` reset). Emits `move` with loud 0.25 and `data = { mode = "walk", dir }`. Returns `{ x, y, dir, mode = "walk", steps = 1 }`. |
| `run` (`sprint`, `dash`, `rush`, `jog`) | 2 | `dir` | Movement, fast. Sets facing, then runs up to two cells in a straight line in one action. The first cell must be passable (edge, non-walkable terrain, non-walkable structure or another agent -> fail with the same messages as `walk`, no energy spent, no movement). Energy 2 is spent, then the first cell is entered; the second cell is entered too if it is passable, otherwise the run stops after one cell with a success message saying the way beyond is blocked. Running onto grass adds 0.5 `trample` per cell. Emits one `move` event with loud 0.6 and `data = { mode = "run", dir, steps }`. Returns `{ x, y, dir, mode = "run", steps = 1 or 2 }`. |
| `stay` (`wait`, `idle`, `noop`, `hold`, `still`, `stand`) | 0 | optional `dir` | Staying put: no movement, no energy, no event. With `dir`, also sets facing. Returns `{ x, y, stayed = true, facing }`. |
| `turn` (`face`) | 0 | `dir` | Sets facing without moving (a one-field alternative to `stay` with `dir`). |
| `look` (`see`, `observe`, `lookaround`) | 0 | optional `dir` (also turns) | Returns `data.sight` from `Senses.sight`. |
| `listen` (`hear`) | 0 | - | Returns `data.hearing`. |
| `feel` (`touch`) | 0 | - | Returns `data.touch`. |
| `take` (`pickup`, `grab`, `pick`) | 0 | `dir`/`x,y`, optional `item` (`what`) | *(Dec 2026)* From a burning cell with at least 30 fuel (and `item` absent or `brand`): a `brand` into the hand, the fire loses 30, `brandLeft = 90`. Otherwise: (1) if `item` given, move a matching ground item to hand; (2) else take the first ground item; (3) else if the cell is a tree with apples, take one apple (decrements `fruit`); (4) else if the structure has the `item` layer (flower), uproot it into the hand. Fails if hands are full (2) or nothing matches. |
| `drop` (`put`, `place`) | 0 | optional `item`, target cell | Moves a held item (named or first) to the target cell's ground list; fails if the cell already holds 4 items. *(Dec 2026)* A `brand` is laid on the cell in `dir` (default: the facing direction); if no agent stands there and it can burn, a fire starts (40 fuel); else it fails ("nothing can burn there"). |
| `use` (`chop`, `carve`, `cut`, `harvest`, `mine`, `hit`) | 2.5 tool / 0.5 bare hand | optional `item` (`tool`), `dir`/`x,y` | Uses the named held tool, or the first held tool if `item` is omitted, on the target cell (default own cell). Without a tool (or when no tool is held) it uses bare hands. Details in 7.2. |
| `plant` (`sow`) | 1.5 | `dir`/`x,y`, optional `item` = seed | Needs a held `seed`, target terrain `grass` or `dirt`, no structure. Removes the seed, sets structure `sprout`, growth 0, variant `tree` with 30% chance else `flower`. |
| `eat` (`consume`) | 0.5 | optional `item` (default: the first edible thing held) | *(Dec 2026)* With nothing edible held and no `item` named: an apple within reach, looked for here, then north, east, south, west, lying on the ground or hanging on a tree (`fruit -= 1`); it is eaten like a held apple but leaves no seed. Otherwise held and edible (`apple`, `seed`). Apple: energy +15, hydration +12 (`Actions.APPLE_WATER`; 5 until 22 Dec 2026), comfort +6, and a `seed` is added to the hand (or dropped on the cell if hands are full). Seed: energy +2, comfort -1. Sets `lastMeal`. *(23 Dec 2026)* An exhausted physical body can always still walk, eat and drink (energy stays at 0); it cannot run, work or build. |
| `drink` | 0.5 | optional `dir`/`x,y` | Drinks if the target cell is water; otherwise searches the four cardinal neighbours for water. Hydration +40 (max 100), comfort +2, `lastMeal` water. *(Dec 2026)* With no water in reach, a puddle in the agent's own cell or a cardinal neighbour: hydration +15, the puddle loses 0.05 moisture ("muddy but wet"). *(22 Dec 2026)* A puddle stands only in a dip: one grass or dirt cell in 25, fixed by the seed (`World:isDip`), bare of structure and fire, with `moisture >= 0.85` (`World:puddleAt`). It dries at a quarter of the soil's pace, and is seen and felt as water (`puddle: true` in the word view, water's colour in the physical view and on the live map). *(24 Dec 2026)* A physical body that has drunk its fill is refused ("you have drunk your fill"): `hydration > Agents.WATER_FULL` (90) and `mouth < Agents.MOUTH_WET` (0.25). |
| `speak` (`say`, `talk`, `tell`, `yell`, `shout`, `whisper`) | 1 | `text` (`message`, `say`, `value`), optional `volume` (`loudness`) | Text is trimmed to 280 characters. Volume defaults to `talk`; unknown values fall back to `talk`. Alias `shout`/`yell` implies `shout`, `whisper` implies `whisper` when `volume` is absent. Emits a `speak` event with `loud` and `range`; a shout also lowers comfort of every other agent within Chebyshev distance 2 by 2. |
| `give` (`hand`, `transfer`) | 0 | `to` (`agent`, `name`, `target`), optional `item` (default first hand) | Recipient must exist, not be self, be within Chebyshev distance 1, and have a free hand slot; giver must hold the item. Transfers it and emits `give`. |
| `build` (`construct`, `help`) | 7 | `dir` (defaults to facing) | Co-op house construction, see 7.3. |
| `lift` (`push`, `heave`) | 5 | `dir` (defaults to facing) | Co-op boulder lift, see 7.3. |
| `rest` (`lie`, `relax`) | 0 | - | Sheltered: energy +6, comfort +6. In shade (any structure with shade in the 3x3): +3/+3. Open ground: +1.5/+1. |
| `sleep` (`doze`, `nap`) | 0 | - | Only at night (`phase == "night"`) or when sheltered. Energy +10, comfort +8, health +0.5, hydration -0.5. |

Failed actions return `ok = false` with a human-readable `message`; HTTP status is still 200. Unknown action names return `ok = false, "unknown action '...'"`. A dead or removed agent gets HTTP 409 from `/input`.

### 7.2 `use` in detail

Target: `x, y` if given, else the adjacent cell in `dir`, else own cell. If no structure is present and a knife is held (or named) and the terrain is grass, the grass is cut to `dirt` (cost 2.5, wear applies). Otherwise a structure is required.

**With a tool:**

| Tool | Target structure | Result |
|---|---|---|
| `axe` | tree | `work += 1` (needs 2). On completion: tree -> `stump`, `work/growth/fruit = 0`, a `log` is dropped on the cell, event `chop` loud 0.8. Partial hits emit loud 0.8. |
| `axe` | house | `work += 1` (needs 4). On completion: house removed, a `log` and a `stone` are dropped, event loud 0.9. |
| `axe` | stump | Stump removed, a `log` dropped, event loud 0.6. |
| `axe` | rock / sculpture | Refused (wrong tool) with no wear; rock suggests a chisel, sculpture says a chisel is needed. |
| `chisel` | rock | `work += 1` (needs 3). On completion: rock -> `sculpture`, `work/polish = 0`, `growth = 1`, a `stone` block is dropped, event `carve` loud 0.7. |
| `chisel` | sculpture | If `polish < 3`: `polish += 1`, event loud 0.4. At 3: refused ("already as fine as a chisel can make it") with no wear. |
| `knife` | flower | Flower removed (`growth = 0`), a `seed` is added to the hand or dropped on the cell, event `cut` loud 0.3. |
| any other | any structure | Refused ("not the right tool" / "too small"). |

Every successful tool application consumes one use (see above), even when the hit is only partial progress.

**Bare hands (no tool held or named):**

- tree with apples: `fruit -= 1`, an `apple` is added to the hand, else dropped on the cell. No apples: success message, nothing happens.
- flower: picked into the hand as an `item` (structure removed, `growth = 0`); fails if hands are full.
- rock: refused, pointing to `lift`.
- house, sculpture, stump: `comfort += 1`.
- scaffold: refused with a hint to `build`.
- anything else: "nothing within reach".

### 7.3 Multiplayer rules

**`build` — house construction**

1. Target cell: adjacent in `dir` (or facing). Must be level ground (`grass` or `dirt`), have no structure except an existing `scaffold`, and no agent standing on it.
2. The builder must hold a `log` or a `stone` block (the first of those in hand order is used).
3. If a scaffold blueprint already exists and already lists this agent as a helper, the action fails without spending energy ("another agent must add the other material").
4. Energy 7 is spent. The first material creates the frame: `structure = "scaffold"`, `blueprint = { progress = 0, helpers = {}, wood = 0, stone = 0, tick = world.tick }`, `growth = 0`.
5. The agent is added to `helpers`, the material is removed from the hand, `wood` or `stone` is incremented, `progress += 1`, and `blueprint.tick = world.tick` (restarts the 150-tick decay timer). Event `build` loud 0.85.
6. Completion requires **two distinct agents** (`helpers >= 2`) and **both materials** (`wood >= 1` and `stone >= 1`). One agent cannot add twice (step 3), so the two materials must come from two different agents. On completion: `structure = "house"`, blueprint cleared, `work = 0`, `growth = 1`; event `house` loud 1. Any order of log/stone works: the first agent's material waits in the frame until a different agent adds the other kind.
7. An unfinished scaffold collapses after 150 ticks without a contribution (physics step 7).

**`lift` — moving a boulder**

1. Target cell: adjacent in `dir` (or facing) and must contain a `rock`. Energy 5 is spent.
2. The claim for that boulder (`coop.lift["x,y"]`) is created if missing or stale (`world.tick - claim.tick > 5`), storing `helpers = { [agentId] = true }`, `tick`, and the push direction `dx, dy`. The first agent gets "a second agent must lift with you within a few ticks"; event `lift` loud 0.55.
3. A second call on the same boulder within 5 ticks by a *different* agent who is adjacent (Chebyshev <= 1) to the boulder joins the claim. The same agent calling again is refused (energy was already spent for that call). Each call refreshes `claim.tick`, so two helpers can keep a claim alive by alternating, but a single helper alone never completes it.
4. With two helpers: the boulder moves one cell in the stored direction `(dx, dy)` if that cell exists, has walkable terrain, no structure and no agent; it keeps `work` and `growth`, and the source cell is cleared. The claim is removed and event `lift` loud 0.8 is emitted at the new cell. If the destination is blocked, the claim is cleared and the action fails ("no room to move it").
5. Because the direction is taken from the first claim's push, both agents normally stand on the same side and heave the rock away from themselves.

**`give`** transfers an item between adjacent agents (see table).

**`speak`** broadcasts through the event log; hearing rules in 6.2 decide who hears it clearly, faintly or not at all.

### 7.4 Available actions list

Every observation includes `actions`, a list of at most 96 concrete suggestions generated from the current state: `stay`, `look`, `listen`, `feel`; for each of the 8 neighbouring directions: `use` with each held applicable tool, bare-hand `use` hints on structures, `lift` on a rock, `build` on a scaffold, `take` for each ground item, `plant` when holding a seed and the cell is empty grass/dirt, `use` knife on grass when holding a knife, `drink` next to water, `give` when another agent stands there; for the agent's own cell: take, tool/bare-hand use, plant, knife grass; for each held item: `eat` if edible, `drop`, and `build` for log/stone; then for each reachable neighbouring direction: `walk`, `run` and `turn`; finally `rest`, `sleep` (night or sheltered) and `speak`. Each entry has `action`, `cost`, `hint`, and parameters where relevant (`dir`, `item`, `to`, `multiplayer`, `params`).

## 8. World generation (`src/Worldgen.luau`)

Deterministic; all randomness comes from the world RNG after it is seeded with `seed`. Value-noise helpers permute 1..256 with the RNG; `fbm` combines three octaves (0.6, 0.3, 0.1).

| Scenario | Terrain | Structures | Clearing / houses / items |
|---|---|---|---|
| `meadow` (default) | fbm-style noise `n`; `n < 0.42` water (moisture 1), `n < 0.45` dirt (moisture 0.7), else grass | On grass: forest noise > 0.62 with 22% chance -> tree (growth 1, fruit 1..3); else rock noise > 0.74 with 10% chance -> rock; else 2.5% chance -> flower | Clear radius 6 around centre; house at `(cx+4, cy-4)`; item scatter around centre |
| `island` | Distance `d = dist / (0.46 * min(w,h))`; `d > 1` water, `d > 0.94` dirt (moisture 0.8) | On grass: `d > 0.25` with 10% tree (fruit 0..2); else 3% flower; else 1% rock | Clear radius 5; house at `(cx-4, cy+3)`; item scatter |
| `village` | All grass; dirt cross roads where `abs(x-cx) <= 1` or `abs(y-cy) <= 1` (moisture 0.45) | 3 houses at `(cx-8, cy-8)`, `(cx+8, cy-8)`, `(cx-8, cy+8)`; 4x4 grid of apple trees from `(cx+6, cy+6)` step 3 (fruit 2); 5% flowers within 10 of centre | Clear radius 2 around centre; item scatter |
| `arena` | All grass (cleared) | Rock ring where `19 < d <= 20.5`; inside `d <= 19`: 0.8% tree (fruit 2), else 2% flower | Clear radius 4; item scatter; no house |

After a scenario is built *(Dec 2026)*: `Worldgen.connect` joins every patch of ground (4-connected) to the largest
one along the cheapest way (a 0-1 search: crossing ground costs 0, opening a cell 1): water becomes `dirt` (a ford,
moisture 0.9), a blocking structure is removed. It also runs when a saved world is resumed. Then, in the meadow,
`Worldgen.springsAndHollows(world, 60, 60)` places 60 springs (30 until 19 Dec 2026) and 60 hollows one at a time, each on open grass *(23 Dec 2026)* Then `Worldgen.orchard(world)`: wherever the nearest fruit tree is more than `TREE_REACH` (8) steps away, one more is planted, the farthest spot first (only on open grass outside the clearing, so a few cells stay up to 11 away); also when a saved meadow is resumed.
outside the spawn clearing where the walking distance to existing water (or shelter) is greatest; a spring only
where `keepsGroundWhole` allows. Water is then a median 6 steps from any ground cell (90% within 12), shelter 7
(90% within 12); before, water was a median 14 steps away (up to 60) and the house was the only shelter.

`clearArea(world, cx, cy, r)` resets every cell in the square to grass with no structure/items and default state (moisture 0.5). `scatterItems` places starting supplies relative to centre: axe `(+2, 0)`, chisel `(-2, 0)`, knife `(0, +2)`, seeds `(+3, +2)`, `(-3, +2)`, `(+3, -2)`, apples `(+2, +3)`, `(-2, +3)`; placements fail silently on water, occupied structure or full item list.

NPC agents: `Worldgen.NAMES = { Ada, Bram, Cleo, Dane, Eli, Fay, Gus, Hana }`. `agents = N` (default 3, 0 for none; the names cycle if N > 8) spawns them on free cells within radius 6 of centre, facing successive compass directions. Each generated NPC has `wander = true` and an initial `roamIn` of 2-12 ticks, so it roams on its own with the built-in autopilot (§5.3): walking, running, resting, drinking from the lake and sleeping at night. Agents that join later over `/join` do not wander; an external simulation drives them, or they stay put as company, witnesses and co-op partners. The `roamIn` draws happen after the terrain is generated, so they do not change the generated map.

## 9. Protocol (`src/Server.luau`)

Requests are plain tables `{ method, path, query, headers, body }` -> `{ status, headers, body }`. Methods are case-insensitive; paths are case-sensitive and a trailing slash is ignored. JSON responses use `Content-Type: application/json; charset=utf-8` and `Cache-Control: no-store`; errors are `{ ok = false, error = "..." }` with status 400/401/403/404/405/409/500. Unknown paths return 404; wrong methods return 405.

### 9.1 Public and agent endpoints

| Route | Auth | Notes |
|---|---|---|
| `GET /` | - | Content negotiation: when the `Accept` header contains `text/html` the self-contained live web map is returned (same body as `GET /live`); otherwise the JSON endpoint index with `name, format, tick, agents, docs, live = "/live", endpoints` (8 entries) |
| `GET /live` | - | Self-contained live web map HTML (`text/html; charset=utf-8`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`). Any method other than GET -> 405. The page contains no world state. |
| `GET /health`, `GET /status` | - | `{ ok, name, format, tick, paused, tickInterval, agents, scenario, size = {w,h} }` |
| `GET /api.md` | - | Markdown manual generated live (`text/markdown; charset=utf-8`) |
| `POST /join` | - | Body optional JSON `{ name, x?, y?, facing? }`; `name` also from `?name=` or `?agent=`. Names are trimmed and stripped of control characters, 1..24 chars, else 400. Population at `maxAgents` -> 403. Optional `x,y` are body fields (body.x/y; `facing` also from query). Returns `{ ok, session, agent_id, name, x, y, tick, message }`. Sessions are `"s" .. 16 hex digits` drawn from the world RNG (retried on collision), stored in `world.sessions[token] = agentId`. |
| `GET /observe` (or `POST`) | session | `Api.observation(world, agent)`; 401 when the session is missing or unknown |
| `POST /input` | session | Body parsing: empty -> `{}`; if the trimmed text does not start with `{` or `[` it is treated as `{"type": "<text>"}` (bare action word); otherwise JSON object decoding. Action = `body.type` or `body.action` or `body.command`. Data = `body.data` or `body.args`, else all top-level fields except the action keys; non-table data becomes `{ value = data }`. A dead agent -> 409. Response is always 200 when the agent is alive: `{ ok, message, action, cost, tick, data?, ...extra result fields, observation }`. `message` defaults to `"done"` / `"that did not work"`. |
| `POST /leave` | session | Drops held items on the agent's cell (overflow to neighbours), removes the agent and its session; `{ ok, message, tick }` |

Session tokens are accepted as `X-Session: <token>`, `Authorization: Bearer <token>`, or `?session=<token>` and are looked up in `world.sessions`; operator routes are authenticated separately.

### 9.2 Operator endpoints

Authentication: `X-Operator: <token>`, `X-Session: <token>`, `Authorization: Bearer <token>`, `?operator=<token>` or `?token=<token>`; exact string match; an empty configured token never authorizes. All operator routes return 401 without it.

| Route | Method | Input | Output / behaviour |
|---|---|---|---|
| `/state` | GET | - | `{ ok, format, tick, paused, tickInterval, world = {name, scenario, width, height, seed}, time, statistics = {tick, agents, alive, terrain, structures, items}, agents = [summary strings], sessions, hash }` |
| `/snapshot` | GET | - | Full snapshot JSON |
| `/live/data` | GET | - | Live map payload built by `Web.data(world, { paused, tickInterval, maxAgents })` - see 9.4. Any method other than GET -> 405. |
| `/events` | GET | `since` (int, default -1), `limit` (1..400, default 50), `kinds` (comma-separated) | `{ ok, tick, count, events }` (events with `ev.tick > since`, last `limit` entries) |
| `/render` | GET | `color` or `mode`: `true` (24-bit ANSI default), `256`, `none`; `width` 4..100 (default 60); `height` or `rows` 4..100 (default 20); `dim` 0/1 (default 1); `legend` bool (default true); `agents` 0..32 (default 4; `0`/`false` hides the agent list); `perline` 1..12 (default 6, legend entries per line); `x`, `y` centre; `agent` name or id (404 if unknown) centres the view | `text/plain` viewport: header line, grid, agent lines, legend (ANSI modes only). `color=none` delegates to the plain renderer. Bad `color` -> 400. |
| `/map.svg` | GET | `cellSize` 2..24 (default 10); `names` bool (default true); `night` bool (default true) | `image/svg+xml`: all cells with palette colors (undimmed), glyphs except `,` and `.`, snow overlay, agent circles/names, night overlay when `env.light < 0.45`, element legend |
| `/admin/tick` | POST | `{ "n": 1..2000 }` (also `ticks`) | Steps the world `n` times (clamped 1..2000) even when paused. *(22 Dec 2026)* With `"watch": true` the answer carries `key`, the observer's truth about every physical body (`Actions.key`): place, food within reach and room for it, water within reach (`water`, `puddle` or nothing) and the distance of the nearest water up to 8 cells. No inhabitant is ever shown it |
| `/admin/pause` | POST | optional `{ tickInterval }` | Sets paused = true |
| `/admin/resume` | POST | optional `{ tickInterval }` | Sets paused = false |
| `/admin/config` | POST | `{ paused?, tickInterval?, maxAgents? }` | `tickInterval` clamped 10..600000; `maxAgents` clamped 1..64 |
| `/admin/theme` | POST | `{ palette }` or `{ colors = { id = spec } }` or flat `{ id = "#hex" }` | Switches palette (resets overrides) or applies overrides; 400 on unknown palette or bad theme |
| `/admin/setcolor` | POST | `{ element (or id), color (or fg) }`; `color` may be `"#hex"`, `{fg,bg}`, `{r,g,b}` | Overrides one element; 400 on unknown element |
| `/admin/weather` | POST | `{ weather?, intensity?, windDir?, windStrength?, weatherLeft?, tick? }` | Validates weather kind (sunshine, cloudy, rain, storm, snow) and compass `windDir`; clamps intensity/windStrength 0..1, `weatherLeft >= 1`; setting `tick` also sets `env.tick`, `day` and season. Refreshes derived values. |
| `/admin/save` | POST | optional `{ path }`, defaults to server `savePath` | 400 when no path is known or the host has no fs bridge; writes JSON snapshot, returns `{ ok, path, bytes, tick, hash }` |
| `/admin/load` | POST | `{ path }` or `{ snapshot }` (or a raw snapshot object as body) | Validates `format == "clawfield/1"` and restores; replaces `server.world` (sessions, theme, co-op claims and RNG included) |
| `/admin/reset` | POST | `{ seed?, scenario?, agents?, palette?, colors?, tick? }` | New world: seed default 1 (floored), scenario default meadow, palette default meadow, start tick default 180, agents default 3 clamped 0..32, optional colors applied to theme; generates the scenario. Paused state and tickInterval are kept. |
| `/admin/kick` | POST | `{ session }` or `{ agent }` / `{ name }` | Removes all sessions of the target and the agent; 404 if unknown |
| `/admin/shutdown` | POST | - | Returns `{ ok, shutdown: true }`; the host stops the listener 50 ms later and the CLI exits |

### 9.3 HTTP host (`server.luau`)

`Host.new(config)` accepts `port` (4780), `host` (bind address `127.0.0.1`), `seed` (1), `scenario` (meadow), `agents` (3), `palette` (meadow), `colors`, `tick` (500 ms), `paused`, `operatorToken` (random `op_` + 16 hex), `savePath`, `resumePath`, `quiet`, `maxAgents` (16), `tickStart` (starting clock tick). With `resumePath` the snapshot is read, decoded and restored (`palette`/`colors` optionally re-applied on top); otherwise a new world is generated. `fs` bridge reads/writes files with Lune `fs`.

`host:start()` calls `net.serve` on the bind address and starts the ticker. Each request is routed through `pcall(api.handle, api, req)`; an exception becomes a 500 with `{ ok = false, error = "internal error" }` and is recorded in `api.lastError`. `/admin/shutdown` responses schedule `host:stop()` after 0.05 s. `Host:stop()` clears `running`, calls `handle:stop()`, and logs the tick.

**Ticker**: a loop waking every `task.wait(0.02)` measures real elapsed milliseconds with `os.clock()` (needed because a 20 ms wait on Windows actually sleeps ~31 ms). When paused the accumulator resets to 0. Otherwise `elapsed += deltaMs`; when `elapsed >= tickInterval` it steps `min(floor(elapsed / tickInterval), 25)` ticks through `pcall(api.world.step, api.world, steps)`, subtracts the consumed time, drops any backlog beyond 25 intervals, and always steps `api.world` (which `/admin/load` and `/admin/reset` may have replaced). `tickInterval` is at least 10 ms.

**CLI exit**: `main.luau serve` starts the host, then watches `host.running` and calls `process.exit(0)` 50 ms after it turns false, so a client holding an HTTP keep-alive connection cannot keep the process alive.

**Platform note**: with PowerShell's `Invoke-WebRequest`, the client process keeps its keep-alive connection open while it waits for Lune to exit; use `curl.exe` or let the command return between requests. The explicit `process.exit(0)` above makes the CLI exit regardless.

**Startup log**: after binding, the host logs the listening URL with a `(paused)` marker when paused, the operator token with the operator route list (including `/live/data`), a clickable `live map: http://<displayHost>:<port>/live?token=<operatorToken>` line, and the agent quick-start line. `displayHost` is the bind host, except `0.0.0.0`, `::` and the empty string are shown as `127.0.0.1`.

### 9.4 Live web map (`src/Web*.luau`)

The visualizer is assembled in pure Luau with no build step. `src/Web.luau` exposes:

- `Web.emoji[id]` / `Web.icon(id)` - an emoji icon for each of the 22 elements (grass, water, dirt, rock, flower, tree, house, hollow, log, stone, stump, sprout, sapling, sculpture, scaffold, apple, seed, axe, chisel, knife, stick, brand), falling back to the element's ASCII glyph. A burning cell is not an element but the map draws it as one: `fire` (🔥, glyph `f`), listed last in the legend with the number of burning cells; a brand is 🪔.
- `Web.data(world, info)` - builds the `/live/data` JSON payload without mutating the world. `info` supplies `paused`, `tickInterval`, `maxAgents`.
- `Web.script()` / `Web.page()` - the inline JavaScript (an IIFE concatenation of `WebCore`, `WebBoard`, `WebInput`, `WebDom`, `WebUi`) and the full HTML document (`HEAD` + `WebStyle` + `BODY` + script + `TAIL`).

**Payload shape (`GET /live/data`)**:

| Field | Type | Contents |
|---|---|---|
| `ok` | bool | `true` |
| `name`, `scenario`, `seed`, `width`, `height`, `tick` | - | World identity and clock |
| `paused`, `tickInterval`, `maxAgents` | - | Live server settings |
| `time` | table | `env:describe()`: clock/day/season/phase, `weather = { kind, intensity }`, `wind = { dir, strength }`, `light`, `temperature`, `rain`, `snow`, `sunshine` |
| `terrain` | string | `width * height` characters row-major: `g` grass, `w` water, `d` dirt |
| `records` | array | Only non-trivial cells: `{ i }` with 0-based cell index plus optional `s` structure, `items` array, `snow`, `growth`, `fruit`, `polish`, `work`, and `blueprint = "house"` for scaffolds with a blueprint |
| `agents` | array | Join order: `id, name, colorIndex, x, y, facing, energy, hydration, comfort, health, wetness (1/100 precision), status, alive, hands (always an array), toolWear, actions, joinedAt` |
| `events` | array | Last at most 200 events; only scalar keys from the whitelist `seq, kind, tick, x, y, text, agent, volume, loud, range, item, target, name, by, action` (missing `kind` becomes `"event"`) |
| `counts` | table | `world:statistics()` (`tick, agents, alive, terrain, structures, items`) |
| `order` | array | Element ids in registry order |
| `elements` | object | Per element id: `name, glyph, icon, layers` |
| `theme` | table | `palette`, `overrides`, `elements[id] = { fg, bg }` resolved hex colors, `agents` = 10 hex colors, `ui` = named UI hex colors |
| `palettes` | array | `Theme.paletteNames()` |

**Page behaviour**: the page polls `/live/data` every 400 ms with `X-Operator` read from `?token=` / `?operator=` (stripped from the address bar with `history.replaceState`) or `localStorage["clawfield.operatorToken"]`; 401 shows the operator-access card. A hidden `<canvas>` pair draws the board and a weather overlay (rain, snow, storm), with the board dimmed at night, lit houses and fires glowing (a fire as far as a house, more orange, flickering), speech bubbles above speakers, and agent tokens sorted so hovered and selected tokens draw last. The mode toggle switches between emoji icons and the classic ASCII glyphs (`localStorage["clawfield.iconMode"]`). The **Events** panel keeps its own history (up to 1500 events, by `seq`, cleared when a different world loads) and filters it by inhabitant (everyone, one agent, or the world: events nobody did) and by kind; filtered, it lists up to 80 entries and counts them against the history. A hold button keeps the list still while events go on being collected. Each entry names who did it. Every poll compares agent cells with the previous payload, so moves start a gliding token animation and a fading movement trail, and every token label always shows `Name (x,y)` (see §13). Controls call the regular operator endpoints (`/admin/pause`, `/admin/resume`, `/admin/tick`, `/admin/config`, `/admin/weather`, `/admin/theme`, `/admin/setcolor`). All dynamic text is escaped with `esc()`, event kinds are restricted to lowercase letters for CSS classes, and colors are validated `#rrggbb` before use. The HTML contains no `http://` or `https://` references (the favicon is an inline `data:` SVG), so it is fully offline; icons use the OS emoji font, and systems without one (e.g. minimal Debian) can install `fonts-noto-color-emoji` or use Glyphs mode.

## 10. Configuration (`world.toml`, `src/Config.luau`)

`main.luau serve` loads `world.toml` from the current directory if present. `--config FILE` selects another file (missing -> exit 1); `--no-config` skips loading. Command-line flags override file values. Errors (unparseable file, unknown element or invalid color in `[theme.colors]`, non-numeric value for a numeric field) print `clawfield: ...` and exit 1.

Supported TOML subset: comments, `[table]` and `[table.sub]` headers, `key = value`, dotted keys, basic and literal strings, integers/floats, booleans, inline tables `{ a = 1, b = "x" }`, arrays. Arrays of tables (`[[...]]`) are not supported.

Recognized keys:

| Table | Keys | Maps to |
|---|---|---|
| `[server]` | `host`, `port`, `tick_ms` (alias `tick`), `max_agents`, `quiet`, `operator_token`, `save_path`, `resume_path`, `paused` | Host config |
| `[world]` | `seed`, `scenario`, `agents`, `palette`, `paused`, `tick` (starting clock tick), `resume_path`, `save_path`, `operator_token` | World config |
| `[world.colors]`, `[theme.colors]`, `[theme.elements]` | element id -> `"#rrggbb"` or `{ fg = "#rrggbb", bg = "#rrggbb" }` | Theme overrides, merged in that order; `--color` overrides individual entries |
| `[theme]` | `palette` | Palette default (`[world].palette` wins, then `--palette`) |

Unknown keys are ignored; unknown element ids in color tables are errors. Colors accept `#rgb`, `#rrggbb`, `rrggbb`, `{ r, g, b }` (or `{ [1], [2], [3] }`), `{ hex }`, or `{ fg, bg }`.

CLI defaults when no file or flags are given: host `127.0.0.1`, port 4780, seed 1, scenario meadow, 3 agents, palette meadow, tick 500 ms, max agents 16, start tick 180, not paused, no save path, no color overrides. `demo` defaults: seed 7, out `out`, palette meadow.

## 11. Determinism and state hash

- **RNG**: xorshift32 in `src/Rng.luau`. Seed is floored, reduced modulo 2^32 (negatives wrap), 0 is replaced by `0x9E3779B9`, then the generator is warmed up with 8 `next()` calls. State is a single 32-bit integer saved in snapshots. `rng:next()` advances by x^13, x^17, x^5 shifts (left, right, left). `float = next / 2^32`; `int(lo, hi)` inclusive via modulo; `chance(p) = float < p`.
- **JSON**: `src/Json.luau` encodes object keys in sorted order, formats numbers deterministically, handles arrays, and marks JSON `null` with a unique table sentinel (`Json.null`); decoding rejects malformed input.
- **Hash**: `World:hash()` = FNV-1a 32-bit over `Json.encode(self:snapshot())`, formatted as 8 lowercase hex digits. It covers the world tick, env, grid, agents, sessions, theme, RNG state, co-op claims, events, and `lastSenseTick` (updated by observing).
- **Determinism boundaries**: with the same seed, scenario and ordered commands, the state is identical regardless of real-time ticks (since RNG consumption depends only on simulated ticks and commands). Session issuance consumes RNG draws; observing updates `lastSenseTick`; the number of auto-ticks that elapse before a request depends on wall-clock time. For reproducible replays use `--paused` with `/admin/tick` and save/load snapshots.

## 12. Snapshot format `clawfield/1`

`World:snapshot()` returns; `World.restore(snap)` validates `format == "clawfield/1"` and the presence of `width`/`height`, and raises an error otherwise (`/admin/load` turns that into 400).

| Field | Type | Contents |
|---|---|---|
| `format` | string | `"clawfield/1"` |
| `name` | string | World name (default `"clawfield"`) |
| `scenario` | string | Scenario name |
| `width`, `height` | integers | Grid size (default 100 x 100) |
| `seed` | integer | Original seed |
| `tick` | integer | World clock |
| `rng` | integer | xorshift32 state |
| `theme` | table | `{ palette, overrides = { [elementId] = { fg = "#rrggbb", bg = "#rrggbb" } } }` |
| `env` | table | `tick, day, seasonIndex, phase, light, temperature, weather, weatherIntensity, weatherLeft, windDir, windStrength, rain, snow, sun` |
| `cells` | array of `width*height` objects | Sparse cell: only non-default fields (`terrain` when not grass, `structure`, `items`, `moisture` when not 0.4, `snow`, `growth`, `variant`, `fruit`, `work`, `polish`, `trample`, `age`, `blueprint`, and *Dec 2026* `flooded`, `spring`, `fire`). Empty cell = `{}` |
| `agents` | array | `Agents.toTable`: `id, name, colorIndex, x, y, facing, energy, hydration, comfort, health, wetness, warmth, hurt, hands, handLimit, toolWear, lastMeal, lastSpeech, alive, joinedAt, actions, lastSenseTick, spawnX, spawnY, wander, roamIn` in join order |
| `sessions` | object | `{ [sessionToken] = agentId }` |
| `coop` | table | `{ lift = { ["x,y"] = { helpers = { [agentId] = true }, tick, dx, dy, x, y } } }` |
| `events` | table | `{ seq, items = [ { seq, tick, kind, x, y, agent?, loud, text?, data?, volume?, range? } ] }` |
| `nextAgentId` | integer | Counter for new agent ids |

Example (abridged):

```json
{
  "format": "clawfield/1",
  "name": "clawfield",
  "scenario": "meadow",
  "width": 100,
  "height": 100,
  "seed": 7,
  "tick": 780,
  "rng": 1234567890,
  "theme": { "palette": "meadow", "overrides": {} },
  "env": { "tick": 780, "day": 2, "seasonIndex": 1, "phase": "day", "light": 0.97, "temperature": 20.2, "...": "..." },
  "cells": [ {}, { "terrain": "water", "moisture": 1 }, { "structure": "tree", "growth": 1, "fruit": 2 }, "..." ],
  "agents": [ { "id": "a1", "name": "Ada", "x": 54, "y": 45, "hands": [], "...": "..." } ],
  "sessions": {},
  "coop": { "lift": {} },
  "events": { "seq": 123, "items": [] },
  "nextAgentId": 3
}
```

`Agents.fromTable` accepts partial tables (missing fields fall back to defaults). `Theme.fromTable` restores the palette and re-applies overrides. `Environment.fromTable` copies the env fields and reattaches the RNG. The event log is restored as saved (up to its 400-entry capacity).

## 13. Rendering and theming

`src/Theme.luau` stores RGB pairs per element (`colors[id] = { fg, bg }`), 10 agent colors and UI colors (`text, muted, good, warn, bad, rain, snow, sun, wind, night, paper`). A theme is a palette name plus explicit overrides.

**Base palette (`meadow`)** — element foreground / background: grass `#7cc24a`/`#29451f`, water `#59c7f0`/`#123c5c`, dirt `#a07a52`/`#463222`, rock `#c2c2c2`/`#3b3b3b`, tree `#3f9a55`/`#29451f`, flower `#ff74b0`/`#29451f`, apple `#e8574f`/`#29451f`, seed `#e3c97b`/`#29451f`, axe `#d7dee2`, chisel `#b9c4cb`, knife `#f2f5f7` (all tools bg `#29451f`), house `#e0a267`/`#5a3a22`, log `#b07a4d`, stone `#a8a8a8`, stump `#8f6a48`, sprout `#a5d96b`, sapling `#6fc46f`, sculpture `#e8e8e8`, scaffold `#d8b23c` (derived bg `#29451f` except log/stone/stump/sprout/sapling/sculpture/scaffold as listed). Agent colors: `#ff8a65, #64b5f6, #ba68c8, #ffd54f, #4db6ac, #f06292, #aed581, #9575cd, #ffb74d, #90a4ae`. UI: text `#e9eef2`, muted `#9aa4ad`, good `#7bd88f`, warn `#ffcc66`, bad `#ff6b6b`, rain `#5aa9e6`, snow `#ffffff`, sun `#ffd54f`, wind `#b0bec5`, night `#0b1020`, paper `#f6f1e3`.

**Palettes**: `meadow` (base), `dusk` (darker, cooled toward `#1b2a4a`), `paper` (light, low-contrast colors for paper backgrounds), `contrast` (saturated and brightened foregrounds, near-black backgrounds), `mono` (grayscale foregrounds, dark gray backgrounds). `Theme:setPalette(name)` resets colors and re-applies stored overrides. `Theme:set(id, spec)` accepts `"#rrggbb"` / `"#rgb"` / `{r,g,b}` / `{ [1..3] }` (foreground only) or `{ fg = ..., bg = ... }`; parsed colors are stored as hex overrides. `Theme:apply(tbl)` accepts `{ palette?, colors? / elements?, agents? = { colors... }, ui? }` or a flat `id -> color` map.

**3-digit hex** is expanded (`#abc` -> `#aabbcc`); invalid hex parses to magenta `#ff00ff` (callers in `Config`/`main.luau` validate before applying).

**Terminal rendering** (`src/Render.luau`): glyph precedence terrain < structure < topmost item < agent `@`; foreground is the active element's `fg`, background is the terrain/active element's `bg`; agents use the agent palette. With `dim` (default on) colors are scaled by `0.3 + 0.7 * lightAt(cell)` for the foreground and `0.45 + 0.55 * lightAt(cell)` for the background. Snow blends the background 50% * snow toward `#ebf2fa`. ANSI output uses `ESC[38;2;r;g;bm` / `ESC[48;2;r;g;bm` (truecolor) or `ESC[38;5;Nm` / `ESC[48;5;Nm` (256-color, channels quantized to 6 levels), reset `ESC[0m`. Header: `Clawfield | day D HH:MM season | weather P% | wind dir S | TC | light L | tick T`. Agent lines: `Name@(x,y) E.. W.. C.. H.. status [hands]`.

**SVG rendering**: root size `(100 * cellSize + 48) x (100 * cellSize + 48 + 170)`; dark background `ui.night`; header in `ui.text`; one `<rect>` per cell filled with the palette background (undimmed); `<text>` glyphs for everything except `,` and `.`; white snow overlay `opacity = 0.45 * snow`; agent `<circle>` radius `0.45 * cellSize` in the agent color plus `@` and name; night overlay `#0b1020` with opacity `(0.45 - light) * 0.9` when `light < 0.45`; a legend of all elements at 6 per row using `fg`/`bg` swatches.

**Live web rendering** (`WebBoard.luau`): an HTML canvas fills the map card; cells are drawn in the client camera (1x..12x, pan/zoom) using the resolved theme colors from `/live/data`, with terrain patterns (grass tufts, water ripples, dirt speckles), structure/item icons or glyphs scaled to the cell, item-count badges, snow/growth/work hints, a night dim overlay, warm lamp glows around lit houses, agent tokens (colored circles, mood smiley, facing arrow) and a separate FX canvas for rain/snow/storm particles. Palette switches and per-element color overrides arrive through the polled theme object and redraw on the next frame.

**Agent positions and movement display**: every token always carries a label `Name (x,y)` with its current cell (accent-coloured border, dark pill); labels are drawn in a second pass above all tokens and nudged up or down (with a thin leader line) when they would overlap, so all agents' positions stay readable even at the 1x fit view. On each poll the page compares agent cells with the previous payload: tokens glide from the previous drawn position to the new cell over 480 ms with an expanding pulse ring, and a colour-coded trail (line, arrowhead and drifting footstep dots) fades over 2.4 s; jumps larger than 3 cells (reset or restored snapshot) are not animated. A `requestAnimationFrame` loop runs only while a trail is active. The Inhabitants cards highlight `x N · y N` in yellow, tooltips and the cell inspector show the hovered/picked `(x, y)` and the agents standing there, and text-less events (`move`, `rest`, `sleep`, `drink`) are rendered as e.g. `Cleo moves to (52, 49)`.

## 14. Demo (`demo.luau`)

Runs when required (`lune run demo.luau` or `lune run main.luau demo`), parsing `process.args`: `--seed N` (7), `--out DIR` (`out`), `--palette NAME` (`meadow`), `--quiet`. It builds a seeded meadow, places two agents (Ada and Bram) in the central glade with two cottages so both can sleep indoors, and walks through the whole rule set in sections:

1. World generation summary and the glade layout.
2. Morning senses: sight ASCII view, comfort, taste, touch.
3. Ada takes the axe and chops a tree (2 hits) into a stump + log, then takes the log.
4. Bram takes the chisel and carves a boulder (3 hits) into a sculpture + stone block, then takes the stone.
5. Two agents `build` a house together (log + stone, two helpers).
6. Two agents `lift` a boulder together.
7. Speech and hearing in wind: whisper/talk/shout observations across the meadow.
8. Knife harvests a flower -> seed, plant -> sprout -> sapling -> flower.
9. Bare-hand apple shake -> eat -> seed -> plant -> sapling -> tree.
10. Rain at night: comfort and discomfort with and without shelter, sight inside a lit house vs outside.
11. Morning: drinking from the lake raises hydration, final summary.

It writes `out/demo.txt` (full transcript), `out/demo.svg` (colored map), `out/demo-snapshot.json` (snapshot) and `out/demo-observation.json` (Ada's final observation). Before hashing and writing it observes the agents, so the hash printed in the transcript equals the hash of the written snapshot. `--quiet` suppresses the transcript on stdout but still writes the files.

## 15. Tests

- `tests/run.luau` - 49 tests, pure Luau: registry consistency, JSON round-trip and rejection, generation of all scenarios, movement blocking and trampling, the walk/run/stay movement actions (energy costs, aliases, short runs stopping at obstacles, stay turning in place), running wearing grass faster and sounding louder, generated NPCs roaming on their own (positions change, reserves stay positive, occupancy follows), deterministic roaming, external agents staying put, the roaming autopilot's drink/sleep/timer rules, take/drop/hand limit, axe/chisel/knife transformations, planting and growth, eating, drinking, co-op build (success, refusal for a single agent, repeat helper), co-op lift, giving, sight blocking and night shrinkage, lit house sight, wind-dependent hearing, whisper ranges, shelter vs exposure comfort, touch, snapshot round-trip, same-seed determinism, color customization and persistence, observation contents, action availability, weather change over a long run, 9 in-process protocol tests (join/observe/input, join validation and cap, operator auth including `/live/data`, admin tick/pause/config/events, theme/setcolor, render/svg/docs, live map routes/auth/content negotiation, snapshot/save/load/reset, forced weather), 2 live-map tests (self-contained page with every DOM hook, compact read-only payload), config parser, starting clock tick. Run with `luau tests/run.luau` (or `lune run tests/run.luau`).
- `tests/http_smoke.luau` — live Lune test on port 47821 (or the first argument): health, api.md, `/live` HTML and self-containment, browser `/` negotiation, `/live/data` authentication and payload, auto-tick, join/observe/input with alias (Move -> walk, plus stay and run), unauthenticated rejection, operator state, pause, manual tick, save, load, session survival, theme/setcolor, render (plain and 256 color), SVG, events, resume, leave, shutdown. Removes `clawfield-smoke-save.json` at the end.
- `tests/smoke.luau` — tiny core sanity script.

## 16. The physical view (`src/Physical.luau`)

An agent joined with `profile = "physical"` (stored on the agent, kept in snapshots) is served
`Physical.observation` instead of the word observation, and `POST /input` answers it with `{ ok, tick, observation }`
only (with `"quiet": true` in the request body, just `{ ok, tick }`).

- **Acting in its own frame.** A physical agent's `dir` may be `ahead`, `ahead-right`, `right`, `behind-right`,
  `behind`, `behind-left`, `left` or `ahead-left`; `Physical.compass` turns it into the compass direction from the way
  the body faces. Compass words still work.
- **Lockstep.** A driver starts the server `--paused` and steps it with `POST /admin/tick` once per moment;
  `{"hash": false}` leaves out the state hash, which encodes the whole world (most of a tick's cost).

- **Frame.** Every position is given in the body's frame. With facing vector `(fx, fy)` normalised, a cell offset
  `(dx, dy)` becomes `f = dx*fx + dy*fy` (ahead) and `r = -dx*fy + dy*fx` (right).
- **Colours.** Fixed physical colours per element (`Physical.QUALITIES`), independent of the display theme, multiplied
  by `env:lightAt` at the cell. Bodies all share one colour (`Physical.BODY`).
- **Sight.** The same radius, light threshold and line of sight as `Senses.sight`. Per cell: `ground`, `light`, and
  as present `thing { c, h, view, way, spots }`, `loose[] { c, h }`, `body { c, h, turned }`, `snow`, and *(Dec 2026)*
`glow { c, h }` where a fire burns: a self-lit colour (not dimmed by the dark) that flickers, height `0.3 + 0.7 * strength`. A structure's
  height scales with `growth` (at least 0.2), except trees, houses and rocks.
- **Hearing.** Events of the last 2 ticks, including the agent's own (heard from `f = r = 0`). Range is as in
  `Senses.hearing`, with wind and the weather mask. `level = loud * clamp(1 - dist/(1.7*range))`. Each sound kind
  has a fixed `pitch` and `length` (`Physical.SOUNDS`). Speech: `pitch` and `grain` from the FNV-1a hash of its
  text, `length` from its length. No speaker id is given. Ambient: `rain`, `wind { level, f, r }` (where it comes
  from), `hum` (sunny daytime). Fires within 7 cells are sounds too *(Dec 2026)*: `pitch` 0.8, `length` 0.3,
  `grain` 0.6, from where they burn.
- **Touch.** Here and the four sides, plus the hands: `hard`, `rough`, `soft`, `sharp`, `wet` (ground: at least the
  cell's moisture), `temp` (air plus the element's offset, snow −8×cover, a fire +40×strength); hands also carry `mass`.
- **Taste.** The last meal's `sweet`, `earthy`, `fresh`, `intensity` and `ago`.
- **Skin.** `air`, `felt` (with a fire's heat and the body's own warmth, §5.1), `wet`, plus `rain`, `snow` and
  `wind` on the skin (times `1 − cover`), `sun` (0 when sheltered; sun times light times (1 − shade)), and `light`.
- **Body.** `energy`, `hydration`, `health`, `hurt`, `held`, `alive`, `last { ok, ago }`.
- **Health of a physical body** (`Agents.passive`, §5.1): −0.05 per tick when hydration is 0; −0.05 when felt
  temperature is below 1 and wetness above 0.5; −0.02 when energy is 0; +0.06 when hydration > 30, energy > 30 and
  warmth > 0.3. It never falls below 1. The world's comfort is still computed but is neither shown nor used for its
  health.
- **Effort.** A physical body pays a tenth of each act's energy cost (§7).
- **No words.** The test `physical: an observation names nothing` scans a full observation (trees, rocks, a house,
  loose items, speech, rain and wind present) for every element id and name, every agent name, and labels such as
  comfort, message, status and weather.
