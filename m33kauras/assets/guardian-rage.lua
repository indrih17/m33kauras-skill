function(allstates, event, unit, token)
    if event == "OPTIONS" then
        aura_env.lastRage = nil
        return allstates:Update("", {
            show = true, progressType = "static",
            value = 65, total = 100, name = "Preview"
        })
    end

    if event == "M33_GUARDIAN_RAGE_REFRESH" and unit ~= aura_env.id then return end
    local sample = event == "UNIT_POWER_FREQUENT"
    if sample or event == "UNIT_MAXPOWER" then
        if unit ~= "player" or token ~= "RAGE" then return end
    end
    if not sample then aura_env.lastRage = nil end

    if event == "ADDON_RESTRICTION_STATE_CHANGED"
        and token == Enum.AddOnRestrictionState.Activating then
        local id = aura_env.id
        C_Timer.After(0, function()
            M33kAuras.ScanEvents("M33_GUARDIAN_RAGE_REFRESH", id)
        end)
        return allstates:Remove("")
    end
    local rage = Enum.PowerType.Rage
    local active = UnitPowerType("player")
    if issecretvalue(active) or active ~= rage then
        aura_env.lastRage = nil
        return allstates:Remove("")
    end
    local value = UnitPower("player", rage)
    local total = UnitPowerMax("player", rage)
    local hidden = issecretvalue(value)
    if (not hidden and type(value) ~= "number")
        or (not issecretvalue(total) and (type(total) ~= "number" or total <= 0)) then
        aura_env.lastRage = nil
        return allstates:Remove("")
    end

    local label = ""
    if hidden then
        aura_env.lastRage = nil
    else
        local prev = aura_env.lastRage
        if sample and prev ~= nil and value ~= prev then
            label = string.format("%+d", value - prev)
        end
        aura_env.lastRage = value
    end
    return allstates:Update("", {
        show = true, progressType = "static",
        value = value, total = total, name = label
    })
end
