-- The normal title, Steam, user selection and story gates are untouched.
-- Run once. No confirmation prompt, replay, reward or quest completion call.
local desk = NpcScripts[11001]
local initialize = desk.Initialize
local offered = false
if not mark("DESK", true) then return end

local function authorized()
    local f = io.open(journal .. ".go", "rb")
    if not f then return false end
    local token = f:read(41)
    f:close()
    return token == grant
end

local function ready(p)
    return api.IsActiveInLobby(p) and api.IsCompletedInstall(p)
        and api.IsConnectedLobbyServer and api.IsConnectedLobbyServer(p) == false
        and api.GetEventFlag(p, 9010) == false
end

function desk.Initialize(self, p, state)
    initialize(self, p, state)
    if offered then return end
    offered = true
    if not mark("INIT") then return end
    while not api.IsActiveInLobby(p) or not api.IsCompletedInstall(p) do
        coroutine.yield()
    end
    local chapter = api.GetEventFlagValue(p, 9000)
    api.Delay(p, 0.65)
    if type(chapter) ~= "number" or chapter < 103
        or not ready(p) or api.GetEventFlagValue(p, 9000) ~= chapter then
        mark("STORY")
        return
    end
    if not mark("READY", true) then return end
    -- The runner only issues this run's permit once the requested lock
    -- condition is met. Release the desk on a scene change or interruption.
    for _ = 1, 1300 do
        if not ready(p) or api.GetEventFlagValue(p, 9000) ~= chapter then
            mark("STORY")
            return
        end
        local ok, go = pcall(authorized)
        if ok and go and mark("START", true) then
            api.StartBattle(p, 2)
            api.WaitActiveInLobby(p)
            api.Delay(p, 0.65)
            mark("RETURN")
            return
        end
        api.Delay(p, 0.5)
    end
    mark("EXPIRED")
end
