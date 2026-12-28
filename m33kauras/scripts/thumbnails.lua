-- Exercise the installed options callbacks without a live frame tree.
local methods = {}
local function frame() return setmetatable({}, {__index=methods}) end
for name in ("SetPoint ClearAllPoints SetFont SetTextHeight SetJustifyH SetHorizontalScroll " ..
             "SetVerticalScroll SetScript SetBlendMode SetParent SetTexCoord"):gmatch("%S+") do
    methods[name] = function() end
end
function methods:SetWidth(x) self.w=x end
function methods:SetHeight(y) self.h=y end
function methods:Show() self.visible=true end
function methods:Hide() self.visible=false end
function methods:SetText(text) self.value=text end
function methods:SetTextColor(r,g,b,a) self.alpha=a end
methods.SetVertexColor=methods.SetTextColor
function methods:GetStringWidth() return #self.value end
function methods:GetStringHeight() return 12 end
function methods:GetHorizontalScrollRange() return 0 end
methods.GetVerticalScrollRange=methods.GetHorizontalScrollRange

rad,SQRT2=math.rad,math.sqrt(2)
SharedMedia={Fetch=function(_,kind,path) return path end}
OptionsPrivate={Private={SetTextureOrAtlas=function(t,v) t.path=v return v~=nil end}}
UIParent=frame()
function exercise(fn,data)
    local f=frame()
    for _,k in ipairs({"text","fontObject","mask","content","texture","icon","region","bar"}) do
        f[k]=frame()
    end
    fn(UIParent,f,data)
    if data.regionType=="text" then
        assert(#f.text.value>0 and f.text.alpha>0)
    elseif data.regionType=="texture" then
        assert(f.texture.path and f.texture.w>0 and f.texture.h>0 and f.texture.alpha>0)
    elseif data.regionType=="aurabar" then
        assert(f.texture.path and f.texture.w>0 and f.texture.alpha>0)
    else
        assert(f.icon.path and f.icon.visible)
    end
end
