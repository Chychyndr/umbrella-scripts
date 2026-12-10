"""Build a local Dark Carnival 2.4.2 relic-mode variant without redistributing upstream."""
from pathlib import Path
import hashlib
import sys

SOURCE_SHA = "da5e2ad51a1a349a742c2fa93726c4a67e396b3988f9c06b4be8bb2ff5832b34"
RUNTIME = r'''
__loaders["assets.dc_relic_runtime"] = function()
    local M = __require("assets.dc_relic_achievement")
    local R = {M = M, config = "dc_relic_achievement"}
    local catalog = M.remaining(M.new())
    function R.mount(group)
        R.switch = group:Find("Relic Achievement") or group:Switch("Relic Achievement", false)
        R.switch:ForceLocalization("Relic Achievement / 21 Relics")
        local items = {}
        for _, name in ipairs(catalog) do
            items[#items+1] = {name, "", false}
        end
        R.list = group:Find("Relics Collected") or group:MultiSelect("Relics Collected", items, false)
        R.list:ToolTip("Local estimate, verify against the in-game achievement; edit the checks if needed.")
    end
    function R.enabled()
        return R.switch and R.switch:Get() == true
    end
    local function read_set(key)
        local result = {}
        for name in Config.ReadString(R.config, key, ""):gmatch("[^,]+") do result[name] = true end
        return M.new({confirmed=result}).confirmed
    end
    local function encode(set)
        local names = {}
        for _, name in ipairs(catalog) do if set[name] then names[#names+1] = name end end
        return table.concat(names, ","), names
    end
    function R.rebuild()
        local combined = {}
        for _, name in ipairs(catalog) do combined[name] = R.confirmed[name] or R.observed[name] end
        R.plan = M.new({confirmed=combined, cursor=R.plan and R.plan.cursor or 1})
    end
    function R.save()
        Config.WriteString(R.config, R.account .. ":confirmed", (encode(R.confirmed)))
        Config.WriteString(R.config, R.account .. ":observed", (encode(R.observed)))
        Config.WriteInt(R.config, R.account .. ":cursor", R.plan.cursor)
    end
    function R.sync()
        if not R.list then return nil end
        local t=os.clock()
        if R.next_sync and t<R.next_sync then return R.plan end
        R.next_sync=t+0.25
        local ok, raw = pcall(function() return GC.GetSteamID() end)
        local id = ok and tostring(raw) or ""
        if not id:match("^%d+$") or #id ~= 17 or id == "76561197960265728" then
            R.account, R.plan = nil, nil
            R.list:Disabled(true)
            return nil
        end
        if R.account ~= id then
            R.account = id
            R.confirmed = read_set(id .. ":confirmed")
            R.observed = read_set(id .. ":observed")
            R.plan = M.new({cursor=Config.ReadInt(R.config, id .. ":cursor", 1)})
            R.rebuild()
            local _, checked = encode(R.plan.confirmed)
            R.list:Set(checked)
            R.list:Disabled(false)
        end
        local changed = false
        for _, name in ipairs(catalog) do
            local checked = R.list:Get(name) == true
            local prior = R.plan.confirmed[name] == true
            if checked ~= prior then
                R.confirmed[name] = checked or nil
                R.observed[name] = nil
                changed = true
            end
        end
        if changed then R.rebuild(); R.save() end
        return R.plan
    end
    function R.observe(name)
        if not R.sync() or R.plan.confirmed[name] then return end
        local valid = false
        for _, item in ipairs(catalog) do if item == name then valid = true; break end end
        if not valid then return end
        R.observed[name] = true
        R.rebuild()
        R.save()
        R.list:Set(name, true)
        local n, total = M.progress(R.plan)
        Log.Write(string.format("[Relics] Assembled %s; local estimate %d/%d (verify achievement)", name, n, total))
    end
    function R.finish(hero, match_id)
        if not R.sync() or not match_id or tostring(match_id) == "0" then return end
        local key, mid = R.account .. ":last_match", tostring(match_id)
        if Config.ReadString(R.config, key, "") == mid then return end
        if M.finish_match(R.plan, hero) then
            R.save()
            Config.WriteString(R.config, key, mid)
        end
    end
    return R
end
'''

