function(allstates, event, unit, powerToken)
    if event == "UNIT_POWER_UPDATE" or event == "UNIT_MAXPOWER" then
        if unit ~= "player" or powerToken ~= "RAGE" then return end
    end

    local rage = Enum.PowerType.Rage
    local region = aura_env.region
    local fg = region and region.bar and region.bar.fg
    local function paint(r, g, b, a)
        if not fg then return end
        fg:SetVertexColor(r, g, b, a)
        region.color_r, region.color_g, region.color_b, region.color_a = r, g, b, a
    end
    if event == "OPTIONS" then
        paint(1, 0, 0, 1)
        return allstates:Update("", {show=true, progressType="static", value=65, total=100})
    end

    local value = UnitPower("player", rage)
    local total = UnitPowerMax("player", rage)
    local maxHidden = issecretvalue(total)
    if (not issecretvalue(value) and type(value) ~= "number")
        or (not maxHidden and (type(total) ~= "number" or total <= 0)) then
        aura_env.rageCurve, aura_env.rageMax = nil, nil
        return allstates:Remove("")
    end

    local threshold = 40
    if maxHidden then
        aura_env.rageCurve, aura_env.rageMax = nil, nil
        paint(0.55, 0.55, 0.55, 1)
    elseif threshold > total then
        paint(196/255, 31/255, 59/255, 1)
    elseif threshold <= 0 then
        paint(1, 0, 0, 1)
    else
        if not aura_env.rageCurve or aura_env.rageMax ~= total then
            local t = threshold / total
            local curve = C_CurveUtil.CreateColorCurve()
            curve:SetType(Enum.LuaCurveType.Step)
            local function low() return CreateColor(196/255, 31/255, 59/255, 1) end
            curve:AddPoint(0, low())
            if t > 0.0001 then curve:AddPoint(t - 0.0001, low()) end
            curve:AddPoint(t, CreateColor(1, 0, 0, 1))
            if t < 1 then curve:AddPoint(1, CreateColor(1, 0, 0, 1)) end
            aura_env.rageCurve, aura_env.rageMax = curve, total
        end
        local color = UnitPowerPercent("player", rage, true, aura_env.rageCurve)
        paint(color:GetRGBA())
    end

    return allstates:Update("", {
        show=true, progressType="static", value=value, total=total
    })
end
