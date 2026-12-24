-- 12.2.0.71601. Empty region, Actions / On Init. Barkskin, [0.001, 5) seconds.
local env = aura_env
local curve = C_CurveUtil.CreateColorCurve()
curve:SetType(Enum.LuaCurveType.Step)
curve:AddPoint(0, CreateColor(1, 1, 1, 0))
curve:AddPoint(.001, CreateColor(1, 1, 1, 1))
curve:AddPoint(5, CreateColor(1, 1, 1, 0))
env.stop = function()
    env.running = false
    if env.timer then env.timer:Cancel() env.timer = nil end
    if env.indicator then env.indicator:SetAlpha(0) end
end
env.refresh = function()
    if not env.running then return end
    local duration = C_Spell.GetSpellCooldownDuration(22812, true)
    if not duration then env.indicator:SetAlpha(0) return end
    local color = curve:Evaluate(duration:GetRemainingDuration())
    local _, _, _, alpha = color:GetRGBA()
    env.indicator:SetAlpha(alpha)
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
    if not env.timer then env.timer = C_Timer.NewTicker(.1, env.refresh) end
end
