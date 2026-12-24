-- Empty 160x20. On Init. Native target Thrash bar, count and Pandemic.
local env = aura_env
local template = "CustomAuraContainerTemplate"
local showOne = false
local function initialize(button)
    button:EnableMouse(false)
    button:SetSize(160, 20)
    local fill = CreateFrame("StatusBar", nil, button)
    fill:SetAllPoints(button)
    fill:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
    fill:SetStatusBarColor(.68, .18, .08, 1)
    button:SetDurationBar(fill, {direction=Enum.StatusBarTimerDirection.RemainingTime})
    local stacks = fill:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    stacks:SetPoint("LEFT", fill, "LEFT", 5, 0)
    local opts = {}
    if C_StringUtil and C_StringUtil.CreateNumericRuleFormatter then
        local fmt = C_StringUtil.CreateNumericRuleFormatter()
        if showOne then
            fmt:SetBreakpoints({{threshold=0, min=1, format="%d"}})
        else
            fmt:SetBreakpoints({{threshold=0, format=""}, {threshold=2, format="%d"}})
        end
        opts.formatter = fmt
    end
    button:SetApplicationCount(stacks, opts)
    local time = fill:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    time:SetPoint("RIGHT", fill, "RIGHT", -5, 0)
    button:SetDurationText(time, {})
    if button.AddPandemicRegion then
        local edge = fill:CreateTexture(nil, "OVERLAY")
        edge:SetSize(160, 2)
        edge:SetColorTexture(.25, 1, .48, 1)
        edge:SetPoint("BOTTOM", fill, "BOTTOM")
        edge:Hide()
        button:AddPandemicRegion(edge)
    end
end
env.stop = function()
    if env.container then env.container:SetEnabled(false) end
end
env.start = function()
    if not env.region or not C_XMLUtil or not C_XMLUtil.GetTemplateInfo
        or not C_XMLUtil.GetTemplateInfo(template) then return end
    if not env.container then
        local box = CreateFrame("AuraContainer", nil, env.region, template)
        box:SetSize(160, 20)
        box:SetPoint("CENTER", env.region, "CENTER")
        box:SetEnabled(false)
        box:SetEditModePreviewEnabled(false)
        box:SetUnit("target")
        local slot = box:AddAuraSlot("thrash", "HARMFUL|PLAYER", {
            candidateFilters={includeSpellIDs={[192090]=true}},
            initializeFrame=initialize
        })
        slot:SetPoint("CENTER", box, "CENTER")
        env.container = box
    end
    env.container:SetEnabled(true)
    env.container:UpdateAllAuras()
end
