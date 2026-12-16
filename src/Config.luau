--!nonstrict
-- Clawfield :: configuration file reader.
--
-- Pure Luau (no Lune APIs) so the parser is covered by the plain Luau test
-- suite. It understands the subset of TOML used by world.toml:
--   * comments (# ...) and blank lines
--   * [table] and [table.sub] headers
--   * key = value with dotted keys
--   * strings ("..." with escapes, '...' literal), integers, floats, booleans
--   * inline tables { a = 1, b = "x" } and arrays [ 1, 2, 3 ]
--
-- Anything outside that subset is reported as an error with its line number.

local Config = {}

local function trim(s)
	return (s:gsub("^%s+", ""):gsub("%s+$", ""))
end

-- Split on a single-character separator that is not inside quotes or brackets.
local function splitTopLevel(text, sep)
	local parts = {}
	local depth = 0
	local quote = nil
	local start = 1
	local i = 1
	while i <= #text do
		local c = text:sub(i, i)
		if quote then
			if c == "\\" and quote == '"' then
				i += 1
			elseif c == quote then
				quote = nil
			end
		elseif c == '"' or c == "'" then
			quote = c
		elseif c == "{" or c == "[" then
			depth += 1
		elseif c == "}" or c == "]" then
			depth -= 1
		elseif c == sep and depth == 0 then
			parts[#parts + 1] = text:sub(start, i - 1)
			start = i + 1
		end
		i += 1
	end
	parts[#parts + 1] = text:sub(start)
	return parts
end

local function stripComment(line)
	local quote = nil
	local i = 1
	while i <= #line do
		local c = line:sub(i, i)
		if quote then
			if c == "\\" and quote == '"' then
				i += 1
			elseif c == quote then
				quote = nil
			end
		elseif c == '"' or c == "'" then
			quote = c
		elseif c == "#" then
			return line:sub(1, i - 1)
		end
		i += 1
	end
	return line
end

local function parseString(raw, lineno)
	local quote = raw:sub(1, 1)
	local body = raw:sub(2, #raw - 1)
	if quote == "'" then return body end
	local out = {}
	local i = 1
	while i <= #body do
		local c = body:sub(i, i)
		if c == "\\" and i < #body then
			local n = body:sub(i + 1, i + 1)
			if n == "n" then out[#out + 1] = "\n"
			elseif n == "t" then out[#out + 1] = "\t"
			elseif n == "r" then out[#out + 1] = "\r"
			elseif n == '"' then out[#out + 1] = '"'
			elseif n == "\\" then out[#out + 1] = "\\"
			else error(string.format("line %d: unknown escape '\\%s'", lineno, n)) end
			i += 2
		else
			out[#out + 1] = c
			i += 1
		end
	end
	return table.concat(out)
end

local parseValue

local function parseKeyPath(raw, lineno)
	local path = {}
	for _, part in ipairs(splitTopLevel(raw, ".")) do
		local key = trim(part)
		if key == "" then error(string.format("line %d: empty key", lineno)) end
		if (key:sub(1, 1) == '"' and key:sub(-1) == '"') or (key:sub(1, 1) == "'" and key:sub(-1) == "'") then
			key = parseString(key, lineno)
		end
		path[#path + 1] = key
	end
	return path
end

parseValue = function(raw, lineno)
	local text = trim(raw)
	if text == "" then error(string.format("line %d: missing value", lineno)) end
	local first = text:sub(1, 1)
	if (first == '"' and text:sub(-1) == '"') or (first == "'" and text:sub(-1) == "'") then
		if #text < 2 then error(string.format("line %d: unterminated string", lineno)) end
		return parseString(text, lineno)
	elseif first == "{" then
		if text:sub(-1) ~= "}" then error(string.format("line %d: unterminated inline table", lineno)) end
		local body = trim(text:sub(2, -2))
		local tbl = {}
		if body == "" then return tbl end
		for _, pair in ipairs(splitTopLevel(body, ",")) do
			local item = trim(pair)
			if item ~= "" then
				local key, value = item:match("^([^=]+)=(.*)$")
				if not key then error(string.format("line %d: expected key = value in inline table", lineno)) end
				local path = parseKeyPath(key, lineno)
				local node = tbl
				for i = 1, #path - 1 do
					node[path[i]] = node[path[i]] or {}
					node = node[path[i]]
				end
				node[path[#path]] = parseValue(value, lineno)
			end
		end
		return tbl
	elseif first == "[" then
		if text:sub(-1) ~= "]" then error(string.format("line %d: unterminated array", lineno)) end
		local body = trim(text:sub(2, -2))
		local arr = {}
		if body == "" then return arr end
		for _, item in ipairs(splitTopLevel(body, ",")) do
			if trim(item) ~= "" then arr[#arr + 1] = parseValue(item, lineno) end
		end
		return arr
	elseif text == "true" then
		return true
	elseif text == "false" then
		return false
	elseif tonumber(text) then
		return tonumber(text)
	end
	error(string.format("line %d: cannot parse value '%s'", lineno, text))
end

-- Returns table or nil, error message.
function Config.parseToml(text)
	if type(text) ~= "string" then return nil, "config must be text" end
	text = text:gsub("\r\n", "\n"):gsub("\r", "\n")
	local root = {}
	local current = root
	local lineno = 0
	for line in (text .. "\n"):gmatch("(.-)\n") do
		lineno += 1
		local clean = trim(stripComment(line))
		if clean ~= "" then
			if clean:sub(1, 1) == "[" then
				if clean:sub(1, 2) == "[[" then
					return nil, string.format("line %d: arrays of tables are not supported", lineno)
				end
				if clean:sub(-1) ~= "]" then
					return nil, string.format("line %d: malformed table header", lineno)
				end
				local path = parseKeyPath(clean:sub(2, -2), lineno)
				local node = root
				for _, key in ipairs(path) do
					if node[key] == nil then node[key] = {} end
					if type(node[key]) ~= "table" then
						return nil, string.format("line %d: '%s' is not a table", lineno, key)
					end
					node = node[key]
				end
				current = node
			else
				local key, value = clean:match("^([^=]+)=(.*)$")
				if not key then
					return nil, string.format("line %d: expected key = value", lineno)
				end
				local ok, parsed = pcall(parseValue, value, lineno)
				if not ok then return nil, tostring(parsed) end
				local path = parseKeyPath(key, lineno)
				local node = current
				for i = 1, #path - 1 do
					if node[path[i]] == nil then node[path[i]] = {} end
					if type(node[path[i]]) ~= "table" then
						return nil, string.format("line %d: '%s' is not a table", lineno, path[i])
					end
					node = node[path[i]]
				end
				if type(node[path[#path]]) == "table" then
					return nil, string.format("line %d: '%s' was already defined as a table", lineno, path[#path])
				end
				node[path[#path]] = parsed
			end
		end
	end
	return root, nil
end

-- True when a theme colour spec is acceptable for Theme:set.
function Config.validColor(spec)
	if type(spec) == "string" then
		return spec:match("^#?%x%x%x%x%x%x$") ~= nil or spec:match("^#?%x%x%x$") ~= nil
	end
	if type(spec) == "table" then
		if spec.fg ~= nil or spec.bg ~= nil then
			return (spec.fg == nil or Config.validColor(spec.fg)) and (spec.bg == nil or Config.validColor(spec.bg))
		end
		return (tonumber(spec[1] or spec.r) ~= nil) and (tonumber(spec[2] or spec.g) ~= nil) and (tonumber(spec[3] or spec.b) ~= nil)
	end
	return false
end

return Config
