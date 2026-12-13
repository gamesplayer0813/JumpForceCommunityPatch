-- JFCP. Executed after the installed offline desk registers its original callbacks.
-- This script never writes event flags, loads files or handles save data.
local desk = NpcScripts[11001]
local initialize, talk = desk.Initialize, desk.TalkMain
local sheet = 30010
local startup = nil -- JFCP_START

-- Observe only main objectives. Side missions also set markers on these desks.
-- Forward every call untouched, including markers for story actors and areas.
local function observeStory()
    if api.jfcpObserving or not api.SetProgressMakerMain or not api.ClearProgressMaker then
        return
    end
    local setMain, clear = api.SetProgressMakerMain, api.ClearProgressMaker
    api.SetProgressMakerMain = function(p, target, ...)
        api.jfcpMainTarget = target
        return setMain(p, target, ...)
    end
    api.ClearProgressMaker = function(...)
        api.jfcpMainTarget = nil
        return clear(...)
    end
    api.jfcpObserving = true
end

local function storyAtDesk()
    local mainTarget = api.jfcpMainTarget
    return type(mainTarget) == "number" and mainTarget >= 12001 and mainTarget <= 12005
end

-- IDs are appended to the local subtitle table in menu_labels.json order.
local pages = {
    [80] = {81, 82, 83}, -- play
    [91] = {84, 85, 83}, -- missions and story
    [92] = {86, 87, 83}, -- shop and upgrades
    [93] = {88, 89, 90}, -- avatar, viewer and home
    [94] = {95, 96},     -- let the player open the original customization menu
    [97] = {96, 90},     -- login unavailable
    [98] = {96, 85},     -- story gate
}
local nextPage = {[80]=91, [91]=92, [92]=93}
local parent = {[91]=80, [92]=91, [93]=92, [97]=80, [98]=80}

local function ask(p, page)
    local buttons = pages[page]
    local dialog = {
        bodyTextFileId = sheet, bodyTextId = page,
        answer0TextFileId = sheet, answer0TextId = buttons[1],
        answer1TextFileId = sheet, answer1TextId = buttons[2],
    }
    if buttons[3] then
        dialog.answer2TextFileId = sheet
        dialog.answer2TextId = buttons[3]
    end
    local selected = api.Question(p, -2, dialog)
    if selected == -1 then return -1 end
    if selected == 0 or selected == 1 or selected == 2 then
        return buttons[selected + 1]
    end
end

local function free(p)
    return api.IsActiveInLobby(p) and api.IsCompletedInstall(p)
        and api.GetEventFlag(p, 9010) == false
end

local function unlocked(p)
    local chapter = api.GetEventFlagValue(p, 9000)
    return type(chapter) == "number" and chapter >= 103
end

-- Wait in the NPC coroutine without owning input or changing quest flags. A
-- cutscene can start between the first active frame and the end of the fade.
local function waitReady(p)
    repeat
        while not free(p) or not unlocked(p) do coroutine.yield() end
        api.Delay(p, 0.25)
    until free(p) and unlocked(p)
end

local function show(p, first)
    local page, avatarParent = 80, 80
    while true do
        if not free(p) then
            waitReady(p)
            page = 80
        end
        local action = first or ask(p, page)
        first = nil
        if not free(p) then
            -- A scene took priority while a question was open. Do not replay
            -- a stale confirmation after it returns.
            page = 80
        elseif not action then
            return
        elseif action == -1 then
            if page == 80 then return end
            page = page == 94 and avatarParent or parent[page]
        elseif action == 83 then
            page = nextPage[page]
        elseif action == 96 and page == 94 then
            page = avatarParent
        elseif action == 90 or action == 96 then
            page = 80
        elseif action == 85 and storyAtDesk() and unlocked(p) then
            api.MissionCounter(p)
            page = 80
        elseif action == 85 or action == 95 then
            -- Hand control back for a scene trigger or the game's own pause menu.
            -- Reopen the quick menu after a scene or an observed inactive interval.
            local previous = api.GetEventFlagValue(p, 9000)
            repeat
                coroutine.yield()
            until not free(p) or previous ~= api.GetEventFlagValue(p, 9000)
            waitReady(p)
            page = 80
        elseif action == 88 then
            avatarParent = page
            page = 94
        elseif action == 81 then
            api.OfflineBattleCounter(p)
        elseif not unlocked(p) then
            page = 98
        elseif action == 82 then
            -- Use the same login check and wait as the installed online counter.
            api.RequestLoggedInCheck(p)
            if api.IsSucceededLoggedInCheck(p) == true and free(p) and unlocked(p) then
                api.OnlineBattleCounter(p)
            else
                page = 97
            end
        elseif action == 84 then
            api.MissionCounter(p)
        elseif action == 86 then
            api.ShopCounter(p, 0)
        elseif action == 87 then
            api.StrengthenShopCounter(p, 0)
        elseif action == 89 then
            api.JSkillWatch(p)
        else
            return
        end
        coroutine.yield()
        api.WaitActiveInLobby(p)
    end
end

-- Only one of the two offline desks owns the menu. Keep the normal interaction
-- available for first-run players and as a way back after cancelling a dialog.
function desk.Initialize(self, p, state)
    initialize(self, p, state)
    observeStory()
    waitReady(p)
    local first = startup
    startup = nil
    show(p, first)
end

function desk.TalkMain(self, p, state)
    if free(p) and unlocked(p) then
        show(p, nil)
    else
        talk(self, p, state)
    end
end
