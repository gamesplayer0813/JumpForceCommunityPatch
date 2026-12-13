-- Synthetic API boundary. Used only when Steam resources are absent.
NpcScripts = {}
api = {
    Delay = function() coroutine.yield() end,
    WaitActiveInLobby = function(p)
        while not p.IsActiveInLobby() do coroutine.yield() end
    end,
    Question = function(p, actor, dialog)
        p.DenyAnyInputs()
        p.SetIsUiForceHidden(true)
        p.OpenQuestionWindow(actor, dialog)
        coroutine.yield()
        p.SetIsUiForceHidden(false)
        p.AllowAnyInputs()
        return p.GetLastUiEventOperationResult()
    end,
    IsSucceededLoggedInCheck = function(p)
        while not p.IsFinishedLoggedInCheck() do coroutine.yield() end
        return p.IsSucceededLoggedInCheck()
    end,
}
for _, field in ipairs({
    "GetEventFlag", "GetEventFlagValue", "IsActiveInLobby", "IsCompletedInstall",
    "RequestLoggedInCheck",
    "SetProgressMakerMain", "ClearProgressMaker",
}) do
    api[field] = function(p, ...) return p[field](...) end
end
for _, name in ipairs({
    "OfflineBattleCounter", "OnlineBattleCounter", "MissionCounter",
    "ShopCounter", "StrengthenShopCounter", "JSkillWatch",
}) do
    api[name] = function(p, ...)
        p.DenyAnyInputs()
        p.SetIsUiForceHidden(true)
        p.SetSuspendUiMessages(true)
        p["Open"..name.."Menu"](...)
        coroutine.yield()
        p.SetSuspendUiMessages(false)
        p.SetIsUiForceHidden(false)
        p.AllowAnyInputs()
    end
end
