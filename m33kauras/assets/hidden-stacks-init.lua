-- One independently editable child. The generator replaces this declaration.
local spell, cap, ready, index = 1324583, 6, 5, 1
local env = aura_env
local region, cfg = env.region, env.config
local template = "CustomAuraContainerTemplate"

local function clearSample()
    if region.m33StackSample then region.m33StackSample:Hide() end
    if index == 0 then region.text:SetText("") end
end
env.stop = function()
    if env.box then env.box:SetEnabled(false) env.box:Hide() end
    clearSample()
end
env.preview = function()
    env.stop()
    -- This number is an editor setting, never an aura value.
    local n = env.config.preview
    if index == 0 then
        region.text:SetText(n.."/"..cap)
    elseif n >= index then
        local sample = region.m33StackSample
        if not sample then
            sample = region:CreateTexture(nil, "OVERLAY")
            sample:SetAllPoints(region)
            region.m33StackSample = sample
        end
        local tint = n >= cap and "capped" or n >= ready and "charged" or "building"
        sample:SetColorTexture(unpack(env.config[tint]))
        sample:Show()
    end
end

local function build()
    local box = CreateFrame("AuraContainer", nil, region, template)
    box:SetAllPoints(region)
    box:SetEnabled(false)
    box:SetEditModePreviewEnabled(false)
    box:SetUnit("player")
    local function slot(key, setup)
        box:AddAuraSlot(key, "HELPFUL", {
            candidateFilters = {includeSpellIDs = {[spell] = true}},
            initializeFrame = function(button)
                button:EnableMouse(false)
                button:SetAllPoints(box)
                setup(button)
            end
        })
    end
    if index == 0 then
        slot("count", function(button)
            local native = region.text
            local text = button:CreateFontString(nil, "OVERLAY", "GameFontNormal")
            text:SetAllPoints(button)
            text:SetFont(native:GetFont())
            text:SetJustifyH(native:GetJustifyH())
            text:SetShadowOffset(native:GetShadowOffset())
            text:SetShadowColor(native:GetShadowColor())
            text:SetTextColor(region:GetColor())
            text:SetWordWrap(false)
            local fmt = C_StringUtil.CreateNumericRuleFormatter()
            fmt:SetBreakpoints({{threshold=0, format="%d/"..cap}})
            button:SetApplicationCount(text, {formatter=fmt})
        end)
    else
        local function layer(at, key, level)
            slot(key, function(button)
                local bar = CreateFrame("StatusBar", nil, button)
                bar:SetAllPoints(button)
                bar:SetFrameLevel(box:GetFrameLevel() + level)
                bar:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
                bar:SetStatusBarColor(unpack(cfg[key]))
                button:SetApplicationBar(bar, {
                    minApplications=at-1, maxApplications=at,
                    interpolation=Enum.StatusBarInterpolation.Immediate
                })
            end)
        end
        if index < ready then layer(index, "building", 2) end
        if index < cap then layer(math.max(index, ready), "charged", 3) end
        layer(cap, "capped", 4)
    end
    return box
end
env.start = function()
    clearSample()
    if not C_XMLUtil or not C_XMLUtil.GetTemplateInfo or not C_XMLUtil.GetTemplateInfo(template) then return end
    if index == 0 and not (C_StringUtil and C_StringUtil.CreateNumericRuleFormatter) then return end
    if not env.box then env.box = build() end
    env.box:Show()
    env.box:SetEnabled(true)
end
env.refresh = function()
    if env.box then env.box:UpdateAllAuras() end
end
