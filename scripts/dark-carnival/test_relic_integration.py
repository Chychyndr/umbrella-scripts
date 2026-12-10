"""Run integration tests with an installed Lua 5.3+ executable, against the supplied source."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from integrate_relics import integrate, RUNTIME, SHOP

HARNESS = r'''
local t, steam, config, ticks = 1, "76561197960265729", {}, 0
os.clock=function() return t end
GC={GetSteamID=function() return steam end}
Config={ReadString=function(_,k,d) return config[k] or d end, ReadInt=function(_,k,d) return config[k] or d end,
WriteString=function(_,k,v) config[k]=v end, WriteInt=function(_,k,v) config[k]=v end}
Log={Write=function() end}
local checks={}
local widget={Get=function(_,k) return checks[k]==true end, Set=function(_,k,v)
    if type(k)=="table" then checks={}; for _,name in ipairs(k) do checks[name]=true end else checks[k]=v end
end, Disabled=function() end, ToolTip=function() end}
local switch={Get=function() return false end,ForceLocalization=function() end}
local group={Find=function() return nil end,Switch=function() return switch end,MultiSelect=function() return widget end}
local R=__require("assets.dc_relic_runtime")
R.mount(group)
assert(not R.enabled())
assert(R.M.progress(R.sync())==0)
local vam="item_dc_vambrace"
R.observe(vam)
assert(R.M.progress(R.plan)==1 and checks[vam] and R.observed[vam] and not R.confirmed[vam])
R.observe("item_dc_trident")
assert(R.M.progress(R.plan)==1)
R.finish("lina",123)
assert(R.plan.cursor==2)
R.finish("kez",123)
assert(R.plan.cursor==2)
steam="76561197960265730"; t=t+1; R.sync()
assert(R.M.progress(R.plan)==0 and R.plan.cursor==1 and not checks[vam])
steam="76561197960265729"; t=t+1; R.sync()
assert(R.M.progress(R.plan)==1 and checks[vam] and R.plan.cursor==2)
widget:Set(vam,false); t=t+1; R.sync()
assert(R.M.progress(R.plan)==0 and not R.observed[vam])
widget:Set(vam,true); t=t+1; R.sync()
assert(R.confirmed[vam] and not R.observed[vam])
steam="0"; t=t+1; assert(R.sync()==nil)
steam="76561197960265729"; t=t+1; R.sync(); assert(R.confirmed[vam])
for _,name in ipairs(R.M.remaining(R.M.new())) do assert(ITEM_IDS[name] and ITEM_DATA[name] and ITEM_DATA[name].parts) end

B.relic=R
local free=9
B.free_total_slots=function() return free end
B.slots_can_fit=function() return true end
local state=R.M.new()
local function row(item,index,owned,recipe,price)
    return {item=item,index=index,owned=owned,recipe=recipe,price=price or 100}
end
local function offer(item,parts) return {item=item,parts=parts,slot=1} end
local function run_shop(offers,crafts) shop={offers=offers or {},specials={crafts=crafts or {}}} end
local ball="item_dc_ballista"
local trident="item_dc_trident"
run_shop({offer(trident,{row(trident,0,false,false)})})
assert(not B.relic_choose(state,"lina",{},10000,nil,{}))
run_shop({offer(ball,{row(ball,0,false,false)})})
assert(not B.relic_choose(state,"lina",{},10000,nil,{}))
local card=offer(ball,{row("item_dc_enchanted_quiver",0,true,false),row("item_dragon_lance",1,true,false),row("item_recipe_dc_ballista",2,false,true,1800)})
local inventory={item_dc_enchanted_quiver=1,item_dragon_lance=1}
run_shop({card})
local action,pin=B.relic_choose(state,"lina",inventory,1800,ball,{})
assert(action and action.finish and action.part.recipe and action.offer.item==ball)
assert(not B.relic_choose(state,"lina",inventory,1799,ball,{}))
assert(not B.relic_choose(state,"lina",{item_dragon_lance=1},1800,ball,{}))
free=0; assert(B.relic_choose(state,"lina",inventory,1800,ball,{})); free=9
local vc=offer(vam,{row("item_null_talisman",0,true,false),row("item_null_talisman",1,false,false),row("item_recipe_dc_vambrace",2,false,true,990)})
run_shop({vc})
action=B.relic_choose(state,"lina",{item_null_talisman=1},1000,vam,{})
assert(action and action.part.index==1 and not action.finish)
assert(not B.relic_choose(state,"lina",{item_null_talisman=2},1000,vam,{})) -- stale UI
free=0; assert(not B.relic_choose(state,"lina",{item_null_talisman=1},1000,vam,{})); free=9
vc.parts[2].owned=true
assert(B.relic_choose(state,"lina",{item_null_talisman=2},990,vam,{}).finish)
local craft={kind="craft",item=vam,price=990,identified=true,index=0}
run_shop({}, {craft})
assert(B.relic_choose(state,"lina",{item_wraith_band=2},990,vam,{}).finish)
assert(not B.relic_choose(state,"lina",{item_wraith_band=1},990,vam,{}))
craft.identified=false; assert(not B.relic_choose(state,"lina",{item_wraith_band=2},990,vam,{}))
craft.identified=true; craft.synthetic=true; assert(not B.relic_choose(state,"lina",{item_wraith_band=2},990,vam,{}))
local recipes=B.relic_recipes({},nil)
local missing=R.M.requirements("item_dc_devils_will",recipes,{item_dagon=1})
assert(missing.item_dagon_2 and missing.item_dagon_5 and not missing.item_dagon)
assert(#R.M.remaining(state,"unknown")==0)

-- Exercise the real buyer loop against delayed inventory updates and a blocked shop.
__loaders["assets.dc_shared"]=function() return {} end
local inv={item_dc_enchanted_quiver=1,item_dragon_lance=1}
local balance, sent, rerolls, pins=1800,0,0,0
local done_reason, sig_shop=nil,"initial"
B.count_owned=function(name) return inv[name] or 0 end
B.inv_signature=function() local keys={}; for k,v in pairs(inv) do keys[#keys+1]=k..v end; table.sort(keys); return table.concat(keys,",") end
B.shop_signature=function() return sig_shop end
B.send_lock_item=function() pins=pins+1; return true end
B.trigger_reroll=function() rerolls=rerolls+1; return true end
ui={auto_pin={Get=function() return true end},auto_reroll={Get=function() return true end}}
hero_key=function() return "lina" end
buyer={done=false,next=0,skip={}}
force_read_shop=function() shop.money=balance; shop.counts=inv; shop.relic_fresh=true end
finish_shopping=function(reason) buyer.done=true; done_reason=reason end
send_purchase=function(o,way,p) sent=sent+1; assert(o.item==ball and p.recipe); return true end
run_shop({card}); B.relic_focus=ball; B.relic_account=R.account
B.relic_buy(t)
assert(sent==1 and B.relic_pending and not R.observed[ball])
t=t+1; B.relic_buy(t); assert(sent==1 and not R.observed[ball])
inv={item_dc_ballista=1}; balance=0; t=t+1; B.relic_buy(t)
assert(sent==1 and R.observed[ball] and not B.relic_pending and not B.relic_focus)
-- A dispatched purchase without a verified inventory result never marks progress or retries blindly.
widget:Set(ball,false); t=t+1; R.sync()
inv={item_dc_enchanted_quiver=1,item_dragon_lance=1}; balance=1800
B.relic_focus=ball; buyer={done=false,next=0,skip={}}
B.relic_buy(t); assert(sent==2 and B.relic_pending)
balance=0; t=t+4; B.relic_buy(t)
assert(sent==2 and buyer.done and not R.observed[ball] and not B.relic_pending)
-- Paid rerolls cannot consume the reserve. Free rerolls are bounded and confirmed by shop change.
inv={}; balance=1000; B.relic_focus=nil; buyer={done=false,next=0,skip={}}
run_shop({}); shop.specials.reroll_ready=true; shop.specials.reroll=100
B.relic_buy(t); assert(rerolls==0 and buyer.done)
buyer={done=false,next=0,skip={}}; shop.specials.reroll=0; B.relic_rerolls=0
B.relic_buy(t); assert(rerolls==1 and B.relic_pending.kind=="reroll")
sig_shop="changed"; t=t+1; B.relic_buy(t); assert(not B.relic_pending)
B.relic_rerolls=6; t=t+1; B.relic_buy(t); assert(rerolls==1 and buyer.done)
print("Relic runtime and shop integration tests passed")
'''


def run(original: Path, lua: str = "lua") -> None:
    source=original.read_bytes()
    planner=Path(__file__).with_name("relic_achievement.lua").read_text(encoding="utf-8")
    patched=integrate(source,planner)
    try:
        integrate(source+b"\n",planner)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected source accepted")
    src=source.decode("utf-8")
    start=src.index('local ITEM_DATA = {')
    data=src[start:src.index('\n}',start)+2]
    start=src.index('__loaders["assets.dc_item_ids"] = function()')
    ids=src[start:src.index('\nend',start)+4]
    prefix='''local __loaders,__loaded={},{}
local function __require(n) if not __loaded[n] then __loaded[n]=__loaders[n]() end; return __loaded[n] end
'''
    init='\nlocal ITEM_IDS=__require("assets.dc_item_ids")\nlocal B={}\nlocal shop\nlocal function pick_key(o) return (o.item or "?")..":"..tostring(o.slot or o.index or 0) end\n'
    harness=prefix+ids+'\n'+data+'\n__loaders["assets.dc_relic_achievement"]=function()\n'+planner+'\nend\n'+RUNTIME+init+SHOP+HARNESS
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/"patched.lua"
        target.write_text(patched,encoding="utf-8")
        tests=Path(tmp)/"harness.lua"
        tests.write_text(harness,encoding="utf-8")
        subprocess.run([lua,"-e",f"assert(loadfile({str(target)!r}))"],check=True)
        subprocess.run([lua,str(tests)],check=True)


if __name__=="__main__":
    run(Path(sys.argv[1]),os.environ.get("LUA","lua"))
