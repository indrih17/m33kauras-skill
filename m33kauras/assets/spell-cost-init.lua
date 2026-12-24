-- Actions / On Init. Return nil when no single known cost applies.
aura_env.costFor = function(spellID, powerType)
    local rows = C_Spell.GetSpellPowerCost(spellID)
    if issecretvalue(rows) or type(rows) ~= "table" or issecrettable(rows) then return end
    local result
    for _, row in ipairs(rows) do
        if issecretvalue(row) or type(row) ~= "table" or issecrettable(row) then return end
        if issecretvalue(row.type) then return end
        if row.type == powerType then
            local req = row.requiredAuraID
            if issecretvalue(req) or type(req) ~= "number" then return end
            if req ~= 0 and (issecretvalue(row.hasRequiredAura) or type(row.hasRequiredAura) ~= "boolean") then return end
            if req == 0 or row.hasRequiredAura then
                local cost = row.cost
                if issecretvalue(cost) or type(cost) ~= "number" or cost < 0 then return end
                if result ~= nil and result ~= cost then return end
                result = cost
            end
        end
    end
    return result
end
