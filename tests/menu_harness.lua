-- Only the explicit callbacks below can interact with the local Lua fixtures.
-- No file IO, process APIs, package loader, Python bridge or network.
local code = {...}
local env = { coroutine=coroutine, math=math, table=table, type=type, ipairs=ipairs }
for i=1,#code do
    assert(load(code[i], "@fixture", "b", env))()
end

return function(replies, login, chapter, busy, releaseAt, marker, readyAt, interruptAt, practice)
    local log, blocked, hidden, paused, frame = {}, false, false, false, 0
    local response, index, mode, loginFrame, nextStep = nil, 1, nil, nil, nil
    local marked, covered, returnAt = nil, false, 0
    local function record(event)
        log[#log+1] = event
    end
    local function open(name)
        assert(blocked and hidden and paused and not covered)
        mode = name
        record(name)
    end
    local p = {
        StartFadeOut=function(d)
            assert(not covered and not busy and d > 0)
            covered=true
        end,
        StartFadeIn=function(d)
            assert(covered and d > 0)
            covered=false
        end,
        SetProgressMakerMain=function(target) marked=target end,
        ClearProgressMaker=function() marked=false end,
        RegisterActionButton=function(callback, range)
            assert(callback == "TalkMain" and range == 80)
            record("registered")
        end,
        GetElapsedSec=function() return frame/10 end,
        GetEventFlagValue=function(id) assert(id == 9000); return chapter end,
        GetEventFlag=function(id) assert(id == 9010); return busy end,
        IsActiveInLobby=function() return frame >= returnAt and frame ~= releaseAt end,
        IsCompletedInstall=function() return true end,
        DenyAnyInputs=function() assert(not blocked); blocked=true end,
        AllowAnyInputs=function() assert(blocked); blocked=false end,
        SetIsUiForceHidden=function(b) hidden=b end,
        SetSuspendUiMessages=function(b) paused=b end,
        OpenQuestionWindow=function(actor, t)
            assert(covered == (not practice))
            assert(not busy and chapter >= 103)
            assert(actor == -2 and blocked and hidden and not paused)
            assert(t.bodyTextFileId == 30010)
            local labels = tostring(t.bodyTextId)
            for i=0,2 do
                local id = t["answer"..i.."TextId"]
                if id then
                    assert(t["answer"..i.."TextFileId"] == 30010)
                    labels = labels .. "/" .. id
                end
            end
            record(labels)
            mode = "dialog"
            response = replies[index] or -1
            if interruptAt == 0 and index == 1 then busy = true end
            index = index + 1
        end,
        GetLastUiEventOperationResult=function()
            if mode == "mission" then return 0 end
            assert(mode == "dialog")
            return response
        end,
        RequestLoggedInCheck=function()
            loginFrame=frame
            record("login")
        end,
        IsFinishedLoggedInCheck=function() return frame >= loginFrame + 3 end,
        IsSucceededLoggedInCheck=function()
            assert(not blocked and frame >= loginFrame + 3)
            record(login and "ok" or "failed")
            return login
        end,
        StartBattle=function(id)
            assert(practice and id == 2 and blocked and not busy and frame >= returnAt)
            returnAt = frame + 7
            record("practice")
        end,
        OpenOfflineBattleCounterMenu=function() open("offline") end,
        OpenOnlineBattleCounterMenu=function() assert(login); open("online") end,
        OpenMissionCounterMenu=function() open("mission") end,
        OpenShopCounterMenu=function(tab) assert(tab == 0); open("shop") end,
        OpenStrengthenShopCounterMenu=function(tab) assert(tab == 0); open("upgrade") end,
        OpenJSkillWatchMenu=function() open("viewer") end,
    }
    local desk = env.NpcScripts[11001]
    assert(type(desk.TalkMain) == "function")
    local manager = env.ScriptManager
    if manager then
        local h = manager:CreateContext()
        assert(manager:InitScript(h, desk.Initialize, desk))
        -- The native loop consumes coroutine errors. Keep them visible to this test.
        env.coroutine = setmetatable({
            resume = function(...)
                local ok, detail = coroutine.resume(...)
                assert(ok, detail)
                return true
            end
        }, {__index=coroutine})
        nextStep = function() return manager:RunScript(h, p) end
    else
        local co = coroutine.create(desk.Initialize)
        nextStep = function()
            local ok, message = coroutine.resume(co, desk, p, {})
            assert(ok, message)
            return coroutine.status(co) ~= "dead"
        end
    end
    repeat
        frame = frame + 1
        if interruptAt == frame then busy = true end
        if readyAt == frame then chapter, busy = 103, false end
        if frame == 2 then
            env.api.ClearProgressMaker(p)
            assert(marked == false)
            if marker then
                env.api.SetProgressMakerMain(p, marker)
                assert(marked == marker)
            end
        end
        assert(frame <= 250, "menu did not yield control")
        if not readyAt and (chapter < 103 or busy) and frame == 32 then
            assert(not blocked and not hidden and not paused and #log == 1)
            break
        end
    until not nextStep()
    assert(not blocked and not hidden and not paused and not covered, "input or UI state leaked")
    return table.concat(log, ",")
end
