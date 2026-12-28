M33kAuras={IsLibsOK=function() return true end}
Private={}
aura_env={id="test"}
Enum={PowerType={Rage=1},AddOnRestrictionState={Activating=1}}
secret=newproxy(true)
local function fail() error('unsafe operation') end
for _,k in ipairs({'__add','__sub','__lt','__le','__tostring','__concat'}) do getmetatable(secret)[k]=fail end
function issecretvalue(x) return rawequal(x,secret) end
function hasanysecretvalues(x,y) return issecretvalue(x) or issecretvalue(y) end
active=1
function UnitPowerType(u) return active end
function UnitPower(u,r) assert(u=='player' and r==1) return cur end
function UnitPowerMax(u,r) return cap end
C_Timer={After=function(t,f) assert(t==0) pending=f end}
function exercise(code)
    run=assert(loadstring("return "..code))()
    s=setmetatable({},Private.allstatesMetatable)
    M33kAuras.ScanEvents=function(e,id) run(s,e,id) end
    function tick(n,expected)
     cur=n
     run(s,'UNIT_POWER_FREQUENT','player','RAGE')
     assert(s[''].show and rawequal(s[''].value,n) and s[''].name==expected)
    end
    cur=35 cap=120
    run(s,'OPTIONS') assert(s[''].value==65 and aura_env.lastRage==nil)
    run(s,'STATUS') assert(s[''].value==35 and s[''].total==120 and s[''].name=='')
    tick(45,'+10')
    run(s,'UNIT_POWER_FREQUENT','player','MANA') assert(s[''].name=='+10')
    tick(5,'-40') tick(5,'') tick(0,'-5') tick(secret,'') tick(60,'')
    cap=secret tick(65,'+5') tick(secret,'') cap=110 tick(25,'')
    active=0 run(s,'UPDATE_SHAPESHIFT_FORM') assert(not s[''].show)
    active=1 tick(76,'')
    run(s,'ADDON_RESTRICTION_STATE_CHANGED',3,1) assert(not s[''].show)
    cur=secret pending() assert(s[''].show and aura_env.lastRage==nil)
    tick(98,'') tick(110,'+12')
    cap=0 run(s,'UNIT_MAXPOWER','player','RAGE') assert(not s[''].show)
    cap=120 tick(0,'')
    cur=nil run(s,'STATUS') assert(not s[''].show)
    print('Guardian TSU PASS')
end
