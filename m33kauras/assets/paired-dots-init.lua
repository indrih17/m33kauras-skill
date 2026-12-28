-- Empty 18x18. On Init. Display the second matching aura on the hostile target.
local env = aura_env
-- Fixed internal spacing, clipped by the editable viewport (up to 1024x1024).
local size, pitch = 1024, 1028
local template = "CustomAuraContainerTemplate"
env.stop = function()
    if env.container then env.container:SetEnabled(false) end
    if env.window then env.window:Hide() end
end
env.start = function()
    if not env.region or not C_XMLUtil or not C_XMLUtil.GetTemplateInfo
        or not C_XMLUtil.GetTemplateInfo(template)
        or not AnchorUtil or not AnchorUtil.FlowDirection then return end
    if not env.container then
        local window = CreateFrame("Frame", nil, env.region)
        window:SetAllPoints(env.region)
        window:SetClipsChildren(true)
        local bg = window:CreateTexture(nil, "BACKGROUND")
        bg:SetAllPoints(window)
        bg:SetColorTexture(.16, .16, .16, .8)
        local box = CreateFrame("AuraContainer", nil, window, template)
        box:SetEnabled(false)
        box:SetEditModePreviewEnabled(false)
        box:SetSize(1, 1)
        box:SetPoint("TOPLEFT", window, "TOPLEFT", -pitch, 0)
        box:SetFlowLayoutAnchorPoint("TOPLEFT")
        box:SetFlowLayoutGrowthDirection(AnchorUtil.FlowDirection.Right, AnchorUtil.FlowDirection.Down)
        box:SetFlowLayoutMaximumLineSize(2 * pitch + 1)
        box:AddAuraGroup("pair", "HARMFUL|PLAYER", {
            maxFrameCount = 2,
            candidateFilters = {includeSpellIDs = {[164812]=true, [192090]=true}},
            layout = {elementWidth=pitch, elementHeight=pitch, elementSpacing=0, lineSpacing=0},
            initializeFrame = function(button)
                button:EnableMouse(false)
                button:SetSize(pitch, pitch)
                local fill = button:CreateTexture(nil, "ARTWORK")
                fill:SetSize(size, size)
                fill:SetPoint("TOPLEFT", button, "TOPLEFT")
                fill:SetColorTexture(.25, .92, .48, 1)
            end
        })
        box:SetUnit("target")
        env.window, env.container = window, box
    end
    env.window:Show()
    env.container:SetEnabled(true)
    env.container:UpdateAllAuras()
end
