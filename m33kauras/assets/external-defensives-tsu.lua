function(allstates, event, unit)
    if event == "OPTIONS" then return end
    if event == "UNIT_AURA" and unit ~= "player" then return end
    local ids = C_UnitAuras.GetUnitAuraInstanceIDs("player", "HELPFUL|EXTERNAL_DEFENSIVE")
    if issecretvalue(ids) or type(ids) ~= "table" or (issecrettable and issecrettable(ids)) then
        return allstates:RemoveAll()
    end
    local keep = {}
    for _, id in ipairs(ids) do
        if not issecretvalue(id) and type(id) == "number" then
            local timer = C_UnitAuras.GetAuraDuration("player", id)
            if not issecretvalue(timer) and timer then
                local key = tostring(id)
                keep[key] = true
                allstates[key] = {
                    show=true, changed=true, progressType="durationObject",
                    durationObject=timer, name="Внешняя защита"
                }
            end
        end
    end
    for key in pairs(allstates) do
        if not keep[key] then allstates:Remove(key) end
    end
    return true
end
