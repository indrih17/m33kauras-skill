-- A tiny anchor model. Exercise only the public dimensions and lifecycle.
local proto = {}
local function frame()
    return setmetatable({points={}}, {__index=proto})
end
Widget, newWidget = proto, frame
function CreateFrame() return frame() end
for name in ("EnableMouse SetEditModePreviewEnabled SetReverse SetHideCountdownNumbers " ..
        "SetFrameLevel SetColorTexture SetClipsChildren SetTextColor UpdateAllAuras SetText " ..
        "SetUnit SetIcon SetDurationCooldown SetDurationText SetApplicationCount SetStatusBarTexture " ..
        "SetStatusBarColor SetFlowLayoutAnchorPoint SetFlowLayoutGrowthDirection SetFlowLayoutMaximumLineSize"):gmatch("%S+") do
    proto[name] = function() end
end
function proto:SetSize(w,h)
    self.width,self.height = w,h
    if self.dependent and self.dependent.onResize then self.dependent:onResize(w,h) end
end
function proto:SetHeight(h) self.height=h end
function proto:SetWidth(w) self.width=w end
function proto:SetPoint(k,ref) self.points[k]=ref end
function proto:SetAllPoints(ref) self.bound=ref ref.dependent=self end
function proto:GetWidth()
    if self.bound then return self.bound:GetWidth() end
    if self.points.BOTTOMLEFT and self.points.BOTTOMLEFT==self.points.BOTTOMRIGHT then
        return self.points.BOTTOMLEFT:GetWidth()
    end
    return self.width
end
function proto:GetHeight() return self.bound and self.bound:GetHeight() or self.height end
function proto:SetScript(name,fn) assert(name=="OnSizeChanged") self.onResize=fn end
function proto:GetFrameLevel() return 0 end
function proto:SetShown(v) self.visible=v end
function proto:Show() self.visible=true end
function proto:Hide() self.visible=false end
function proto:SetEnabled(v) self.enabled=v end
function proto:CreateTexture() return frame() end
function proto:CreateFontString() return frame() end
function proto:AddPandemicRegion(v) self.edge=v end
function proto:SetDurationBar(v) self.fill=v end
function proto:AddAuraSlot(key,filter,options)
    self.button=frame()
    options.initializeFrame(self.button)
    return self.button
end
proto.AddAuraGroup=proto.AddAuraSlot
C_XMLUtil={GetTemplateInfo=function() return true end}
AnchorUtil={FlowDirection={Right=1,Down=2}}
Enum={StatusBarTimerDirection={RemainingTime=1}}
C_Timer={NewTicker=function() return {Cancel=function(t) t.cancelled=true end} end}
function UnitExists() return false end
function hasanysecretvalues() return false end

function exercise(name,code)
    local region=frame()
    region:SetSize(160,20)
    aura_env={region=region}
    assert(loadstring(code))()
    local env=aura_env
    for opening=1,2 do
        env.start()
        local box=env.container or env.view
        local timer=env.timer
        env.start()
        assert(box==(env.container or env.view) and timer==env.timer)
        for _,size in ipairs({{240,20},{240,40},{90,40},{90,16}}) do
            region:SetSize(unpack(size))
            local function fits(f)
                assert(f:GetWidth()==size[1] and f:GetHeight()==size[2],name.." size")
            end
            fits(env.window or box)
            if name=="coverage" then
                fits(env.labels[0].points.CENTER)
            elseif not env.window then
                fits(box.button)
                if box.button.fill then fits(box.button.fill) end
                assert(box.button.edge:GetWidth()==size[1])
            end
        end
        env.stop()
        env.stop()
        if timer then assert(timer.cancelled and not env.timer) end
        assert(not box.enabled and (not env.window or not env.window.visible))
    end
end
