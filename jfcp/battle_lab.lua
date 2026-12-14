-- Separate from the quick menu. Only the configured test battle is available
-- here. Declining leaves the stock desk and its TalkMain callback intact.
local desk = NpcScripts[11001]
local initialize = desk.Initialize
local running = false

local function ready(p)
    if not api.IsActiveInLobby(p) or not api.IsCompletedInstall(p)
        or api.GetEventFlag(p, 9010) ~= false then return nil end
    local chapter = api.GetEventFlagValue(p, 9000)
    if type(chapter) == "number" and chapter >= 103 then return chapter end
end

local function offer(p)
    while not api.IsActiveInLobby(p) or not api.IsCompletedInstall(p) do
        coroutine.yield()
    end
    api.Delay(p, 0.55)
    local chapter = ready(p)
    while chapter and ready(p) == chapter do
        local answer = api.Question(p, -2, {
            bodyTextFileId = 30010, bodyTextId = 80,
            answer0TextFileId = 30010, answer0TextId = 81,
            answer1TextFileId = 30010, answer1TextId = 82,
        })
        if answer ~= 0 then return end
        api.Delay(p, 0.3)
        if ready(p) ~= chapter then return end
        api.StartBattle(p, 2)
        api.WaitActiveInLobby(p)
        api.Delay(p, 0.55)
    end
end

function desk.Initialize(self, p, state)
    initialize(self, p, state)
    if running then return end
    running = true
    offer(p)
    running = false
end
