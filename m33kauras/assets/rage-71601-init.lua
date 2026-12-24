-- 12.2.0.71601. Empty region, Actions / On Init. Public threshold in displayed rage.
local env = aura_env
local rage = Enum.PowerType.Rage
local threshold = 40
local curve = C_CurveUtil.CreateColorCurve()
curve:SetType(Enum.LuaCurveType.Step)
curve:AddPoint(0, CreateColor(.55, .1, .12, 1))
curve:AddPoint(threshold, CreateColor(1, .4, .05, 1))
env.refresh = function()
    if not env.running then return end
    local bar = env.rageBar
    local v = UnitPower("player", rage)
    local maximum = UnitPowerMax("player", rage)
    if (not issecretvalue(v) and type(v) ~= "number")
        or (not issecretvalue(maximum) and (type(maximum) ~= "number" or maximum <= 0)) then
        bar:Hide()
        return
    end
    bar:SetMinMaxValues(0, maximum)
    bar:SetValue(v)
    local color = curve:Evaluate(v)
    bar:SetStatusBarColor(color:GetRGBA())
    bar:Show()
end
env.stop = function()
    env.running = false
    if env.timer then env.timer:Cancel() env.timer = nil end
    if env.rageBar then env.rageBar:Hide() end
end
env.start = function()
    if not env.rageBar then
        local bar = CreateFrame("StatusBar", nil, env.region)
        bar:SetAllPoints(env.region)
        bar:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
        env.rageBar = bar
    end
    env.running = true
    env.refresh()
    if not env.timer then env.timer = C_Timer.NewTicker(.1, env.refresh) end
end
