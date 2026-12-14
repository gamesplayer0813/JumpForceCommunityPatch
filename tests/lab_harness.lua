-- A closed environment with no game, file, system or network functions.
local code = ...
return function(situation, replies)
    local log, index, tick = {}, 1, 0
    local chapter = situation == "tutorial" and 102 or 103
    local busy = situation == "busy"
    local function logEvent(value) log[#log + 1] = value end
    local player = {}
    local env = {NpcScripts={}, coroutine=coroutine, type=type}
    env.api = {
        IsActiveInLobby=function() return true end,
        IsCompletedInstall=function() return situation ~= "install" or tick >= 3 end,
        GetEventFlag=function(_, key) assert(key == 9010); return busy end,
        GetEventFlagValue=function(_, key) assert(key == 9000); return chapter end,
        Delay=function(_, seconds)
            if seconds == 0.3 and situation == "cutscene" then busy = true end
        end,
        Question=function(p, actor, t)
            assert(p.registered and actor == -2 and chapter == 103 and not busy and index < 5)
            assert(t.bodyTextFileId == 30010 and t.bodyTextId == 80)
            assert(t.answer0TextFileId == 30010 and t.answer0TextId == 81)
            assert(t.answer1TextFileId == 30010 and t.answer1TextId == 82)
            assert(not t.answer2TextId)
            if situation == "changed" then chapter = 104 end
            logEvent("offer")
            index = index + 1
            return replies[index - 1]
        end,
        StartBattle=function(p, id)
            assert(p == player and not busy and chapter == 103 and id == 2)
            -- Even if a new desk initializes during a transition, do not
            -- invite the player twice.
            local d = env.NpcScripts[11001]
            d.Initialize(d, p)
            logEvent("play")
        end,
        WaitActiveInLobby=function()
            logEvent("return")
            if situation == "after" then busy = true end
        end
    }
    assert(load(code, "@lab", "b", env))()
    local desk = env.NpcScripts[11001]
    local routine = coroutine.create(function() desk.Initialize(desk, player) end)
    repeat
        assert(coroutine.resume(routine))
        tick = tick + 1
        assert(tick < 10)
    until coroutine.status(routine) == "dead"
    assert(player.registered and desk.TalkMain() == 123)
    return table.concat(log, ",")
end
