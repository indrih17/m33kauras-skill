-- Actions / On Init. Empty region. Indicate the last 5 s of Barkskin.
local env = aura_env
local spell = 22812
local curve = C_CurveUtil.CreateCurve()
curve:SetType(Enum.LuaCurveType.Step)
curve:AddPoint(0, 0)
curve:AddPoint(0.001, 1)
curve:AddPoint(5, 0)
env.stop = function()
    env.running = false
    if env.timer then env.timer:Cancel() env.timer = nil end
    if env.indicator then env.indicator:SetAlpha(0) end
end
env.refresh = function()
    if not env.indicator or not env.running then return end
    local duration = C_Spell.GetSpellCooldownDuration(spell, true)
    if duration then
        env.indicator:SetAlpha(duration:EvaluateRemainingDuration(curve))
    else
        env.indicator:SetAlpha(0)
    end
end
env.start = function()
    if not env.indicator then
        local mark = env.region:CreateTexture(nil, "OVERLAY")
        mark:SetAllPoints(env.region)
        mark:SetColorTexture(.3, 1, .6, 1)
        env.indicator = mark
    end
    env.running = true
    env.refresh()
    if not env.timer then env.timer = C_Timer.NewTicker(0.1, env.refresh) end
end
