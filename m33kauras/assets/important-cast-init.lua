-- Empty. Actions / On Init. A separate importance highlight and interrupt shield.
local env = aura_env
env.refresh = function()
    if not env.live then return end
    local _,_,_,_,_,_,_, locked, id = UnitCastingInfo("target")
    if not issecretvalue(id) and id == nil then
        local _,_,_,_,_,_, chLocked, chID = UnitChannelInfo("target")
        locked, id = chLocked, chID
    end
    local mark, shield = env.important, env.shield
    mark:SetAlpha(0)
    shield:SetAlpha(0)
    if not issecretvalue(id) and type(id) ~= "number" then return end
    local flag = C_Spell.IsSpellImportant(id)
    mark:SetAlphaFromBoolean(flag, 1, 0)
    if issecretvalue(locked) or type(locked) == "boolean" then
        shield:SetAlphaFromBoolean(locked, 1, 0)
    end
end
env.stop = function()
    env.live = false
    if env.important then env.important:SetAlpha(0) env.shield:SetAlpha(0) end
end
env.start = function()
    if not env.region or not C_Spell.IsSpellImportant then return end
    if not env.important then
        local mark = env.region:CreateTexture(nil, "ARTWORK")
        mark:SetAllPoints(env.region)
        mark:SetColorTexture(1, .32, .03, .85)
        local shield = env.region:CreateTexture(nil, "OVERLAY")
        shield:SetWidth(5)
        shield:SetPoint("TOPRIGHT", env.region, "TOPRIGHT")
        shield:SetPoint("BOTTOMRIGHT", env.region, "BOTTOMRIGHT")
        shield:SetColorTexture(.55, .7, 1, 1)
        env.important, env.shield = mark, shield
    end
    env.live = true
    env.refresh()
end
