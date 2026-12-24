function(allstates, event)
    local spell = 108853
    if event == "OPTIONS" then
        allstates[""] = {show=true, changed=true, progressType="static", value=1, total=3}
        return true
    end
    local info = C_Spell.GetSpellCharges(spell)
    if issecretvalue(info) or not info or (issecrettable and issecrettable(info)) then
        return allstates:Remove("")
    end
    local max, value = info.maxCharges, info.currentCharges
    if issecretvalue(max) or type(max) ~= "number" or max < 1
        or (not issecretvalue(value) and type(value) ~= "number") then
        return allstates:Remove("")
    end
    if issecretvalue(value) and Enum.SecretTag and not Enum.SecretCapability then
        return allstates:Remove("")
    end
    local overlay = {}
    local active = info.isActive
    if not issecretvalue(active) and active then
        local timer = C_Spell.GetSpellChargeDuration(spell)
        if not issecretvalue(timer) and timer then
            overlay[1] = {direction="forward", width=1, durationObject=timer}
        end
    end
    allstates[""] = {changed=true,
        show=true, progressType="static", value=value, total=max,
        additionalProgress=overlay
    }
    return true
end
