-- Included only in an ephemeral, opt-in GBC test package. The Python runner
-- creates and arms this specific file. Do not create a file or execute a
-- string supplied by the game, the user, a log or another program.
local journal = "__JFCP_JOURNAL__"
local grant = "__JFCP_GRANT__"
local function send(event, once)
    if not io or not io.open then return false end
    local f = io.open(journal, "r+b")
    if not f then return false end
    local prefix = f:read(40)
    local size = f:seek("end")
    local ok = prefix == grant and size and size < 65536
    if ok and once then
        f:seek("set", 0)
        local seen = f:read("*a")
        if seen:find("\nSTART\n", 1, true) then ok = false end
    end
    if ok then
        f:seek("end")
        ok = f:write(event, "\n") and f:flush()
    end
    f:close()
    return ok
end
local function mark(event, once)
    if not pcall then return false end
    local ok, wrote = pcall(send, event, once)
    return ok and wrote
end
