local inspector = {}
local group = Menu.Create("General", "Debug", "API Inspector", "API Inspector", "Diagnostics")
local enabled = group:Switch("Collect timing and event samples", false)
local grid = group:Switch("Run one navigation allocation test", false)

local active, finished, grid_armed = false, false, false
local grid_failed = false
local updates, samples, created, spawned, destroyed = 0, 0, 0, 0, 0
local modifier_updates = 0
local SAMPLE_INTERVAL, SAMPLE_LIMIT = 120, 20

local function log(message)
    print("[API Inspector] " .. message)
end

local function read(fn)
    if type(fn) ~= "function" then return "unavailable" end
    local ok, value = pcall(fn)
    if not ok then return "error" end
    return tostring(value)
end

local function is_demo()
    return read(GlobalVars.GetMapGroupName) == "hero_demo_main"
end

local function reset()
    updates, samples, created, spawned, destroyed = 0, 0, 0, 0, 0
    modifier_updates = 0
end

local function sample()
    samples = samples + 1
    log(("sample=%d updates=%d frame=%s cur_time=%s server_tick=%s tick_interval=%s frame_time=%s frame_time_dev=%s lua_kib=%s created=%d spawned=%d destroyed=%d modifier_updates=%d")
        :format(samples, updates, read(GlobalVars.GetFrameCount),
            read(GlobalVars.GetCurTime), read(GlobalVars.GetServerTick),
            read(GlobalVars.GetIntervalPerTick), read(GlobalVars.GetAbsFrameTime),
            read(GlobalVars.GetAbsFrameTimeDev),
            read(function() return collectgarbage("count") end),
            created, spawned, destroyed, modifier_updates))
end

local function grid_test()
    if type(GridNav) ~= "table" or type(GridNav.CreateNpcMap) ~= "function"
        or type(GridNav.ReleaseNpcMap) ~= "function" then
        log("grid=unavailable")
        return
    end
    local ok, map = pcall(GridNav.CreateNpcMap)
    if not ok or not map then
        grid_failed = true
        log("grid=create_failed; restart client before retrying")
        return
    end
    -- No work between successful allocation and cleanup.
    local released = pcall(GridNav.ReleaseNpcMap, map)
    if not released then grid_failed = true end
    log(released and "grid=release_returned" or "grid=release_error; restart client before retrying")
end

function inspector.OnUpdateEx()
    local collecting, requested = enabled:Get(), grid:Get()
    if not collecting then
        active, finished = false, false
        reset()
    end
    if not requested then grid_armed = true end
    if not collecting and not requested then return end

    if not is_demo() then
        active = false
        if collecting then finished = true end
        if requested then grid_armed = false end
        return
    end

    if requested and grid_armed and not grid_failed then
        grid_armed = false
        grid_test()
    end

    if collecting and not finished then
        if not active then
            reset()
            active = true
            log("session=start")
        end
        updates = updates + 1
        if updates == 1 or (updates - 1) % SAMPLE_INTERVAL == 0 then
            sample()
            if samples >= SAMPLE_LIMIT then
                active, finished = false, true
                log("session=complete; toggle off before restarting")
            end
        end
    end
end

function inspector.OnEntityCreate()
    if active then created = created + 1 end
end

function inspector.OnNpcSpawned()
    if active then spawned = spawned + 1 end
end

function inspector.OnEntityDestroy()
    if active then destroyed = destroyed + 1 end
end

function inspector.OnModifierUpdate()
    if active then modifier_updates = modifier_updates + 1 end
end

return inspector
