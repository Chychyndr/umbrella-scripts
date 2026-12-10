-- Dark Carnival achievement planner; independent of the Umbrella runtime.
-- Item identifiers checked against supplied Dark Carnival v2.4.2 (author unverified).
-- Pool reference: https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/relikvii
local M = {}
local heroes = {"lina", "kez", "dark_seer"}
local pools = {
    lina = {
        "item_dc_ballista", "item_dc_devils_will", "item_dc_elven_tunic",
        "item_dc_force_boots", "item_dc_khanda", "item_dc_paladin_sword",
        "item_dc_spell_prism", "item_dc_telescope", "item_dc_timeless_relic",
        "item_dc_vambrace", "item_necronomicon_4", "item_slippers_of_the_abyss",
        "item_treads_of_ermacor", "item_wand_of_the_brine",
    },
    kez = {
        "item_dc_penta_edged_sword", "item_dc_princes_knife", "item_watchers_gaze",
        "item_dc_elven_tunic", "item_dc_paladin_sword", "item_dc_spell_prism",
        "item_dc_vambrace", "item_slippers_of_the_abyss", "item_treads_of_ermacor",
    },
    dark_seer = {
        "item_dc_giants_ring", "item_dc_havoc_hammer", "item_dc_minotaur_horn",
        "item_dc_trickster_cloak", "item_dc_force_boots", "item_dc_paladin_sword",
        "item_dc_spell_prism", "item_dc_timeless_relic", "item_dc_vambrace",
        "item_necronomicon_4", "item_wand_of_the_brine",
    },
}
local catalog, all = {}, {}
for _, hero in ipairs(heroes) do
    for _, item in ipairs(pools[hero]) do
        if not catalog[item] then
            catalog[item] = true
            all[#all + 1] = item
        end
    end
end
assert(#all == 21)

-- The caller owns persistence and must scope the saved state to the account.
function M.new(saved)
    saved = type(saved) == "table" and saved or {}
    local state = {confirmed = {}, cursor = 1}
    if type(saved.cursor) == "number" and saved.cursor % 1 == 0
        and saved.cursor >= 1 and saved.cursor <= #heroes then
        state.cursor = saved.cursor
    end
    if type(saved.confirmed) == "table" then
        for item, value in pairs(saved.confirmed) do
            if catalog[item] and value == true then state.confirmed[item] = true end
        end
    end
    return state
end

-- Only call after an authoritative achievement update or manual verification.
-- Inventory observation, purchase dispatch and match completion alone are insufficient.
function M.confirm(state, item)
    if not catalog[item] or state.confirmed[item] then return false end
    state.confirmed[item] = true
    return true
end

function M.progress(state)
    local n = 0
    for _, item in ipairs(all) do
        if state.confirmed[item] then n = n + 1 end
    end
    return n, #all
end

function M.remaining(state, hero)
    local result = {}
    local source = hero and (pools[hero] or {}) or all
    for _, item in ipairs(source) do
        if not state.confirmed[item] then result[#result + 1] = item end
    end
    return result
end

-- Return eligible heroes in circular order. available=nil means unknown;
-- otherwise it is a set of explicitly available heroes.
function M.hero_order(state, available)
    local result = {}
    for offset = 0, #heroes - 1 do
        local hero = heroes[(state.cursor + offset - 1) % #heroes + 1]
        if (available == nil or available[hero] == true)
            and #M.remaining(state, hero) > 0 then
            result[#result + 1] = hero
        end
    end
    return result
end

-- Advance once after a genuinely completed match, using the actual played hero.
function M.finish_match(state, played_hero)
    for i, hero in ipairs(heroes) do
        if played_hero == hero then
            state.cursor = i % #heroes + 1
            return true
        end
    end
    return false
end

local function copy_counts(counts)
    local result = {}
    for item, n in pairs(counts or {}) do
        if type(n) == "number" and n > 0 then result[item] = math.floor(n) end
    end
    return result
end

-- ITEM_DATA-style recipe table: entries have a parts array. Inventory counts
-- are consumed in the simulation so duplicated components are not undercounted.
-- Return the currently missing subtree, plus how many owned pieces it uses.
function M.requirements(target, recipes, counts)
    local stock, missing, used, path = copy_counts(counts), {}, 0, {}
    local function visit(item, root)
        if path[item] then return false end
        if not root and (stock[item] or 0) > 0 then
            stock[item] = stock[item] - 1
            used = used + 1
            return true
        end
        missing[item] = (missing[item] or 0) + 1
        local recipe = recipes[item]
        if recipe and type(recipe.parts) == "table" then
            path[item] = true
            for _, part in ipairs(recipe.parts) do
                if not visit(part, false) then return false end
            end
            path[item] = nil
        end
        return true
    end
    if not catalog[target] or not recipes[target] or not recipes[target].parts then
        return nil, 0
    end
    if not visit(target, true) then return nil, 0 end
    return missing, used
end

-- Prefer an in-progress target, then a cheap target with an available next
-- component. Keep the chosen target stable across shops via the caller.
-- offers is an optional set of currently obtainable item identifiers.
function M.choose_target(state, hero, recipes, counts, offers, current)
    local best, best_score
    for _, item in ipairs(M.remaining(state, hero)) do
        local missing, used = M.requirements(item, recipes, counts)
        if missing then
            if item == current then return item end
            local visible = 0
            for part in pairs(missing) do
                if part ~= item and offers and offers[part] then visible = 1 end
            end
            local cost = tonumber(recipes[item].c) or 10000
            local score = used * 100000 + visible * 10000 - cost
            if not best or score > best_score then best, best_score = item, score end
        end
    end
    return best
end

-- Classify a proposed action before any gold/slot-changing operation.
-- A final item is accepted only as an explicit recipe craft (or verified
-- component assembly); a ready-made final item is deliberately not pursued.
function M.priority(target, item, kind, recipes, counts)
    local missing = M.requirements(target, recipes, counts)
    if not missing or not missing[item] then return 0 end
    if item == target then
        if kind == "craft" or kind == "assembly" then return 3 end
        return 0
    end
    if kind == "craft" then return 2 end
    if kind == "component" or kind == "purchase" or kind == "assembly" then return 1 end
    return 0
end

return M
