# Clawfield

A 2D, color-customizable, 100x100-cell element world for **multiplayer AI simulations**, written in Luau. It is a board-game-style sandbox in the spirit of `nacloos/clawblox`, simplified to two dimensions with light, rule-based physics: rain wets soil, seeds grow into flowers and trees, wind blows loose apples and seeds, lightning sets fallen sticks burning, boulders only move when two agents lift together.

<img width="1722" height="1228" alt="image" src="https://github.com/user-attachments/assets/bac5e593-6ccb-4b21-9b81-d9840d3cc46f" />

Agents (LLM-driven or scripted) connect over a small HTTP API: join, observe through six senses, and act. The simulation runs on its own clock whether anyone acts or not. A built-in **live web map** shows the whole board in a browser - emoji/smiley icons on a canvas, with inspect, pan/zoom and operator controls, live agent positions and movement trails - using one self-contained HTML page with no CDN, fonts or other network assets, so it works offline on Windows and Debian Linux. Generated NPCs roam the world on their own, so the map is alive even before any external agent connects.

```
Clawfield | day 1 07:12 spring | sunshine 70% | wind east 0.30 | 20.2C | light 0.97 | tick 180
  ,,,,,,,,,HH
  ,,,,,T,,,,,#,,,,,
  ,,,,,,,,,,,,,,,,,
  ,,,,,,/,@@|,,,,,,
  ,,,,,*,,,,,,,,,,,
  ,,,,,,,,-,,,,~~,,
```

## What is in the box

| Requirement | Where it lives |
|---|---|
| 100x100 grid | `src/World.luau` (each cell: terrain, one structure, up to 4 items, moisture, snow, growth, fruit, work, polish, trample, age, blueprint, fire, spring, flooded) |
| Starting elements: rock, flower, tree, apple, seed, axe, chisel, house, water, grass, knife, and the hollow (a natural shelter) | `src/Elements.luau` (plus derived: dirt, log, stone, stump, sprout, sapling, sculpture, scaffold, stick, brand) |
| Transformable elements | `src/Actions.luau` (`use`: axe chops trees into stumps + logs, chisel carves rocks into sculptures + stone blocks, knife harvests flowers into seeds and cuts grass to soil, bare hands shake apples from trees, `plant` starts sprout -> sapling -> flower/tree) |
| Environment: darkness, light, rain, sunshine, snow, wind, fire | `src/Environment.luau`, `src/Physics.luau`, `src/Fire.luau` (day/night curve, seasons, weather, wind, shade, lamps, snow cover, lightning, fires and firelight) |
| Speech | `speak` action (`whisper` / `talk` / `shout`), heard through the hearing sense |
| Multiplayer actions | `build` (two agents, one log + one stone), `lift` (two agents brace the same boulder within 5 ticks), `give`, `speak` |
| Senses: hearing, sight, taste, touch, comfort, discomfort | `src/Senses.luau`, `src/Agents.luau` |
| Simplified physics | `src/Physics.luau` (diffusion, growth, decay, rot, wind drift, floods that recede, ground that stays one piece; no rigid bodies), `src/Fire.luau` (sticks, burning, spreading to sticks, brands) |
| Color customization | `src/Theme.luau` (5 palettes, per-element overrides, live via `/admin/theme` and `/admin/setcolor`, saved in snapshots, ANSI + SVG + live web renderers) |
| Movement and built-in NPC roaming | `walk` / `run` / `stay` / `turn` actions; generated NPCs roam on a deterministic autopilot (walk, run, rest, drink, sleep) so their positions keep changing on the live map (`src/Actions.luau`, spec §5.3) |
| Multiplayer AI simulation | `src/Server.luau` (host-agnostic protocol), `server.luau` (Lune HTTP host with auto-ticker), `main.luau` (CLI) |
| Live web visualization (offline, cross-platform) | `src/Web.luau`, `src/WebStyle.luau`, `src/WebCore.luau`, `src/WebBoard.luau`, `src/WebInput.luau`, `src/WebDom.luau`, `src/WebUi.luau`; served at `GET /live`, streams from `GET /live/data` |

The full rules, formulas and data formats are in [`docs/SPEC.md`](docs/SPEC.md). The agent-facing manual is generated from the live registries into [`API.md`](API.md) and served at `GET /api.md`.

## What else lives here

| Folder | What it holds |
|---|---|
| `Clients/elemer` | ELEMER minds that live in Clawfield as bodies: the client, how to set it up and run it |
| `Studies/leading-and-knowing` | what a feeling can do in a small mind: twelve papers, an overview in plain words, their predictions with dates, runs and results |
| `Village` | a small fast world in C in which a language comes about by itself (paper 10) a call comes to be meant (paper 11) and words get a price (paper 12), and a page to watch it |
| `Formulas` | the formal part of the twelve papers by itself: a text, one file of code, its tests |

