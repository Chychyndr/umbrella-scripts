local output, switches = {}, {}
local map_name = "dota"
local allocations, releases, release_error, create_error = 0, 0, false, false
local function count(pattern)
    local n = 0
    for _, line in ipairs(output) do if line:find(pattern, 1, true) then n = n + 1 end end
    return n
end
print = function(line) output[#output + 1] = line end
Menu = {Create = function()
    return {Switch = function(_, label, default)
        local switch = {value = default, Get = function(self) return self.value end}
        switches[#switches + 1] = switch
        return switch
    end}
end}
GlobalVars = {GetMapGroupName = function() return map_name end,
    GetFrameCount = function() return 100 end,
    GetCurTime = function() error("mock failure") end}
GridNav = {CreateNpcMap = function()
    allocations = allocations + 1
    if create_error then error("mock create") end
    return {}
end, ReleaseNpcMap = function(map)
    assert(type(map) == "table")
    releases = releases + 1
    if release_error then error("mock release") end
end}
local function load_script()
    switches = {}
    return dofile("api_inspector.lua")
end
local script = load_script()
script.OnUpdateEx()
assert(#output == 0 and allocations == 0)
switches[1].value, switches[2].value = true, true
script.OnUpdateEx()
map_name = "hero_demo_main"
script.OnUpdateEx()
assert(#output == 0 and allocations == 0, "blocked outside demo, no deferred start")
switches[1].value, switches[2].value = false, false
script.OnUpdateEx()
switches[1].value, switches[2].value = true, true
script.OnUpdateEx()
assert(allocations == 1 and releases == 1)
script.OnEntityCreate(); script.OnNpcSpawned(); script.OnEntityDestroy(); script.OnModifierUpdate()
for i = 1, 2600 do script.OnUpdateEx() end
assert(count("sample=") == 20 and count("session=complete") == 1)
assert(count("created=1 spawned=1 destroyed=1 modifier_updates=1") == 19)
assert(count("cur_time=error server_tick=unavailable") == 20)
assert(allocations == 1 and releases == 1, "single allocation while enabled")
switches[2].value = false; script.OnUpdateEx()
release_error = true
switches[2].value = true; script.OnUpdateEx()
assert(count("grid=release_error") == 1 and allocations == 2 and releases == 2)
switches[2].value = false; script.OnUpdateEx()
switches[2].value = true; script.OnUpdateEx()
assert(allocations == 2, "release error permanently locks test")
script = load_script()
script.OnUpdateEx()
create_error = true
switches[2].value = true; script.OnUpdateEx()
assert(count("grid=create_failed") == 1 and allocations == 3 and releases == 2)
switches[2].value = false; script.OnUpdateEx()
switches[2].value = true; script.OnUpdateEx()
assert(allocations == 3, "create error permanently locks test")
script = load_script()
switches[1].value = true; script.OnUpdateEx()
map_name = "dota"; script.OnUpdateEx()
map_name = "hero_demo_main"
local n = #output
for i = 1, 300 do script.OnUpdateEx() end
assert(#output == n, "leaving demo prevents automatic restart")
io.write("PASS: demo gating, timing failures, event counters, sample cap, grid cleanup, failure locks, map exit\n")
