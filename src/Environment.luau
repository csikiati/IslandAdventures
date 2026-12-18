--!nonstrict
-- Clawfield :: day/night, seasons, weather and wind.
--
-- One tick is one game minute. A day is 600 ticks (10 hours of daylight,
-- 7.5 hours of night) so a long simulation still sees several dawns.
-- The environment is the only source of light, rain, snow, sunshine and wind.

local Util = require("./Util")
local Elements = require("./Elements")
local Fire = require("./Fire")

local Env = {}
Env.__index = Env

Env.DAY_LENGTH = 600
Env.SEASON_DAYS = 5
Env.SEASONS = { "spring", "summer", "autumn", "winter" }

local WEATHER = {
	sunshine = { light = 1.0, temp = 3.0, sun = 1.0 },
	cloudy = { light = 0.78, temp = 0.0, sun = 0.35 },
	rain = { light = 0.6, temp = -2.5, sun = 0.1 },
	storm = { light = 0.45, temp = -4.0, sun = 0.05 },
	snow = { light = 0.72, temp = -7.0, sun = 0.2 },
}

-- (18 Dec 2026) about 5 degrees milder in every season: winter nights near freezing, not far below it
local SEASON_TEMP = { spring = 7, summer = 13, autumn = 3, winter = -7 }

local SEASON_WEATHER = {
	-- (18 Dec 2026) a kinder sky: rain or snow about a quarter of the time, not nearly half
	spring = { { "sunshine", 4 }, { "cloudy", 3 }, { "rain", 2 }, { "storm", 0.7 }, { "snow", 0.3 } },
	summer = { { "sunshine", 7 }, { "cloudy", 2 }, { "rain", 1 }, { "storm", 0.8 } },
	autumn = { { "sunshine", 4 }, { "cloudy", 3.5 }, { "rain", 2 }, { "storm", 0.7 }, { "snow", 0.3 } },
	winter = { { "sunshine", 3 }, { "cloudy", 4 }, { "rain", 1 }, { "storm", 0.5 }, { "snow", 2 } },
}

local WEATHER_SIGHT = { sunshine = 1.0, cloudy = 0.95, rain = 0.82, storm = 0.68, snow = 0.72 }
local WEATHER_SOUND = { sunshine = 1.0, cloudy = 1.0, rain = 0.8, storm = 0.62, snow = 0.85 }

Env.WEATHER = WEATHER
Env.WEATHER_SIGHT = WEATHER_SIGHT
Env.WEATHER_SOUND = WEATHER_SOUND

function Env.new(rng, opts)
	opts = opts or {}
	local self = setmetatable({}, Env)
	self.rng = rng
	self.tick = opts.tick or 180
	self.day = 1
	self.seasonIndex = 1
	self.phase = "morning"
	self.light = 0.8
	self.temperature = 14
	self.weather = "sunshine"
	self.weatherIntensity = 0.7
	self.weatherLeft = opts.weatherLeft or rng:int(140, 260)
	self.windDir = "east"
	self.windStrength = 0.3
	self.rain = 0
	self.snow = 0
	self.sun = 1
	self:refresh()
	return self
end

function Env:season()
	return Env.SEASONS[self.seasonIndex]
end

function Env:refresh()
	local t = self.tick % Env.DAY_LENGTH
	local phase, curve
	if t < 125 then
		phase = "night"
		curve = 0.08
	elseif t < 175 then
		phase = "dawn"
		curve = 0.08 + 0.92 * Util.smooth((t - 125) / 50)
	elseif t < 450 then
		phase = "day"
		curve = 1
	elseif t < 500 then
		phase = "dusk"
		curve = 1 - 0.92 * Util.smooth((t - 450) / 50)
	else
		phase = "night"
		curve = 0.08
	end
	self.phase = phase

	local w = WEATHER[self.weather] or WEATHER.sunshine
	local dayTemp
	if phase == "day" then
		dayTemp = 5
	elseif phase == "night" then
		dayTemp = -4                  -- (18 Dec 2026) milder nights (was -7)
	else
		dayTemp = 0
	end
	local chill = 3 * self.windStrength
	self.temperature = SEASON_TEMP[self:season()] + 12 + dayTemp + w.temp * self.weatherIntensity - chill
	self.light = Util.clamp(curve * w.light * (0.9 + 0.1 * self.weatherIntensity), 0, 1)
	self.sun = w.sun * self.weatherIntensity
	self.rain = (self.weather == "rain" or self.weather == "storm") and self.weatherIntensity or 0
	self.snow = (self.weather == "snow") and self.weatherIntensity or 0