## Quick start

Requirements: a [Luau](https://luau.org) CLI (core tests and core code) and [Lune](https://lune.run) (HTTP server, demo, CLI). No Roblox or third-party Luau packages are used.

```powershell
# 1. Core test suite (pure Luau, no network, ~1 second)
luau tests/run.luau

# 2. Live HTTP smoke test (starts a real server on port 47821 and shuts it down)
lune run tests/http_smoke.luau

# 3. Scripted two-agent demo -> out/demo.txt, out/demo.svg, out/demo-snapshot.json, out/demo-observation.json
lune run main.luau demo

# 4. Start the world server (reads ./world.toml when present; flags override it)
lune run main.luau serve

# 5. Regenerate API.md from the element and action registries
lune run main.luau api
```

`lune run server.luau [options]` is equivalent to `lune run main.luau serve [options]`.


## Running the server

```powershell
lune run main.luau serve --operator my-secret --port 4780 --seed 7 --scenario meadow --agents 3 --palette dusk --tick 500
```

On start the host prints the listening URL, the world summary and the operator token (a random token is generated if `--operator` is not given and `operator_token` is not set in `world.toml`), followed by a ready-to-open live map link:

```
[clawfield] listening on http://127.0.0.1:4780 | world clawfield (meadow) seed 1 | 100x100 tick 180 | 3 agent(s) | tick every 500ms
[clawfield] operator token: op_...  (send as X-Operator; /state /snapshot /render /map.svg /live/data /admin/*)
[clawfield] live map: http://127.0.0.1:4780/live?token=op_...
[clawfield] agents: POST /join?name=You then GET /observe and POST /input with X-Session. Docs: GET /api.md
```

Open the `live map:` URL in any modern browser (Chrome, Edge, Firefox, Safari). When bound to `0.0.0.0` or `::` the printed link uses `127.0.0.1`; replace it with the machine's hostname or IP to watch from another device on the LAN.

### CLI options

| Flag | Default | Meaning |
|---|---|---|
| `--config FILE` | `./world.toml` if present | Load settings from a TOML file |
| `--no-config` | off | Ignore `world.toml` |
| `--port N` | `4780` | TCP port |
| `--host ADDR` | `127.0.0.1` | Bind address |
| `--seed N` | `1` | World seed (worldgen + simulation RNG) |
| `--scenario NAME` | `meadow` | `meadow`, `island`, `village` or `arena` |
| `--agents N` | `3` | Generated NPC agents that roam on their own (0 for none; the 8 NPC names cycle above 8) |
| `--palette NAME` | `meadow` | `meadow`, `dusk`, `paper`, `contrast`, `mono` |
| `--color ID=#hex` | - | Foreground override for one element; repeatable |
| `--tick MS` | `500` | Real-time milliseconds per world tick (10..600000) |
| `--paused` | off | Start paused; resume with `POST /admin/resume` |
| `--operator TOKEN` | random | Operator token for `/state`, `/snapshot`, `/render`, `/map.svg`, `/events`, `/live/data`, `/admin/*` (also the `?token=` in the printed live map link) |
| `--save FILE` | - | Default path for `POST /admin/save` |
| `--resume FILE` | - | Boot from a saved snapshot (`clawfield/1`) |
| `--max-agents N` | `16` | Connection cap (NPCs + joined agents) |
| `--quiet` | off | Hide the startup banner and host logs |

Demo options: `--seed N` (default 7), `--out DIR` (default `out`), `--palette NAME` (default `meadow`), `--quiet`.

### `world.toml`

`lune run main.luau serve` reads `world.toml` from the working directory automatically (use `--config` for another path or `--no-config` to skip it). Command-line flags override file values. The file supports the TOML subset parsed by `src/Config.luau`: `[table]` headers, dotted keys, strings, numbers, booleans, inline tables and arrays.

```toml
[server]
host = "127.0.0.1"
port = 4780
tick_ms = 500
max_agents = 16
quiet = false
save_path = "out/save.json"
# operator_token = "op_..."
# resume_path = "out/save.json"
# paused = false

[world]
seed = 1
scenario = "meadow"     # meadow | island | village | arena
agents = 3              # 0 = empty world
palette = "meadow"      # meadow | dusk | paper | contrast | mono
paused = false
tick = 180              # starting clock tick (0..599; 180 = 07:12)

[theme.colors]
# water = "#59c7f0"
# tree = { fg = "#2f8f4e", bg = "#1d3a1c" }
```

## Live web map

`GET /live` serves the visualizer: one HTML document with inline CSS and JavaScript (no CDN, no web fonts, no external images), so it loads instantly and keeps working on an offline LAN. Browsers that open `GET /` with `Accept: text/html` (the normal address-bar request) are redirected transparently to the same page, while API clients asking for JSON still get the endpoint index.

| Route | Auth | What it returns |
|---|---|---|
| `GET /live` | none (the page holds no world state) | Self-contained HTML map (`text/html; charset=utf-8`, `Cache-Control: no-store`). Wrong method -> 405. |
| `GET /live/data` | operator token | Compact live snapshot the page polls about every 400 ms: terrain string, only interesting cells, agents, recent events, environment, statistics, palette list, resolved theme colors and the emoji map. |
| `GET /` | none | Live map when `Accept` contains `text/html`, otherwise the JSON endpoint index (which includes `live: "/live"`). |

**Opening it.** Follow the `live map:` link printed at startup (`/live?token=<operator token>`). The page reads the token from the URL, strips it from the address bar, and keeps it in `localStorage` (`clawfield.operatorToken`) so refreshes reconnect automatically. Opening plain `/live` without a saved token shows an operator-access card where you can paste the token. `Forget token` clears it. Because `/live/data` streams the entire world, it stays operator-protected (401 without the token); `POST /live` and `POST /live/data` answer 405.

**On the board.**

- The 100x100 grid is drawn on a `<canvas>`: terrain patterns (grass, water ripples, dirt), structures and items as emoji/smiley icons (default **Icons** mode) or as the classic ASCII glyphs (**Glyphs** mode, remembered in `localStorage` `clawfield.iconMode`), item count badges, fruit/snow/work hints.
- **Agents and their positions.** Agents are colored board-game tokens with a mood smiley and a facing arrow. Every token always carries a label with its name and live cell, e.g. `Ada (49,50)`, drawn above all tokens and nudged aside (with a leader line) if labels would overlap. The same coordinates are highlighted in yellow on the **Inhabitants** cards, shown in cell tooltips and the **Cell inspector**, and movement events in the feed read `Cleo moves to (52, 49)`. The **Events** panel can be filtered by inhabitant (or "the world", for events nobody did) and by kind, and held still with ⏸ while it keeps collecting; it keeps the last 1500 events, so one inhabitant's story can be followed. When an agent moves, its token glides from the old cell to the new one and leaves a short fading trail with an arrowhead. Hovering an agent card lifts the token above the others; clicking selects it and zooms in; a `speak` event pops a speech bubble for a few seconds.
- **NPCs roam on their own.** The generated agents (Ada, Bram, Cleo by default) are not statues: a built-in deterministic autopilot makes them walk, run, rest, drink from the lake and sleep at night through the same actions and energy rules as external agents, so they visibly spread out from the centre within the first few ticks. Agents that join over HTTP stay where they are until their own commands move them.
- Environment feedback: daylight dims the board at night while lit houses glow warm; rain, storms and snow animate as an overlay; snow cover whitens cells.
- Navigation: drag to pan, mouse wheel or `+`/`-` to zoom (1x to 12x), double-click to zoom in, `Fit` to see the whole board, or zero in on an agent from the Inhabitants list. Hover any cell for a tooltip; click a cell to open the **Cell inspector** (terrain, structure, growth/fruit/snow/work, items, agents standing there).
- Header chips show tick, in-world clock and day phase, weather and intensity, temperature, wind and light.

**Operator desk** (all buttons need a valid token, sent as `X-Operator`):

- `Pause` / `Resume` (`POST /admin/pause` / `/admin/resume`).
- `+1 tick`, `+10`, `+60` (`POST /admin/tick`) - step while paused or live.
- Speed select (`POST /admin/config` `tickInterval`: 2000, 1000, 500, 250, 125, 50, 25 ms).
- Weather select (`POST /admin/weather`: sunshine, cloudy, rain, storm, snow at full intensity).
- Palette select (`POST /admin/theme`: meadow, dusk, paper, contrast, mono).
- **Elements & colors** legend: one swatch per element (all 19); picking a color sends `POST /admin/setcolor` for that element's foreground, persists across polls and palette-compatible reloads via snapshots, and recolors the board immediately.

**Compatibility notes.**

- Works on Windows and Debian Linux with any current browser; the server itself has no extra dependencies beyond Lune, and the page needs no internet connection.
- Icons rely on the operating system's color emoji font. Windows 10/11 and most desktops ship one. On a bare Debian server/client without emoji fonts, install them once with `sudo apt install fonts-noto-color-emoji` (then refresh), or simply switch to **Glyphs** mode, which uses the same ASCII glyphs as the terminal renderer.
- Every string from the world (names, speech, event text, element names) is HTML-escaped before it reaches the DOM, event kinds are sanitized for CSS classes, and colors are validated `#rrggbb` values.

Quick manual check:

```powershell
lune run main.luau serve --port 4780 --operator my-secret
# open http://127.0.0.1:4780/live?token=my-secret
curl.exe -s -H "X-Operator: my-secret" "http://127.0.0.1:4780/live/data"
```

## Connecting an agent

Every agent gets a session token from `POST /join`, sends it in `X-Session` on every request, and works through a simple loop:

```powershell
# Join (the generated world already has Ada, Bram and Cleo in the meadow)
curl.exe -s -X POST "http://127.0.0.1:4780/join?name=Aria"
# -> {"ok":true,"session":"s1a2b3c4d...","agent_id":"a4","name":"Aria","x":...,"y":...,"tick":...}

# Observe: sight (ASCII + cell data), hearing, touch, taste, comfort, discomfort, actions, events
curl.exe -s -H "X-Session: s1a2b3c4d..." "http://127.0.0.1:4780/observe"

# Act: one action per request, response includes the result and a fresh observation
curl.exe -s -X POST -H "X-Session: s1a2b3c4d..." -H "Content-Type: application/json" ^
  -d "{\"type\":\"Walk\",\"data\":{\"dir\":\"north\"}}" "http://127.0.0.1:4780/input"

# Leave: drops held items on the cell and removes the agent
curl.exe -s -X POST -H "X-Session: s1a2b3c4d..." "http://127.0.0.1:4780/leave"
```

`GET /api.md` serves the full agent manual: observation shape, all 19 actions with parameters and costs, the 22 elements with glyphs and notes, senses and multiplayer rules. Action names and directions are case-insensitive and have aliases (`move`/`go`/`step` -> `walk`, `wait`/`idle`/`noop` -> `stay`, `sprint`/`dash` -> `run`, `chop`, `carve`, `cut`, `say`, `shout`, `whisper`, `pickup`, `construct`, ...).

### What an agent can do

- **Movement: walk / run / stay / turn** - `walk` steps one cell in any of 8 compass directions (1 energy, quiet, +0.34 trample on grass; aliases `move`, `go`, `step`); `run` covers up to two cells in a straight line in one action (2 energy, loud, +0.5 trample per cell; it stops after the first cell if the way beyond is blocked and fails without spending energy if the first cell is blocked; aliases `sprint`, `dash`, `rush`, `jog`); `stay` holds your ground without moving, optionally facing a direction with `{"dir":"east"}` (0 energy, silent; aliases `wait`, `idle`, `noop`, `hold`, `still`, `stand`); `turn` faces a direction in place. Walking or running over grass wears it into soil.
- **Look / listen / feel** - explore the board; observations list concrete `walk`, `run`, `turn` and `stay` suggestions for your surroundings.
- **Take / drop / give / eat / drink / rest / sleep** - manage two hand slots, tools with limited uses, hunger, thirst, energy and health. `eat` with nothing edible in hand bites an apple within reach (lying here or beside you, or hanging on a tree beside you); `drink` finds water beside you, or a puddle underfoot or beside you (puddles stand in dips after rain, and look like water).
- **Fire** - `take` from a burning cell gives a burning `brand` (it burns out in hand); `drop` a brand to lay it on open ground ahead (or in a given direction) and start a fire there; sticks dropped beside a fire feed it.
- **Use** - `axe` on a tree (2 hits -> stump + log), house (4 hits -> log + stone) or stump; `chisel` on a rock (3 hits -> sculpture + stone block) or sculpture (3 polish steps); `knife` on a flower (-> seed) or grass (-> soil); bare hands shake apples from a tree, pick a flower, or sit on a stump.
- **Plant** - a seed in grass or soil becomes a sprout, then a sapling, then (30% chance for seeds you plant) a flower or an apple tree.
- **Speak** - `whisper` (range 2), `talk` (range 6, `say`), `shout` (range 12, `shout`/`yell`); faint hearing reaches 1.7x range; wind carries sound downwind (up to +60% / -45%) and rain, storms and snow muffle it.
- **Co-op:** `build` (two *different* agents each add one material - one log, one stone block - to the same frame), `lift` (two different agents brace the same boulder within 5 ticks; it moves one cell), `give` (adjacent agents), `speak`.

### The physical view, for agents that learn from the senses alone

An agent can join with `profile: "physical"` instead of the default word view: it then observes quantities only.
Positions come in its own frame (ahead, right), things as colour, height and whether they block the view or the
way, sounds as direction, level, pitch, length and grain, touch as hardness, roughness, softness, sharpness,
wetness and temperature, taste as sweet, earthy and fresh, and its skin and body as numbers. No element, agent,
event or feeling is named, and the world does not judge its comfort: what is good or bad is for the agent's own
mind to make of it. A test (`physical: an observation names nothing`) scans a full observation for every element
name, agent name and label. See `src/Physical.luau` and the generated `API.md`.

For exactly repeatable runs, start the server `--paused` and let the driver step the world one tick at a time with
`POST /admin/tick` (lockstep): the same seed and the same acts then give the same world.

### Senses and comfort

- **Sight**: radius roughly 1 at night up to 10-12 in full daylight, reduced by weather, blocked by opaque structures (trees, boulders) via line of sight; a lit house raises local light so its interior stays visible at night. Each cell reports terrain, structure, growth/fruit, items, snow and other agents.
- **Hearing**: recent events (last 2 ticks) are heard if loud enough; range = `(2 + 10 * loud) * windFactor * weatherMask`, clear within range, faint (text hidden) out to 1.7x. Ambient entries report rain, snow, strong wind, sunny daytime insects.
- **Touch**: own cell + four neighbours + held items: textures, soft/sharp, temperatures offset by terrain/structure/snow.
- **Taste**: memory of the last meal or drink.
- **Fire**: a burning cell is marked in sight (`fire`, its strength), its crackle is heard within 7 cells, touch feels its heat.
- **Comfort**: 0-100 with named factors (shelter, shade, freezing/cold/heat, wet, hungry, thirsty, fear of the dark, hurt, beauty, startling shout). **Discomfort** lists negative factors sorted by severity. Health drains at very low comfort, when freezing wet, or at zero energy; it regenerates slowly when rested, fed, hydrated and comfortable.

### Living in the meadow

The meadow is meant to be livable by a body that does not plan, not only a puzzle for agents that do
(December 2026, for the ELEMER study):

- **Enough is enough.** A physical body's mouth goes dry within half a day of a drink, and one that has drunk its fill cannot drink more, as a full one cannot eat.
- **A fruit tree is in sight** from anywhere: eight steps or fewer to the nearest, but for a few spots (11 at most in the worlds checked).
- **Water and shelter are near.** Sixty springs (they never dry) and sixty hollows (natural shelters: walk in,
  out of the rain and wind) are placed where water or shelter was farthest away, so both are a few steps from
  anywhere. After rain, puddles stand in dips (one cell in 25), look like water and can be drunk from. Among two or more trees a body is half out of the
  rain and wind.
- **The climate is mild.** Rain or snow falls about a quarter of the time; winter nights are near freezing. Wet skin
  dries faster whenever it is not raining.
- **A body warms itself.** Moving warms it for a while (up to +4 degrees felt), another body beside it warms it
  (+2.5 each, two at most), resting or sleeping in a shelter warms it (+4).
- **Fire.** Sticks fall from trees in the wind and lie about (they rot in about 13 world days). Lightning in storms,
  and now and then on a hot summer day, sets a heap of sticks burning: about one fire burns somewhere at a time.
  A fire burns a stick for 180 ticks, takes the next stick lying in it or beside it, catches sticks beside it when
  strong (never grass or trees), and is damped by rain. Beside it the air feels 10 degrees warmer (5 at two cells),
  wet skin dries fast, the dark is lit for 4 cells, and it crackles; standing in it burns. Anyone can carry fire
  with a brand.
- **Fruit rots.** A fallen apple rots in about two world days and a loose seed is gone in about four, so the ground
  does not fill up.
- **The ground stays one piece.** Every cut-off patch of land is joined to the rest when a world is made or resumed
  (a ford of bare soil, a gap in a wood); spreading water and growing trees never cut the ground in two; flood water
  recedes in dry weather, from the shore. Nothing ever spills into water.
- **Physical bodies** (`profile: "physical"`) never die (health stays at 1 or more), pay a tenth of the energy for
  each act (they act every few ticks), and mend three times as fast when their needs are fair.

## Operator surface

Operator endpoints require the token, supplied as `X-Operator: <token>`, `X-Session: <token>`, `Authorization: Bearer <token>`, or `?operator=` / `?token=`.

| Method & path | Body / query | Result |
|---|---|---|
| `GET /` | - | Live map when `Accept` includes `text/html`, else public JSON index of endpoints and tick (with `live: "/live"`) |
| `GET /live` | - | Self-contained live web map (HTML) |
| `GET /live/data` | operator | Live map snapshot: terrain, non-trivial cells, agents, events, time, counts, elements, theme, palettes |
| `GET /health` (alias `/status`) | - | Tick, paused, tick interval, agent count, scenario, size |
| `GET /api.md` | - | Generated agent manual (Markdown) |
| `POST /join` | `?name=You` or `{"name":"You","x":50,"y":50,"facing":"north"}` | Issues a session |
| `GET /observe` (or `POST`) | `X-Session` | Observation |
| `POST /input` | `X-Session`; `{"type":"Walk","data":{"dir":"north"}}` (also `run`, `stay`, `turn`, ...) | Action result + fresh observation (HTTP 200 even when the action is refused: check `ok` and `message`) |
| `POST /leave` | `X-Session` | Drops items and removes the agent |
| `GET /state` | operator | World summary, agents, time, statistics, state hash |
| `GET /snapshot` | operator | Full `clawfield/1` snapshot JSON |
| `GET /events` | operator; `since`, `limit`, `kinds` | Event log slice |
| `GET /render` | operator; `color=true\|256\|none`, `width`, `height`, `x`, `y`, `agent`, `dim`, `legend`, `agents`, `perline` | Terminal viewport (ANSI or plain) |
| `GET /map.svg` | operator; `cellSize`, `names`, `night` | SVG of the 10,000 cells + legend |
| `POST /admin/tick` | `{"n": 10}` (1..2000) | Step the world manually |
| `POST /admin/pause` | optional `{"tickInterval": ms}` | Pause the auto-ticker |
| `POST /admin/resume` | optional `{"tickInterval": ms}` | Resume the auto-ticker |
| `POST /admin/config` | `{"paused":..., "tickInterval":..., "maxAgents":...}` | Update live server settings |
| `POST /admin/theme` | `{"palette":"paper"}` or `{"colors":{"water":"#3355aa"}}` | Switch palette or apply theme table |
| `POST /admin/setcolor` | `{"element":"water","color":"#3355aa"}` (or `{"fg":...,"bg":...}` via `color`) | Override one element's colors |
| `POST /admin/weather` | `{"weather":"rain","intensity":0.8,"windDir":"west","windStrength":0.7,"weatherLeft":120,"tick":300}` | Force weather, wind or clock |
| `POST /admin/save` | optional `{"path":"file.json"}` | Write snapshot to disk |
| `POST /admin/load` | `{"path":"file.json"}` or `{"snapshot":{...}}` | Replace the world from a snapshot (sessions included) |
| `POST /admin/reset` | `{"seed":1,"scenario":"meadow","agents":3,"palette":"meadow","colors":{...},"tick":180}` | Generate a fresh world |
| `POST /admin/kick` | `{"agent":"Aria"}` or `{"session":"s..."}` | Remove an agent and its sessions |
| `POST /admin/shutdown` | - | Stop the HTTP listener and exit cleanly |

Examples:

```powershell
$op = @{ "X-Operator" = "my-secret" }
curl.exe -s -H "X-Operator: my-secret" "http://127.0.0.1:4780/state"
curl.exe -s -X POST -H "X-Operator: my-secret" -H "Content-Type: application/json" -d "{\"palette\":\"paper\"}" "http://127.0.0.1:4780/admin/theme"
curl.exe -s -X POST -H "X-Operator: my-secret" -H "Content-Type: application/json" -d "{\"element\":\"water\",\"color\":\"#3355aa\"}" "http://127.0.0.1:4780/admin/setcolor"
curl.exe -s -H "X-Operator: my-secret" "http://127.0.0.1:4780/render?color=none&width=60&height=20&agent=Ada"
curl.exe -s -H "X-Operator: my-secret" -o out\map.svg "http://127.0.0.1:4780/map.svg?cellSize=10"
curl.exe -s -X POST -H "X-Operator: my-secret" -d "{}" "http://127.0.0.1:4780/admin/save"
curl.exe -s -X POST -H "X-Operator: my-secret" -d "{}" "http://127.0.0.1:4780/admin/shutdown"
```

## Colors and rendering

Colors are data, never hardcoded in the renderers. Every element has a foreground and background color; agents have a 10-color palette; UI colors cover text, muted, good, warn, bad, rain, snow, sun, wind, night and paper.

- **Palettes**: `meadow` (default), `dusk` (cool, darkened), `paper` (light, low-saturation), `contrast` (high contrast, saturated), `mono` (grayscale).
- **Overrides**: `--color water=#3355aa` at startup, `[theme.colors]` in `world.toml`, or live via `POST /admin/setcolor` / `POST /admin/theme`. Overrides sit on top of the active palette, survive palette changes, and are stored in snapshots (`theme = { palette, overrides }`).
- **Renderers**: `GET /render` (ANSI 24-bit truecolor, 256-color, or plain text; dimmed by cell light; snow tint), `GET /map.svg` (full board, agent dots and names, night overlay, legend of all 22 elements), the live web map at `GET /live` (canvas, emoji or glyph mode, live palette/color changes and weather effects), and the demo writes `out/demo.svg`.

The demo shows the board in plain text (`out/demo.txt`), writes a colored SVG (`out/demo.svg`), a complete snapshot (`out/demo-snapshot.json`) and a full observation (`out/demo-observation.json`). Its printed state hash equals the hash of the written snapshot, so runs can be compared for determinism.

## Project layout

```
world.toml              default server/world/theme configuration (read by `serve`)
main.luau               CLI: serve | demo | api | help | --version
server.luau             Lune HTTP host: sockets, auto-ticker, fs bridge, shutdown
demo.luau               scripted two-agent story (runs on require; honours process.args)
API.md                  generated agent manual (`lune run main.luau api`)
docs/SPEC.md            full specification: model, rules, formulas, protocol, formats
README.md               this file
src/
  Util.luau             directions, clamps, rounding, Bresenham, FNV-1a hash, time strings
  Rng.luau              deterministic xorshift32 stream (save/load)
  Json.luau             deterministic JSON encoder/decoder (sorted keys, null marker)
  Config.luau           pure-Luau TOML-subset parser for world.toml
  Elements.luau         registry of 22 elements (12 starting + 10 derived)
  Fire.luau             sticks, lightning, burning, firelight and warmth, brands
  Theme.luau            palettes, overrides, color math, ANSI codes
  Events.luau           bounded event log (speech, noise, growth, weather)
  Environment.luau      clock, day phases, seasons, weather, wind, light, temperature
  Agents.luau           agent state, hands, tool wear, comfort, passive tick, wander/roam fields
  Physics.luau          moisture, snow, regrowth, growth, decay, water edges, wind drift
  Senses.luau           sight, hearing, touch, taste, comfort, discomfort, perceive
  Physical.luau         the physical view: quantities only, in the body's own frame (profile "physical")
  Actions.luau          19 actions (walk, run, stay, turn, ...), aliases, availability hints, multiplayer rules, NPC roaming autopilot
  World.luau            grid, tick loop, commands, snapshot/restore, hash, statistics
  Worldgen.luau         deterministic worldgen: meadow, island, village, arena
  Render.luau           terminal viewport, plain map, SVG map, summaries
  Api.luau              observation builder + generated Markdown manual
  Server.luau           host-agnostic HTTP router and protocol (pure Luau); /live, /live/data, / negotiation
  Web.luau              live map payload builder + self-contained HTML page assembler + emoji map
  WebStyle.luau         inline CSS for the live map
  WebCore.luau          inline JS: helpers, state normalizers, theme/color utilities, polling fetch
  WebBoard.luau         inline JS: camera, canvas board, terrain/structure/item/agent drawing
  WebInput.luau         inline JS: weather effects, resize/layout, pointer and keyboard input
  WebDom.luau           inline JS: header chips, sidebar, inspector, events, legend rendering
  WebUi.luau            inline JS: operator auth, polling loop, admin controls, init
tests/
  run.luau              core + protocol + web + physical-view tests (54 tests)
  http_smoke.luau       live Lune HTTP smoke test (includes /live and /live/data)
  smoke.luau            tiny sanity script for the core modules
out/                    generated demo artifacts (safe to delete and regenerate)
```

`src/` is pure Luau with no Roblox or Lune APIs; only `main.luau`, `server.luau`, `demo.luau` and `tests/http_smoke.luau` use Lune. The browser code lives in Lua long strings inside the `Web*.luau` modules and is served as-is, so no Node or asset build step is needed at runtime.

## Testing

```powershell
luau tests\run.luau                  # 54 passed, 0 failed (core rules + movement modes + NPC roaming + in-process HTTP protocol + live web map + physical view)
lune run tests\http_smoke.luau       # real socket, auto-tick, join/act, /live, live data, admin, save/load, shutdown
lune run demo.luau --quiet           # scripted story, check exit code 0 and out/ files
```

The HTTP smoke test binds port 47821 by default; pass another port as the first argument (`lune run tests/http_smoke.luau 47830`). It removes its temporary save file when done.

## Determinism and snapshots

The world uses its own xorshift32 RNG seeded from `seed`, iterates in a fixed order and serializes JSON with sorted object keys. The same seed, scenario and sequence of actions therefore produce the same state hash (`GET /state` -> `hash`, 8 hex digits of FNV-1a over the deterministic snapshot JSON). Snapshots use the `clawfield/1` format and include the grid, RNG state, environment, theme, agents, sessions, co-op lift claims and event log; `POST /admin/load` and `--resume` restore them exactly.

One nuance: observing an agent (`GET /observe` or the observation attached to `/input`) advances that agent's `lastSenseTick`, which is part of the snapshot, so the hash after observing differs from the hash before. The demo observes before hashing and writing, so its printed hash matches `out/demo-snapshot.json`.

For the complete rules and formulas see [`docs/SPEC.md`](docs/SPEC.md).

## The papers, and how to cite

The code is archived on Zenodo: Csiki, A. (2026). *IslandAdventures: Clawfield, the village, and the studies of leading and knowing* (version 1.0.0). Zenodo. [doi:10.5281/zenodo.25724906](https://doi.org/10.5281/zenodo.25724906).

| | Paper | DOI |
| --- | --- | --- |
|  | [What a thirst can do: twelve papers in plain words](Studies/leading-and-knowing/papers/0-in-plain-words.md) | [10.5281/zenodo.25724760](https://doi.org/10.5281/zenodo.25724760) |
| 1 | [Push, lead, be known: three things a feeling can do](Studies/leading-and-knowing/papers/1-push-lead-be-known.md) | [10.5281/zenodo.25714011](https://doi.org/10.5281/zenodo.25714011) |
| 2 | [From thirst to water: how relief gives a need its direction](Studies/leading-and-knowing/papers/2-from-thirst-to-water.md) | [10.5281/zenodo.25723799](https://doi.org/10.5281/zenodo.25723799) |
| 3 | [The mouth that tells: how true must a sign be before a feeling can be read?](Studies/leading-and-knowing/papers/3-the-mouth-that-tells.md) | [10.5281/zenodo.25723895](https://doi.org/10.5281/zenodo.25723895) |
| 4 | [Made solitary by one line: what we wire into a feeling comes out as a society](Studies/leading-and-knowing/papers/4-made-solitary-by-one-line.md) | [10.5281/zenodo.25723985](https://doi.org/10.5281/zenodo.25723985) |
| 5 | [Led, not told: what a test of feeling can see](Studies/leading-and-knowing/papers/5-led-not-told.md) | [10.5281/zenodo.25724089](https://doi.org/10.5281/zenodo.25724089) |
| 6 | [What moves it? An audit for needs, and the mistakes it would have saved us](Studies/leading-and-knowing/papers/6-what-moves-it.md) | [10.5281/zenodo.25724286](https://doi.org/10.5281/zenodo.25724286) |
| 7 | [A lamp that goes out when you drink: what could stand in for a thirst that is no longer felt](Studies/leading-and-knowing/papers/7-a-lamp-that-goes-out-when-you-drink.md) | [10.5281/zenodo.25724386](https://doi.org/10.5281/zenodo.25724386) |
| 8 | [What does a thirst say? Order, news and unrest](Studies/leading-and-knowing/papers/8-what-does-a-thirst-say.md) | [10.5281/zenodo.25724458](https://doi.org/10.5281/zenodo.25724458) |
| 9 | [To call is one deed, to come is a journey: what it takes for a voice to say something](Studies/leading-and-knowing/papers/9-to-call-and-to-come.md) | [10.5281/zenodo.25724522](https://doi.org/10.5281/zenodo.25724522) |
| 10 | [A village finds its words: how much must be shared before a sound can mean something](Studies/leading-and-knowing/papers/10-a-village-finds-its-words.md) | [10.5281/zenodo.25724562](https://doi.org/10.5281/zenodo.25724562) |
| 11 | [A call that is meant: what it takes for a word to be said for somebody else](Studies/leading-and-knowing/papers/11-a-call-that-is-meant.md) | [10.5281/zenodo.25724617](https://doi.org/10.5281/zenodo.25724617) |
| 12 | [What it costs to ask: who falls silent first when words have a price](Studies/leading-and-knowing/papers/12-what-it-costs-to-ask.md) | [10.5281/zenodo.25724670](https://doi.org/10.5281/zenodo.25724670) |
|  | [The formulas: push, lead, be known, tell](Formulas/formulas.md) | [10.5281/zenodo.25724722](https://doi.org/10.5281/zenodo.25724722) |

## Licence

Copyright (c) 2026 Attila Csiki.

- **The papers** are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (full text in [`LICENSE-PAPERS.txt`](LICENSE-PAPERS.txt)): everything in `Studies/leading-and-knowing/papers`, with the figures, and `Formulas/formulas.md` and `Formulas/formulas.pdf`.
- **Everything else**, the code with its data and results, is under the MIT licence ([`LICENSE`](LICENSE)).
