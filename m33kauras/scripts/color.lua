M33kAuras={IsLibsOK=function() return true end}
Private={}
secret=newproxy(true)
local function fail() error('unsafe operation') end
for _,k in ipairs({'__add','__sub','__lt','__le','__tostring','__div','__concat'}) do getmetatable(secret)[k]=fail end
function issecretvalue(x) return rawequal(x,secret) end
function hasanysecretvalues(x,y) return issecretvalue(x) or issecretvalue(y) end
Enum={PowerType={Rage=1},LuaCurveType={Step=1}}
aura_env={region={bar={fg={SetVertexColor=function(self,...) result={...} end}}}}
function UnitPower() return secret end
function UnitPowerMax() return cap end
function CreateColor(r,g,b,a) return {GetRGBA=function() if opaque then return secret,secret,secret,secret end return r,g,b,a end} end
calls=0
C_CurveUtil={CreateColorCurve=function()
 calls=calls+1
 return {SetType=function(self,n) assert(n==1) end,AddPoint=function(self,t,c) assert(t>=0 and t<=1 and (#self==0 or self[#self][1]<t)) self[#self+1]={t,c} end}
end}
function UnitPowerPercent(u,r,raw,curve)
 assert(u=='player' and r==1 and raw)
 local c
 for _,pt in ipairs(curve) do if actual/cap>=pt[1] then c=pt[2] end end
 return c
end
function exercise(code)
    run=assert(loadstring("return "..code))()
    s=setmetatable({},Private.allstatesMetatable)
    run(s,'OPTIONS') assert(s[''].value==65)
    for _,n in ipairs({100,120,40}) do
     cap=n
     for _,v in ipairs({39,40,41,40,39}) do
      actual=v
      run(s,'UNIT_POWER_UPDATE','player','RAGE')
      assert(result[1]==(v>=40 and 1 or 196/255) and s[''].value==secret and s[''].total==cap)
     end
    end
    assert(calls==3)
    cap=secret run(s,'UNIT_MAXPOWER','player','RAGE') assert(result[1]==0.55 and s[''].total==secret and not aura_env.rageCurve)
    cap=0 run(s,'STATUS') assert(not s[''].show)
    cap=120 opaque=true run(s,'STATUS') assert(s[''].show and result[4]==secret and aura_env.region.color_r==secret)
    cap=100 run(s,'UNIT_POWER_UPDATE','player','MANA') assert(s[''].total==120)
    print('ColorCurve mock PASS')
end
