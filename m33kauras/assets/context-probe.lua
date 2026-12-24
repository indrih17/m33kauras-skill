function(states, event, receiver)
    if event == "OPTIONS" then
        return states:Update("", {show=true, name="M33 audit preview"})
    end
    if event == "M33_CONTEXT_READ" then
        if receiver ~= aura_env.id then return end
    else
        if not aura_env.readPending then
            aura_env.readPending = true
            local id = aura_env.id
            C_Timer.After(0, function()
                aura_env.readPending = nil
                M33kAuras.ScanEvents("M33_CONTEXT_READ", id)
            end)
        end
        return
    end

    local function flag(x)
        if issecretvalue(x) then return "?" end
        if x == nil then return "-" end
        return x and "1" or "0"
    end
    local function access(x)
        if issecretvalue(x) then return "S" end
        if x == nil then return "-" end
        return "O"
    end
    local function field(t, k)
        if issecretvalue(t) then return "S" end
        if type(t) ~= "table" then return "-" end
        if issecrettable(t) then return "S" end
        return access(t[k])
    end
    local R, S = Enum.AddOnRestrictionType, C_Secrets
    local function active(k)
        return flag(C_RestrictedActions.IsAddOnRestrictionActive(k))
    end
    local r, p = Enum.PowerType.Rage, "player"
    local spell, buff = 192081, 192081
    local cd = C_Spell.GetSpellCooldown(spell)
    local usable, low = C_Spell.IsSpellUsable(spell)
    local class = S.GetPowerTypeSecrecy(r)
    local base = "?"
    if not issecretvalue(class) then
        base = ({[0]="Never", [1]="Always", [2]="Context"})[class] or "?"
    end
    local primary = UnitPowerType(p)
    local isRage = "?"
    if not issecretvalue(primary) then isRage = flag(primary == r) end
    local text = table.concat({
        "C/E/K/Map "..active(R.Combat)..active(R.Encounter)..active(R.ChallengeMode)..active(R.Map)
            .."  Lock "..flag(InCombatLockdown()),
        "Aura/CD/Stats "..flag(S.ShouldAurasBeSecret())..flag(S.ShouldCooldownsBeSecret())..flag(S.ShouldUnitStatsBeSecret()),
        "Rage "..base.."  active "..isRage.."  cur/max "
            ..access(UnitPower(p,r))..access(UnitPowerMax(p,r)),
        "HP/max/abs/armor "..access(UnitHealth(p))..access(UnitHealthMax(p))
            ..access(UnitGetTotalAbsorbs(p))..access(UnitArmor(p)),
        "ID "..spell.." cast/CD secret "..flag(S.ShouldUnitSpellCastBeSecret(p,spell))
            ..flag(S.ShouldSpellCooldownBeSecret(spell)).."  aura "..buff.." secret "..flag(S.ShouldSpellAuraBeSecret(buff)),
        "CD start/dur/active "..field(cd,"startTime")..field(cd,"duration")..field(cd,"isActive")
            .."  usable/low "..access(usable)..access(low)
    }, "\n")
    return states:Update("", {show=true, name=text})
end
