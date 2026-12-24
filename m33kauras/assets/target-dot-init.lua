-- Actions / On Init. Empty region, one target, no clones.
local env = aura_env
local dotID = 164812
local template = "CustomAuraContainerTemplate"
env.stop = function()
    if env.container then env.container:SetEnabled(false) end
end
env.refresh = function()
    local box = env.container
    if box then box:UpdateAllAuras() end
end
env.start = function()
    if not env.region or not C_XMLUtil or not C_XMLUtil.GetTemplateInfo
        or not C_XMLUtil.GetTemplateInfo(template) then return end
    if not env.container then
        local box = CreateFrame("AuraContainer", nil, env.region, template)
        box:SetSize(36, 36)
        box:SetPoint("CENTER", env.region, "CENTER")
        box:SetEnabled(false)
        box:SetEditModePreviewEnabled(false)
        box:SetUnit("target")
        local slot = box:AddAuraSlot("mine", "HARMFUL|PLAYER", {
            candidateFilters = {includeSpellIDs = {[dotID] = true}},
            initializeFrame = function(button)
                button:SetSize(36, 36)
                button:EnableMouse(false)
                local icon = button:CreateTexture(nil, "ARTWORK")
                icon:SetAllPoints(button)
                button:SetIcon(icon)
                local cd = CreateFrame("Cooldown", nil, button, "CooldownFrameTemplate")
                cd:SetAllPoints(button)
                cd:SetReverse(true)
                cd:SetHideCountdownNumbers(true)
                cd.noCooldownCount = true
                button:SetDurationCooldown(cd)
                local top = CreateFrame("Frame", nil, button)
                top:SetAllPoints(button)
                top:SetFrameLevel(cd:GetFrameLevel() + 2)
                local label = top:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
                label:SetPoint("CENTER", top, "CENTER")
                button:SetDurationText(label, {})
                if button.AddPandemicRegion then
                    local stripe = top:CreateTexture(nil, "OVERLAY")
                    stripe:SetColorTexture(0.3, 1, 0.45, 1)
                    stripe:SetSize(36, 4)
                    stripe:SetPoint("BOTTOM", top, "BOTTOM")
                    stripe:Hide()
                    button:AddPandemicRegion(stripe)
                end
            end
        })
        slot:SetPoint("CENTER", box, "CENTER")
        env.container = box
    end
    env.container:SetEnabled(true)
    env.refresh()
end
