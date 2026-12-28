-- One native group on the player. Blizzard owns the data and the row order.
local env = aura_env
local region, cfg = env.region, env.config
local template = "CustomAuraContainerTemplate"
local key = "external"
local rows = cfg.rows
local function label(parent, point, justify, color)
    local text = parent:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    text:SetFont(STANDARD_TEXT_FONT, cfg.fontSize, "OUTLINE")
    text:SetTextColor(unpack(color))
    text:SetWordWrap(false)
    text:SetJustifyH(justify)
    if point then text:SetPoint(point, parent, point) end
    return text
end
local function setup(row, sample)
    row:EnableMouse(false)
    local spell = label(row, "LEFT", "LEFT", cfg.spellColor)
    local source = label(row, nil, "LEFT", cfg.casterColor)
    local time = label(row, "RIGHT", "RIGHT", cfg.timeColor)
    if sample then
        spell:SetText("Внешняя защита")
        source:SetText("Лекарь "..sample)
        time:SetText((10-sample).." с")
    else
        row:SetSpellName(spell)
        row:SetCasterName(source, {showRealmName=false, useClassColors=cfg.classColors})
        row:SetDurationText(time, {})
    end
    return function(w, h)
        row:SetSize(w, h)
        spell:SetSize(w*.49, h)
        source:ClearAllPoints()
        source:SetPoint("LEFT", row, "LEFT", w*.51, 0)
        source:SetSize(w*.30, h)
        time:SetSize(w*.18, h)
    end
end
local function build(sample)
    local view = CreateFrame("Frame", nil, region)
    view:SetAllPoints(region)
    view:Hide()
    local sizes, box = {}
    local width, height = 1, 1
    local function layout()
        return {elementWidth=width, elementHeight=height, elementSpacing=0, lineSpacing=0}
    end
    local function resize(_, w, h)
        if hasanysecretvalues(w, h) or w <= 0 or h <= 0 then return end
        width, height = w, h / rows
        for _, fn in ipairs(sizes) do fn(width, height) end
        if box then box:SetAuraGroupLayout(key, layout()) end
    end
    view:SetScript("OnSizeChanged", resize)
    resize(view, region:GetWidth(), region:GetHeight())
    if sample then
        local prev
        for i = 1, rows do
            local row = CreateFrame("Frame", nil, view)
            row:SetPoint("TOPLEFT", prev or view, prev and "BOTTOMLEFT" or "TOPLEFT")
            sizes[i] = setup(row, i)
            sizes[i](width, height)
            prev = row
        end
    else
        box = CreateFrame("AuraContainer", nil, view, template)
        box:SetEnabled(false)
        box:SetEditModePreviewEnabled(false)
        box:SetSize(1, 1)
        box:SetPoint("TOPLEFT", view, "TOPLEFT")
        box:SetUnit("player")
        box:SetFlowLayoutAnchorPoint("TOPLEFT")
        box:SetFlowLayoutAxis(AnchorUtil.FlowLayoutAxis.Vertical)
        box:SetFlowLayoutGrowthDirection(AnchorUtil.FlowDirection.Right, AnchorUtil.FlowDirection.Down)
        box:SetFlowLayoutMaximumLineSize(nil)
        box:AddAuraGroup(key, "HELPFUL|EXTERNAL_DEFENSIVE", {
            maxFrameCount=rows, layout=layout(),
            initializeFrame=function(button)
                local fn = setup(button)
                sizes[#sizes+1] = fn
                fn(width, height)
            end
        })
        env.box = box
    end
    return view
end
env.stop = function()
    if env.box then env.box:SetEnabled(false) env.view:Hide() end
    if region.m33ExternalSample then region.m33ExternalSample:Hide() end
end
env.preview = function()
    env.stop()
    if not env.sample then
        env.sample = build(true)
        region.m33ExternalSample = env.sample
    end
    env.sample:Show()
end
env.start = function()
    if region.m33ExternalSample then region.m33ExternalSample:Hide() end
    if not C_XMLUtil or not C_XMLUtil.GetTemplateInfo or not C_XMLUtil.GetTemplateInfo(template)
        or not AnchorUtil or not AnchorUtil.FlowLayoutAxis or not AnchorUtil.FlowDirection then return end
    if not env.view then env.view = build(false) end
    env.view:Show()
    env.box:SetEnabled(true)
end
env.refresh = function()
    if env.box then env.box:UpdateAllAuras() end
end
