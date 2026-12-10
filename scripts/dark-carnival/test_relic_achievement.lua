local M = dofile("scripts/dark-carnival/relic_achievement.lua")
local s = M.new()
local n, total = M.progress(s)
assert(n == 0 and total == 21)
assert(#M.remaining(s) == 21)
assert(#M.remaining(s, "lina") == 14)
assert(table.concat(M.hero_order(s), ",") == "lina,kez,dark_seer")
assert(M.finish_match(s, "lina"))
assert(table.concat(M.hero_order(s), ",") == "kez,dark_seer,lina")
assert(M.finish_match(s, "kez"))
assert(M.hero_order(s)[1] == "dark_seer")
assert(M.finish_match(s, "dark_seer"))
assert(M.hero_order(s)[1] == "lina")
assert(M.hero_order(s, {kez=true})[1] == "kez")
assert(not M.confirm(s, "item_dc_trident"))
assert(not M.confirm(s, "item_dc_grove_bow"))
assert(M.confirm(s, "item_dc_vambrace"))
assert(not M.confirm(s, "item_dc_vambrace"))
assert(M.progress(M.new(s)) == 1)
local target = "item_treads_of_ermacor"
local vambrace = "item_dc_vambrace"
local recipes = {
    [target] = {c=5400, parts={"item_power_treads", vambrace, "item_recipe_treads_of_ermacor"}},
    [vambrace] = {c=2000, parts={"item_bracer", "item_bracer", "item_recipe_dc_vambrace"}},
}
local stock = {item_bracer=1}
local missing, used = M.requirements(target, recipes, stock)
assert(used == 1 and missing.item_bracer == 1)
assert(missing[vambrace] == 1 and stock.item_bracer == 1)
assert(M.priority(target, "item_bracer", "component", recipes, stock) == 1)
assert(M.priority(target, vambrace, "craft", recipes, stock) == 2)
assert(M.priority(target, target, "craft", recipes, stock) == 3)
assert(M.priority(target, target, "prebuilt", recipes, stock) == 0)
assert(M.priority(target, "item_dc_trident", "purchase", recipes, stock) == 0)
assert(M.choose_target(s, "lina", recipes, stock, nil, nil) == target)
missing = M.requirements(target, recipes, {[vambrace]=1})
assert(not missing[vambrace] and not missing.item_bracer)
assert(M.requirements(target, {[target]={parts={target}}}, {}) == nil)
for _, item in ipairs(M.remaining(s, "lina")) do assert(M.confirm(s, item)) end
assert(M.hero_order(s)[1] == "kez")
for _, item in ipairs(M.remaining(s)) do assert(M.confirm(s, item)) end
n,total = M.progress(s)
assert(n == 21 and total == 21 and #M.hero_order(s) == 0)
assert(M.new({cursor=99}).cursor == 1)
print("Relic achievement planner tests passed")
