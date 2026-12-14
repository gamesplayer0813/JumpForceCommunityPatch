-- Offline conformance check. Only the installed, pinned callback registrations
-- and the instrumented Lua wrappers are executed. Inputs are synthetic.
local deskCode, guardCode, systemCode, proxyCode, networkCode, delayCode,
    path, grant, samples, chapter, allowAt, diskPermit, connected = ...
local data, count, calls, frame, returnAt, blocked = grant, 0, 0, 0, 0, false
local function open(name, mode)
    if name == path .. ".go" then
        assert(mode == "rb")
        if diskPermit then return io.open(name, mode) end
        if frame < allowAt then return nil end
        return { read=function() return grant end, close=function() end }
    end
    assert(name == path and mode == "r+b")
    if diskPermit then return io.open(name, mode) end
    local pos = 0
    return {
        read = function(_, n)
            if n == "*a" then return data:sub(pos + 1) end
            return data:sub(pos + 1, pos + n)
        end,
        seek = function(_, where, off)
            pos = where == "end" and #data or off
            return pos
        end,
        write = function(_, event, nl)
            assert(pos == #data and nl == "\n")
            data = data .. event .. nl
            return true
        end,
        flush = function() return true end,
        close = function() end,
    }
end
local env = {
    io={open=open}, type=type, pcall=pcall, coroutine=coroutine, math=math,
    table=table, ipairs=ipairs, CharacterAiScripts={}, NpcScripts={}
}
local function loadCode(code)
    assert(load(code, "@gbc-test", "b", env))()
end
loadCode(systemCode)
loadCode(proxyCode)
loadCode(networkCode)
loadCode(delayCode)
loadCode(guardCode)
loadCode(deskCode)
local cpu = env.CharacterAiScripts[3010]
local player = {
    GetElapsedSec=function() return frame / 10 end,
    RegisterActionButton=function(name, radius)
        assert(name == "TalkMain" and radius == 80)
    end,
    IsActiveInLobby=function() return frame >= returnAt end,
    IsConnectedLobbyServer=function() return connected end,
    IsCompletedInstall=function() return frame >= 2 end,
    GetEventFlag=function(k) assert(k == 9010); return false end,
    GetEventFlagValue=function(k) assert(k == 9000); return chapter end,
    DenyAnyInputs=function() assert(not blocked); blocked = true end,
    AllowAnyInputs=function() assert(blocked); blocked = false end,
    StartBattle=function(id)
        assert(not connected and id == 2 and blocked and calls == 0 and frame >= allowAt)
        calls = calls + 1
        returnAt = frame + 10
        for _, sample in ipairs(samples) do
            local inputs = {
                IsEnemyAction=function(n) return n == sample[1] end,
                IsChrAction=function(n) return n == sample[2] end,
                StartAiFlow=function(flow, mode, value)
                    assert(flow == 2000 and mode == 2 and value == 100)
                    count = count + 1
                end,
            }
            cpu.Defense(cpu, inputs, {})
        end
    end
}
local desk = env.NpcScripts[11001]
for _ = 1, 2 do
    local co = coroutine.create(desk.Initialize)
    repeat
        frame = frame + 1
        assert(frame < 120, "unbounded trial")
        if diskPermit and frame == allowAt then diskPermit() end
        assert(coroutine.resume(co, desk, player, {}))
    until coroutine.status(co) == "dead"
end
assert(not blocked)
assert(calls == (not connected and chapter >= 103 and 1 or 0) and count == calls * #samples)
return data:sub(#grant + 1)