SHOP = r'''
-- Separate achievement buyer: no normal build, sales, scrolls or unrelated offers.
function B.relic_recipes(counts, alternative)
    local recipes = setmetatable({}, {__index=ITEM_DATA})
    for i=2,5 do
        local name = "item_dagon_" .. i
        recipes[name] = {c=ITEM_DATA[name].c, parts={i==2 and "item_dagon" or "item_dagon_" .. (i-1), "item_recipe_dagon_" .. i}}
    end
    if alternative then
        recipes.item_dc_vambrace = {c=ITEM_DATA.item_dc_vambrace.c, parts={alternative, alternative, "item_recipe_dc_vambrace"}}
    end
    return recipes
end

function B.relic_rows_match(offer, recipe)
    if not recipe or not recipe.parts or #offer.parts ~= #recipe.parts then return false end
    local expected = {}
    for _, name in ipairs(recipe.parts) do expected[name]=(expected[name] or 0)+1 end
    for _, row in ipairs(offer.parts) do
        if not row.item or not expected[row.item] or expected[row.item] == 0 then return false end
        expected[row.item] = expected[row.item]-1
    end
    return true
end

function B.relic_next_part(offer, counts, money)
    local stock, remaining, chosen, owned = {}, 0, nil, 0
    for name,n in pairs(counts) do stock[name]=n end
    for _, row in ipairs(offer.parts) do
        if not row.item or not ITEM_IDS[row.item] or row.index == nil then return nil end
        if row.owned then
            if row.recipe or (stock[row.item] or 0) < 1 then return nil end
            stock[row.item]=stock[row.item]-1
            owned=owned+1
        else
            remaining=remaining+1
        end
    end
    for _, row in ipairs(offer.parts) do
        if not row.owned then
            if not row.recipe and (stock[row.item] or 0)>0 then return nil end -- stale UI
            if not row.disabled and type(row.price)=="number" and row.price>=0 and row.price<=money
                and (not row.recipe or remaining==1) then
                if not chosen or row.price<chosen.price then chosen=row end
            end
        end
    end
    if not chosen or not B.slots_can_fit(offer) then return nil end
    if not chosen.recipe and B.free_total_slots()==0 and not (remaining==1 and owned>0) then return nil end
    return chosen, remaining==1 and owned>0
end

function B.relic_ready(recipe, counts, price)
    if not recipe or not recipe.parts or #recipe.parts<2 then return false end
    local used, has_recipe = {}, false
    for _, name in ipairs(recipe.parts) do
        if name:find("^item_recipe_") then has_recipe=true
        else
            used[name]=(used[name] or 0)+1
            if (counts[name] or 0)<used[name] then return false end
        end
    end
    return (has_recipe and price>0) or (not has_recipe and price==0)
end

function B.relic_choose(state, hero, counts, money, focus, skip)
    local best, score, pin
    local targets = B.relic.M.remaining(state, hero)
    for _, target in ipairs(targets) do
        if not focus or target==focus then
            for _, alt in ipairs({"item_bracer", "item_null_talisman", "item_wraith_band"}) do
                local recipes=B.relic_recipes(counts, alt)
                local missing, used=B.relic.M.requirements(target, recipes, counts)
                if missing then
                    for _, cr in ipairs(shop.specials.crafts or {}) do
                        local key=pick_key(cr)
                        local price=cr.price
                        if missing[cr.item] and cr.identified and not cr.synthetic and not cr.unknown_craft and not skip[key]
                            and type(price)=="number" and price>=0 and price<=money and B.relic_ready(recipes[cr.item],counts,price) then
                            local rank=1000000+used*10000+(cr.item==target and 100000 or 0)-price
                            if not best or rank>score then best,score={offer=cr,target=target,finish=true,key=key},rank end
                        end
                    end
                    for _, o in ipairs(shop.offers or {}) do
                        if o.item and o.slot~=nil and missing[o.item] and not o.item:find("^item_recipe_") then
                            local is_craft=B.relic_rows_match(o,recipes[o.item])
                            local is_component=o.item~=target and #o.parts==1 and o.parts[1].item==o.item and not o.parts[1].recipe
                            if is_craft or is_component then
                                if o.item==target and is_craft and not pin then
                                    local next_row=B.relic_next_part(o,counts,math.huge)
                                    if next_row and not skip[pick_key(o)..":"..next_row.index] then pin={offer=o,target=target} end
                                end
                                local part,last=B.relic_next_part(o,counts,money)
                                if part then
                                    local key=pick_key(o)..":"..part.index
                                    if not skip[key] then
                                        local rank=used*10000+(o.item==target and 100000 or 0)+(last and 100000 or 0)-part.price
                                        if not best or rank>score then best,score={offer=o,part=part,target=target,finish=is_craft and last,key=key},rank end
                                    end
                                end
                            end
                        end
                    end
                end
            end
        end
    end
    return best,pin
end

function B.relic_buy(t)
    local R=B.relic
    local state=R.sync()
    if buyer.done or t<buyer.next then return end
    if not state then finish_shopping("achievement: account unavailable"); return end
    if B.relic_account~=R.account then
        B.relic_account=R.account
        B.relic_pending,B.relic_focus=nil,nil
    end
    buyer.next=t+0.65
    local shared=__require("assets.dc_shared")
    shared.shop_active_at=t
    shop.relic_fresh=false
    force_read_shop(t)
    if not shop.relic_fresh then return end
    local money=shop.money
    local pending=B.relic_pending
    if pending then
        if pending.kind=="reroll" then
            if B.shop_signature()~=pending.signature then B.relic_pending=nil; buyer.skip={}; return end
        else
            local increase=B.count_owned(pending.item)>pending.before
            if pending.finish and increase then
                R.observe(pending.item)
                B.relic_pending=nil
                if pending.item==B.relic_focus then B.relic_focus=nil end
                return
            end
            if not pending.finish and increase then B.relic_pending=nil; return end
        end
        if t<pending.deadline then return end
        B.relic_pending=nil
        buyer.skip[pending.key]=true
        if pending.kind=="reroll" or money<pending.money or B.inv_signature()~=pending.inventory then
            finish_shopping("achievement: action not verified")
        end
        return
    end
    local hero=hero_key()
    local remaining=R.M.remaining(state,hero)
    if #remaining==0 then finish_shopping("achievement: no remaining relics for hero"); return end
    local focus=B.relic_focus
    local valid=false
    for _,name in ipairs(remaining) do if name==focus then valid=true end end
    if not valid then focus=nil; B.relic_focus=nil end
    local action,pin=B.relic_choose(state,hero,shop.counts,money,focus,buyer.skip)
    if not action and not pin and focus then
        local _,used=R.M.requirements(focus,B.relic_recipes(shop.counts),shop.counts)
        local _,a=R.M.requirements(focus,B.relic_recipes(shop.counts,"item_null_talisman"),shop.counts)
        local _,b=R.M.requirements(focus,B.relic_recipes(shop.counts,"item_wraith_band"),shop.counts)
        if math.max(used,a,b)==0 then
            B.relic_focus=nil
            action,pin=B.relic_choose(state,hero,shop.counts,money,nil,buyer.skip)
        end
    end
    if action then
        B.relic_focus=action.target
        local o=action.offer
        local item=action.finish and o.item or (action.part and action.part.item or o.item)
        local sig=B.inv_signature()
        local p={item=item,before=B.count_owned(item),finish=action.finish,signature=sig,inventory=sig,money=money,key=action.key,deadline=t+3}
        local ok=send_purchase(o,1,action.part)
        if ok then B.relic_pending=p else buyer.skip[action.key]=true end
        return
    end
    if pin then
        B.relic_focus=pin.target
        local o=pin.offer
        local key="pin:"..pick_key(o)
        if ui.auto_pin and ui.auto_pin:Get() and not o.pinned and not buyer.skip[key] then
            buyer.skip[key]=true
            B.send_lock_item(o.slot,o.item,true)
            return
        end
        finish_shopping("achievement: saving for "..pin.target)
        return
    end
    local sp=shop.specials
    local cost=sp.reroll
    local reserve=focus and ITEM_DATA[focus].c or math.huge
    if not focus then for _,name in ipairs(remaining) do reserve=math.min(reserve,ITEM_DATA[name].c) end end
    local free=cost==0 and (B.relic_rerolls or 0)<6
    local paid=type(cost)=="number" and cost>0 and money-cost>=reserve and not B.relic_paid
    if ui.auto_reroll and ui.auto_reroll:Get() and sp.reroll_ready and (free or paid) then
        if free then B.relic_rerolls=(B.relic_rerolls or 0)+1 else B.relic_paid=true end
        local sig=B.shop_signature()
        if B.trigger_reroll(1) then
            B.relic_pending={kind="reroll",signature=sig,inventory=B.inv_signature(),money=money,key="reroll",deadline=t+3}
            return
        end
    end
    finish_shopping("achievement: no needed offer")
end
'''


