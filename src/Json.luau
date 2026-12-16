--!nonstrict
-- Clawfield :: dependency free JSON encoder/decoder.
-- Deterministic output (object keys are sorted) so state hashes are stable.

local Util = require("./Util")

local Json = {}

Json.null = setmetatable({}, { __tostring = function() return "null" end })
Json.Array = {}
Json.Object = {}

-- Mark a table as an array (useful for empty arrays).
function Json.array(t)
	return setmetatable(t or {}, Json.Array)
end

-- Mark a table as an object (useful for empty objects).
function Json.object(t)
	return setmetatable(t or {}, Json.Object)
end

local ESCAPES = {
	['"'] = '\\"',
	["\\"] = "\\\\",
	["/"] = "/",
	["\b"] = "\\b",
	["\f"] = "\\f",
	["\n"] = "\\n",
	["\r"] = "\\r",
	["\t"] = "\\t",
}

local function encodeString(s)
	local out = { '"' }
	for i = 1, #s do
		local b = string.byte(s, i)
		local c = string.sub(s, i, i)
		local esc = ESCAPES[c]
		if esc then
			out[#out + 1] = esc
		elseif b < 32 then
			out[#out + 1] = string.format("\\u%04x", b)
		else
			out[#out + 1] = c
		end
	end
	out[#out + 1] = '"'
	return table.concat(out)
end

local function encodeNumber(n)
	if n ~= n or n == math.huge or n == -math.huge then
		return "null"
	end
	if n == 0 then return "0" end
	if n == math.floor(n) and math.abs(n) < 1e15 then
		return string.format("%.0f", n)
	end
	-- shortest form that reads back as exactly the same number (0.03, not 0.029999999999999999),
	-- so snapshots still restore bit for bit
	for digits = 15, 16 do
		local s = string.format("%." .. digits .. "g", n)
		if tonumber(s) == n then return s end
	end
	return string.format("%.17g", n)
end

local function arrayInfo(t)
	local count = 0
	local max = 0
	for k in pairs(t) do
		if type(k) ~= "number" or k < 1 or k % 1 ~= 0 then
			return false, 0
		end
		count += 1
		if k > max then max = k end
	end
	return count == max and max > 0, max
end

function Json.encode(value)
	local buf = {}
	local depth = 0

	local function write(v)
		local tv = type(v)
		if v == nil or v == Json.null then
			buf[#buf + 1] = "null"
		elseif tv == "boolean" then
			buf[#buf + 1] = v and "true" or "false"
		elseif tv == "number" then
			buf[#buf + 1] = encodeNumber(v)
		elseif tv == "string" then
			buf[#buf + 1] = encodeString(v)
		elseif tv == "table" then
			depth += 1
			if depth > 64 then error("json: nesting too deep") end
			local mt = getmetatable(v)
			local isArr, n = arrayInfo(v)
			if mt == Json.Array then
				isArr, n = true, #v
			elseif mt == Json.Object then
				isArr = false
			end
			if isArr then
				buf[#buf + 1] = "["
				for i = 1, n do
					if i > 1 then buf[#buf + 1] = "," end
					write(v[i])
				end
				buf[#buf + 1] = "]"
			else
				buf[#buf + 1] = "{"
				local first = true
				for _, k in ipairs(Util.sortedKeys(v)) do
					if not first then buf[#buf + 1] = "," end
					first = false
					buf[#buf + 1] = encodeString(tostring(k))
					buf[#buf + 1] = ":"
					write(v[k])
				end
				buf[#buf + 1] = "}"
			end
			depth -= 1
		else
			buf[#buf + 1] = encodeString(tostring(v))
		end
	end

	write(value)
	return table.concat(buf)
end

function Json.decode(text)
	if type(text) ~= "string" then
		return nil, "json.decode expects a string"
	end
	local pos = 1
	local len = #text

	local function fail(msg)
		error({ msg = msg, pos = pos }, 0)
	end

	local function skip()
		while pos <= len do
			local c = string.sub(text, pos, pos)
			if c == " " or c == "\t" or c == "\n" or c == "\r" then
				pos += 1
			else
				break
			end
		end
	end

	local function parseString()
		pos += 1
		local buf = {}
		while true do
			if pos > len then fail("unterminated string") end
			local c = string.sub(text, pos, pos)
			if c == '"' then
				pos += 1
				break
			elseif c == "\\" then
				local e = string.sub(text, pos + 1, pos + 1)
				pos += 2
				if e == "u" then
					local cp = tonumber(string.sub(text, pos, pos + 3), 16)
					if not cp then fail("bad unicode escape") end
					pos += 4
					if cp >= 0xD800 and cp <= 0xDBFF then
						local cp2 = tonumber(string.sub(text, pos + 2, pos + 5), 16)
						if string.sub(text, pos, pos + 1) == "\\u" and cp2 and cp2 >= 0xDC00 and cp2 <= 0xDFFF then
							pos += 6
							cp = 0x10000 + (cp - 0xD800) * 1024 + (cp2 - 0xDC00)
						end
					end
					local ok, ch = pcall(utf8.char, cp)
					buf[#buf + 1] = ok and ch or "?"
				else
					local map = { b = "\b", f = "\f", n = "\n", r = "\r", t = "\t", ['"'] = '"', ["\\"] = "\\", ["/"] = "/" }
					buf[#buf + 1] = map[e] or e
				end
			else
				buf[#buf + 1] = c
				pos += 1
			end
		end
		return table.concat(buf)
	end

	local function parseNumber()
		local start = pos
		while pos <= len do
			local c = string.sub(text, pos, pos)
			if (c >= "0" and c <= "9") or c == "-" or c == "+" or c == "." or c == "e" or c == "E" then
				pos += 1
			else
				break
			end
		end
		local raw = string.sub(text, start, pos - 1)
		local n = tonumber(raw)
		if not n then fail("bad number '" .. raw .. "'") end
		return n
	end

	local parseValue

	parseValue = function(depth)
		if depth > 64 then fail("nesting too deep") end
		skip()
		local c = string.sub(text, pos, pos)
		if c == "" then fail("unexpected end of input") end
		if c == "{" then
			pos += 1
			local obj = {}
			skip()
			if string.sub(text, pos, pos) == "}" then
				pos += 1
				return obj
			end
			while true do
				skip()
				if string.sub(text, pos, pos) ~= '"' then fail("expected object key") end
				local key = parseString()
				skip()
				if string.sub(text, pos, pos) ~= ":" then fail("expected ':'") end
				pos += 1
				obj[key] = parseValue(depth + 1)
				skip()
				local ch = string.sub(text, pos, pos)
				if ch == "," then
					pos += 1
				elseif ch == "}" then
					pos += 1
					break
				else
					fail("expected ',' or '}'")
				end
			end
			return obj
		elseif c == "[" then
			pos += 1
			local arr = {}
			skip()
			if string.sub(text, pos, pos) == "]" then
				pos += 1
				return arr
			end
			while true do
				arr[#arr + 1] = parseValue(depth + 1)
				skip()
				local ch = string.sub(text, pos, pos)
				if ch == "," then
					pos += 1
				elseif ch == "]" then
					pos += 1
					break
				else
					fail("expected ',' or ']'")
				end
			end
			return arr
		elseif c == '"' then
			return parseString()
		elseif string.sub(text, pos, pos + 3) == "true" then
			pos += 4
			return true
		elseif string.sub(text, pos, pos + 4) == "false" then
			pos += 5
			return false
		elseif string.sub(text, pos, pos + 3) == "null" then
			pos += 4
			return Json.null
		else
			return parseNumber()
		end
	end

	local ok, result = pcall(parseValue, 1)
	if not ok then
		if type(result) == "table" then
			return nil, string.format("%s at %d", result.msg, result.pos)
		end
		return nil, tostring(result)
	end
	skip()
	if pos <= len then
		return nil, "trailing characters at " .. pos
	end
	return result
end

return Json
