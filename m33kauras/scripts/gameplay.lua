-- Only exercise bundled authoring templates. Never run imported code.
local w = Widget
local noop = function() end
for name in ("SetFont SetWordWrap SetJustifyH GetJustifyH GetFont GetColor ClearAllPoints " ..
             "GetShadowOffset GetShadowColor SetShadowOffset SetShadowColor SetFlowLayoutAxis"):gmatch("%S+") do
    w[name] = noop
end
AnchorUtil.FlowLayoutAxis = {Vertical=1}
Enum.StatusBarInterpolation = {Immediate=0}
C_StringUtil = {CreateNumericRuleFormatter=function()
    return {SetBreakpoints=function(self, values) self.rules=values end}
end}
function w:SetColorTexture(...) self.rgba={...} end
function w:SetStatusBarColor(...) self.rgba={...} end
function w:SetText(value) self.value=value end
function w:SetApplicationBar(bar, options) self.bar,self.opts=bar,options end
function w:SetApplicationCount(text, options) self.count,self.fmt=text,options.formatter end
function w:SetCasterName(text, options) self.caster,self.style=text,options end
function w:SetSpellName(text) self.spell=text end
function w:SetDurationText(text) self.time=text end
function w:AddAuraSlot(key, filter, opts)
    assert(filter=="HELPFUL" and opts.candidateFilters.includeSpellIDs[1324583])
    self.slots=self.slots or {}
    assert(not self.slots[key])
    self.slots[key]=newWidget()
    opts.initializeFrame(self.slots[key])
end
function w:SetAuraGroupLayout(key, layout) self.layout=layout end
function w:AddAuraGroup(key, filter, opts)
    self.filter=filter
    self:SetAuraGroupLayout(key, opts.layout)
    self.rows={}
    for i=1,opts.maxFrameCount do
        self.rows[i]=newWidget()
        opts.initializeFrame(self.rows[i])
    end
end
local updates=0
function w:UpdateAllAuras() updates=updates+1 end
function w:SetEnabled(v)
    if self.enabled~=v then self.enabled=v self:UpdateAllAuras() end
end
function w:SetUnit(u)
    if self.unit~=u then self.unit=u self:UpdateAllAuras() end
end
local function run(code) assert(loadstring(code))() end
function testWidget(d)
    local region=newWidget()
    region:SetSize(d.width or d.fixedWidth, d.height or 16)
    local index=tonumber(d.id:match(" (%d+)$"))
    if d.regionType=="text" then region.text=newWidget() end
    local env={region=region,config=d.config}
    aura_env=env
    run(d.actions.init.custom)
    local trigger=assert(loadstring("return "..d.triggers["#1"].trigger.custom))()
    for opening=1,2 do
        for _,n in ipairs({0,1,4,5,6,0,6}) do
            env.config.preview=n
            assert(trigger("OPTIONS") and not (env.box and env.box.enabled))
            if index then
                local tex=region.m33StackSample
                if n>=index then
                    local tint=n==6 and "capped" or n==5 and "charged" or "building"
                    assert(tex.visible and tex.bound==region)
                    for i=1,4 do assert(tex.rgba[i]==d.config[tint][i]) end
                else
                    assert(not tex or not tex.visible)
                end
            elseif region.text then assert(region.text.value==n.."/6")
            else assert(env.sample.visible) end
        end
        run(d.actions.init.customOnLoad)
        assert(trigger("STATUS"))
        run(d.actions.start.custom)
        local box=env.box
        run(d.actions.start.custom)
        assert(box==env.box and box.enabled and box.unit=="player")
        if index then
            assert(not region.m33StackSample.visible)
            for n=0,6 do
                local active
                for _,key in ipairs({"building","charged","capped"}) do
                    local b=box.slots[key]
                    if b then
                        assert(b.opts.minApplications==b.opts.maxApplications-1)
                        assert(b.bar.bound==b and b.bound==box)
                        if n>=b.opts.maxApplications then active=key end
                    end
                end
                local expected=n==6 and "capped" or n==5 and "charged" or "building"
                assert(active==(n>=index and expected or nil))
            end
        elseif region.text then
            assert(region.text.value=="")
            assert(box.slots.count.fmt.rules[1].format=="%d/6")
        else
            assert(not env.sample.visible and #box.rows==3)
            assert(box.filter=="HELPFUL|EXTERNAL_DEFENSIVE")
            assert(box.rows[1].caster~=box.rows[2].caster)
            region:SetSize(400,90)
            assert(box.layout.elementWidth==400 and box.layout.elementHeight==30)
            for _,row in ipairs(box.rows) do
                assert(row.spell and row.caster and row.style.useClassColors and row.time)
                assert(row.width==400 and row.height==30)
            end
        end
        run(d.actions.finish.custom)
        run(d.actions.init.customOnUnload)
        assert(not box.enabled)
    end
end

function testCoverage(code)
    local targets=6
    function UnitExists(u) return tonumber(u:match("%d+"))<=targets end
    function UnitCanAttack() return true end
    function UnitIsDeadOrGhost() return false end
    function UnitAffectingCombat() return true end
    local region=newWidget()
    region:SetSize(88,30)
    local env={region=region}
    aura_env=env
    run(code)
    env.start()
    assert(env.total==6)
    updates=0
    for i=1,60 do env.refresh() end
    assert(updates==0)
    env.refresh("NAME_PLATE_UNIT_ADDED","nameplate4")
    assert(updates==1)
    env.refresh("NAME_PLATE_UNIT_REMOVED","nameplate4")
    assert(env.total==5 and env.nodes[4].unit=="nameplate5" and not env.nodes[6].enabled)
    env.refresh("NAME_PLATE_UNIT_ADDED","nameplate4")
    assert(env.total==6 and env.nodes[4].unit=="nameplate4" and env.nodes[6].enabled)
    updates=0
    env.refresh("ADDON_RESTRICTION_STATE_CHANGED")
    env.refresh("PLAYER_ENTERING_WORLD")
    assert(updates==12)
    targets=0
    env.refresh()
    assert(env.total==0 and not env.nodes[1].enabled)
    env.stop()
    targets=3
    env.start()
    assert(env.total==3 and env.nodes[3].enabled)
    env.stop()
end
