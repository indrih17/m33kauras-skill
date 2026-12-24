function(allstates, event)
    if event == "OPTIONS" then
        return allstates:Update("", {show=true, name="Cost O / After S"})
    end
    if type(UnitPredictedPowerCost) ~= "function" or type(UnitPowerAfterPredictedCost) ~= "function" then
        return allstates:Remove("")
    end
    local function status(v)
        if issecretvalue(v) then return "S" end
        if type(v) ~= "number" then return "-" end
        return "O"
    end
    local power = Enum.PowerType.Rage
    local cost = status(UnitPredictedPowerCost("player", power, false))
    local after = status(UnitPowerAfterPredictedCost("player", power, false))
    return allstates:Update("", {show=true, name="Cost "..cost.." / After "..after})
end