def integrate(source: bytes, planner: str) -> str:
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("Unsupported upstream source: expected the supplied Dark Carnival 2.4.2 SHA-256")
    text = source.decode("utf-8")

    def replace(old: str, new: str) -> None:
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(f"Expected exactly one patch anchor: {old[:80]!r}")
        text = text.replace(old, new, 1)

    replace('__loaders["assets.dc_net"] = function()', '__loaders["assets.dc_relic_achievement"] = function()\n' + planner + '\nend\n' + RUNTIME + '\n__loaders["assets.dc_net"] = function()')
    replace('local pick_group = group("Hero Select", S.pick)', 'local pick_group = group("Hero Select", S.pick)\nlocal R = __require("assets.dc_relic_runtime")\nR.mount(pick_group)')
    replace('for pass = 1, 2 do\n\t\tfor _, name in ipairs(order) do', 'for pass = 1, ((R.enabled() and gc.known) and 1 or 2) do\n\t\tfor _, name in ipairs(order) do')
    replace('local function upgrade_step()\n', 'local function upgrade_step()\n\tif R.enabled() and (not R.sync() or #R.M.hero_order(R.plan)==0) then return end\n')
    replace('local function hero_order()\n', 'local function hero_order()\n\tif R.enabled() then\n\t\tlocal state=R.sync()\n\t\treturn state and R.M.hero_order(state) or {}\n\tend\n')
    replace('post.saw_in_progress = false\n\tpost.saw_zero_end_time', 'post.saw_in_progress = false\n\tpost.relic_hero, post.relic_account = nil, nil\n\tpost.saw_zero_end_time')
    replace('function autoplay.OnFrame()\n\tlocal t = now()', 'function autoplay.OnFrame()\n\tlocal t = now()\n\tR.sync()')
    replace('if state == STATE_GAME_IN_PROGRESS then\n\t\t\tif not post.saw_in_progress', 'if state == STATE_GAME_IN_PROGRESS then\n\t\t\tif R.enabled() then\n\t\t\t\tlocal h=Heroes.GetLocal()\n\t\t\t\tif h and R.plan then post.relic_hero=NPC.GetUnitName(h):gsub("^npc_dota_hero_", ""); post.relic_account=R.account end\n\t\t\tend\n\t\t\tif not post.saw_in_progress')
    replace('\t\t-- Fast post-game disconnect (ONLY', '\t\tif R.enabled() and post.saw_in_progress and post.relic_hero and post.relic_account==R.account and state==STATE_POST_GAME then\n\t\t\tR.finish(post.relic_hero,post.match_id)\n\t\tend\n\t\t-- Fast post-game disconnect (ONLY')
    replace('if ui.ready:Get() and selected_hero_id() > 0 then', 'if ui.ready:Get() and selected_hero_id() > 0 and (not R.enabled() or (R.sync() and #R.M.hero_order(R.plan)>0)) then')
    replace('local B = {} -- forward declaration so net handlers, read_craftable_specials & refresh_shop can access B at runtime', 'local B = {} -- forward declaration so net handlers, read_craftable_specials & refresh_shop can access B at runtime\nB.relic = __require("assets.dc_relic_runtime")')
    replace('unknown_craft = unknown_craft,\n\t\t\tprice = cb.price,', 'unknown_craft = unknown_craft,\n\t\t\tidentified = cb.hint_item == item_name,\n\t\t\tprice = cb.price,')
    replace('local picked, left, lam = plan_shop(options, shop.money, state)\n\tshop.offers', 'local picked, left, lam\n\tif B.relic.enabled() then\n\t\tpicked,left,lam={},shop.money,0\n\t\tshop.save_target=nil\n\telse\n\t\tpicked,left,lam=plan_shop(options,shop.money,state)\n\tend\n\tshop.relic_fresh=true\n\tshop.offers')
    replace('local function auto_buy()\n\tlocal t = os.clock()', SHOP + '\nlocal function auto_buy()\n\tlocal t = os.clock()\n\tif B.relic.enabled() then B.relic_buy(t); return end')
    replace('\tif buyer.socket then socket_step() end\n\tlocal buying', '\tlocal mode=B.relic.enabled() == true\n\tif B.relic_mode~=mode then\n\t\tB.relic_mode=mode\n\t\tbuyer.visit, buyer.active, buyer.socket, buyer.gold=nil,nil,nil,nil\n\t\tB.relic_pending,B.relic_focus=nil,nil\n\tend\n\tif buyer.socket then socket_step() end\n\tlocal buying')
    replace('\t\t\tbuyer.visit, buyer.done, buyer.gold, buyer.key, buyer.misses, buyer.way, buyer.skip = dialog.opened, false, nil, nil, 0, 1, {}', '\t\t\tB.relic_pending,B.relic_rerolls,B.relic_paid=nil,0,false\n\t\t\tbuyer.visit, buyer.done, buyer.gold, buyer.key, buyer.misses, buyer.way, buyer.skip = dialog.opened, false, nil, nil, 0, 1, {}')
    replace('function build.OnGameEnd()\n', 'function build.OnGameEnd()\n\tB.relic_pending,B.relic_focus,B.relic_rerolls,B.relic_paid=nil,nil,0,false\n')
    replace('ui.button:SetCallback(function() UPD.act(UPD.action()) end)', 'ui.auto:Set(false)\nui.auto:Disabled(true)\nui.button:Disabled(true)\nui.status:ForceLocalization("Local relic variant: upstream updater disabled")')
    replace('function updater.OnUpdate()\n\tUPD.tick()\nend', 'function updater.OnUpdate() end')
    replace('function updater.OnUpdateEx()\n\tUPD.tick()\nend', 'function updater.OnUpdateEx() end')
    return text


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python integrate_relics.py ORIGINAL.lua OUTPUT.lua")
    original, output = map(Path, sys.argv[1:])
    if original.resolve() == output.resolve():
        raise SystemExit("Output must be a different file")
    if output.exists():
        raise SystemExit("Output already exists; choose a fresh path")
    planner = Path(__file__).with_name("relic_achievement.lua").read_text(encoding="utf-8")
    output.write_text(integrate(original.read_bytes(), planner), encoding="utf-8")
