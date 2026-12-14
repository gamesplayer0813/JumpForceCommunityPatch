-- Observe changes from the guard AI. Ticks are callback ordinals, not frames.
local cpu = CharacterAiScripts[3010]
local defense = cpu.Defense
local lastAttacker, lastDefender, tick = nil, nil, 0
mark("SENSOR")
local function sample(p)
    tick = tick + 1
    local attacker = p.IsEnemyAction(46) and 46 or p.IsEnemyAction(39) and 39
        or p.IsEnemyAction(0) and 0 or -1
    local defender = p.IsChrAction(123) and 123 or p.IsChrAction(174) and 174
        or p.IsChrAction(175) and 175 or p.IsChrAction(2) and 2
        or p.IsChrAction(1) and 1 or p.IsChrAction(0) and 0 or -1
    if lastAttacker ~= attacker or lastDefender ~= defender then
        mark("AI " .. tick .. " " .. attacker .. " " .. defender)
        lastAttacker, lastDefender = attacker, defender
    end
end
function cpu.Defense(self, p, state)
    if pcall and tick < 20000 then
        local ok = pcall(sample, p)
        if not ok then
            mark("SENSOR_ERROR")
            tick = 20000
        end
    end
    return defense(self, p, state)
end
