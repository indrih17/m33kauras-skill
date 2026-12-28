-- Actions / On Init. Empty region, no clones. Sample at most six plates.
local env = aura_env
local dotID, limit, step = 164812, 6, 2048
local template = "CustomAuraContainerTemplate"
local safeLayout = "DisableUntrustedLayoutScriptsTemplate"
local function build()
    if not env.region or not C_XMLUtil or not C_XMLUtil.GetTemplateInfo
        or not C_XMLUtil.GetTemplateInfo(template)
        or not C_XMLUtil.GetTemplateInfo(safeLayout) then return end
    local view = CreateFrame("Frame", nil, env.region)
    view:SetAllPoints(env.region)
    view:SetClipsChildren(true)
    local nodes, labels = {}, {}
    local previous
    for i = 1, limit do
        local box = CreateFrame("AuraContainer", nil, view, template)
        box:SetSize(1, 1)
        box:SetEnabled(false)
        box:SetEditModePreviewEnabled(false)
        if previous then box:SetPoint("TOPLEFT", previous, "TOPRIGHT")
        else box:SetPoint("TOPLEFT", view, "TOPLEFT") end
        nodes[i], previous = box, box
    end
    for i = limit, 1, -1 do
        nodes[i]:AddAuraGroup("one", "HARMFUL|PLAYER", {
            maxFrameCount = 1,
            candidateFilters = {includeSpellIDs = {[dotID] = true}},
            layout = {elementWidth = step, elementHeight = 1, elementSpacing = 0, lineSpacing = 0},
            initializeFrame = function(button)
                button:SetSize(1, 1)
                button:EnableMouse(false)
            end
        })
    end
    local strip = CreateFrame("Frame", nil, view, safeLayout)
    -- Measure only the public viewport, never the secret flow layout.
    local function resize(_, width, height)
        if hasanysecretvalues(width, height) then return end
        if width > 0 and height > 0 then strip:SetSize(width, height) end
    end
    view:SetScript("OnSizeChanged", resize)
    resize(view, view:GetWidth(), view:GetHeight())
    strip:SetPoint("TOPLEFT", previous, "TOPRIGHT")
    for n = 0, limit do
        local label = strip:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
        label:SetPoint("CENTER", strip, "CENTER", -(n * step + limit - n), 0)
        labels[n] = label
    end
    env.view, env.nodes, env.labels = view, nodes, labels
end
local function eligible(u)
    if not UnitExists(u) then return false end
    local attack, dead, combat = UnitCanAttack("player", u), UnitIsDeadOrGhost(u), UnitAffectingCombat(u)
    if hasanysecretvalues(attack, dead, combat) then return false end
    return attack and not dead and combat
end
env.refresh = function()
    if not env.running then return end
    local count = 0
    for i = 1, 40 do
        local u = "nameplate"..i
        if eligible(u) then
            count = count + 1
            local box = env.nodes[count]
            box:SetUnit(u)
            box:SetEnabled(true)
            box:UpdateAllAuras()
            if count == limit then break end
        end
    end
    for i = count + 1, limit do env.nodes[i]:SetEnabled(false) end
    if env.total ~= count then
        env.total = count
        for n = 0, limit do
            local label = env.labels[n]
            label:SetText(n.."/"..count)
            label:SetShown(count > 0 and n <= count)
            if n == 0 then label:SetTextColor(1, .3, .25)
            elseif n == count then label:SetTextColor(.3, 1, .5)
            else label:SetTextColor(1, .8, .2) end
        end
    end
end
env.stop = function()
    env.running = false
    if env.timer then env.timer:Cancel() env.timer = nil end
    if env.nodes then
        for _, box in ipairs(env.nodes) do box:SetEnabled(false) end
        env.view:Hide()
    end
end
env.start = function()
    if not env.view then build() end
    if not env.view then return end
    env.view:Show()
    env.running = true
    env.refresh()
    if not env.timer then env.timer = C_Timer.NewTicker(1, env.refresh) end
end