end

function Env:changeWeather()
	local entries = {}
	for _, pair in ipairs(SEASON_WEATHER[self:season()]) do
		entries[#entries + 1] = { value = pair[1], weight = pair[2] }
	end
	local previous = self.weather
	self.weather = self.rng:weighted(entries)
	self.weatherIntensity = 0.4 + self.rng:float() * 0.6
	self.weatherLeft = self.rng:int(120, 320)
	if self.weather == "storm" then
		self.windStrength = math.max(self.windStrength, 0.7)
	end
	self:refresh()
	return previous ~= self.weather
end

function Env:changeWind()
	if self.rng:chance(0.55) then
		local i = 1
		for k, name in ipairs(Util.DIR_ORDER) do
			if name == self.windDir then i = k break end
		end
		i = ((i - 1 + (self.rng:chance(0.5) and 1 or -1)) % 8) + 1
		self.windDir = Util.DIR_ORDER[i]
	end
	self.windStrength = Util.clamp(self.windStrength + (self.rng:float() - 0.5) * 0.18, 0.05, 1)
	if self.weather == "storm" then self.windStrength = math.max(self.windStrength, 0.7) end
	self:refresh()
end

-- Returns true when the weather kind changed this tick.
function Env:step()
	self.tick += 1
	self.day = math.floor(self.tick / Env.DAY_LENGTH) + 1
	self.seasonIndex = (math.floor((self.day - 1) / Env.SEASON_DAYS) % #Env.SEASONS) + 1

	self.weatherLeft -= 1
	local changed = false
	if self.weatherLeft <= 0 then
		changed = self:changeWeather()
	end
	if self.tick % 7 == 0 then
		self:changeWind()
	end
	self:refresh()
	return changed
end

function Env:windVector()
	local dx, dy = Util.delta(self.windDir)
	return dx or 0, dy or 0
end

-- Light at a cell: ambient light filtered by shade plus local lamps.
function Env:lightAt(world, x, y)
	local cell = world:cell(x, y)
	if not cell then return 0 end
	local shade = 0
	local emission = 0
	if cell.structure then
		local def = Elements.get(cell.structure)
		if def then
			shade = def.shade or 0
			emission = def.light or 0
		end
	end
	local light = self.light * (1 - shade)
	if emission > 0 then
		light = math.max(light, emission * (0.75 + 0.25 * self.light))
	end
	light = math.max(light, Fire.lightAt(world, x, y))      -- firelight
	if cell.snow > 0.15 then
		light += 0.06 * cell.snow * self.light
	end
	return Util.clamp(light, 0, 1)
end

function Env:feltTemperature(wetness, sheltered, cover)
	local t = self.temperature
	if wetness > 0.25 then t -= 4 * wetness end
	if sheltered then
		t += 3
	else
		t -= 2 * self.windStrength * (1 - (cover or 0))
	end
	return t
end

function Env:describe()
	return {
		tick = self.tick,
		time = Util.timeString(self.tick, Env.DAY_LENGTH),
		day = self.day,
		season = self:season(),
		phase = self.phase,
		weather = { kind = self.weather, intensity = Util.round(self.weatherIntensity, 2) },
		wind = { dir = self.windDir, strength = Util.round(self.windStrength, 2) },
		light = Util.round(self.light, 2),
		temperature = Util.round(self.temperature, 1),
		rain = Util.round(self.rain, 2),
		snow = Util.round(self.snow, 2),
		sunshine = Util.round(self.sun, 2),
	}
end

function Env:toTable()
	return {
		tick = self.tick,
		day = self.day,
		seasonIndex = self.seasonIndex,
		phase = self.phase,
		light = self.light,
		temperature = self.temperature,
		weather = self.weather,
		weatherIntensity = self.weatherIntensity,
		weatherLeft = self.weatherLeft,
		windDir = self.windDir,
		windStrength = self.windStrength,
		rain = self.rain,
		snow = self.snow,
		sun = self.sun,
	}
end

function Env.fromTable(tbl, rng)
	tbl = tbl or {}
	local self = Env.new(rng, { tick = tbl.tick or 0, weatherLeft = 1 })
	for k, v in pairs(tbl) do
		self[k] = v
	end
	self.rng = rng
	return self
end

return Env
