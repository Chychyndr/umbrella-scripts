---
name: dark-carnival-relics
description: Develop and test the Dark Carnival Act 2 achievement mode for crafting all 21 antiques using Lina, Kez and Dark Seer.
---

# Dark Carnival — 21 relics

Use this skill when working on the "Craft every relic" achievement, automatic hero selection, the shop, and progress persistence. The target source file was provided by the user: dark_carnivalv2.4.2.lua. The original author is unknown; the owner of the update repository and the script author may be different people.

Sources:
- [UCzone API v2.0](https://uczone.gitbook.io/api-v2.0) — API.
- [Relic list and hero pools](https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/relikvii) — checked on 2026-12-09; community source, requires in-game verification.
- [Planner](../../../scripts/dark-carnival/relic_achievement.lua) — single list of 21 items and their availability by hero.

## Behavior

A separate toggle, disabled by default. Rotate through Lina → Kez → Dark Seer, skipping unavailable heroes and heroes with no remaining targets; do not select other heroes in achievement mode. Advance the rotation once after an actually completed match. At 21/21, stop the mode and automatic search; do not start a normal match automatically.

Count Vambrace separately; Trident is not a target. Do not confuse achievement relics with item_dark_carnival_relic_* souvenirs. Crafting via the recipe is essential; buying a completed item from the shop may not count. A previously confirmed relic may be a component of another target, such as Vambrace for Treads of Ermacor.

Persist progress per account across matches and restarts. Store observed crafts and confirmed achievements separately. Without a reliable confirmation API, let the user manually mark relics; do not count sending a purchase command as success. Do not infer 21/21 solely from inventory.

## Integration into v2.4.2

1. Connect the planner to the shared assets.dc_shared context; add the toggle and confirmed relic list to the Dark Carnival menu. Use the documented API or an existing verified storage mechanism.
2. In hero_order / try_pick (around 17616 / 17893), use the planner's order only in achievement mode. Do not advance the cursor after a failed pick or a duplicate end-of-match event.
3. In plan_shop (23373), select one outstanding relic from the actual hero's pool, persist the target, and reserve gold and slots. Supply ITEM_DATA, actual item quantities, and shop offers. Check alternative Vambrace recipes, the Dagon 1–5 → Devil's Will chain, Necronomicon 1–4 → Book of the Dead, recipes with no extra cost, and components with identical names. The planner does not yet model alternative recipes.
4. Restrict ALL purchase and sale paths, including ready craft, pinned fallback, partial purchases, LTO, automatic item replacement, scrolling, and scroll selection. Reject actions unrelated to the target or consuming reserved components. Do not bypass availability, price, or physical slot checks. Do not sell reserved components. Allow life purchases only under an explicit survival policy.
5. If no suitable offers are available, choose between a free refresh, a limited paid refresh, and saving gold. Do not spend the reserve or refresh a pinned required card. If the target is impossible, allow a safe target change.
6. Log the hero, target, reason for a purchase or rejection, gold, components, and confirmation status. Ensure that the original script's automatic updater does not overwrite the local modification.

## Testing

Run from the root: lua scripts/dark-carnival/test_relic_achievement.lua (Lua 5.3+). Then test all three heroes in actual test matches, repeated purchases, full inventory, progress persistence, recipe confirmation, and stopping at 21/21. Check normal mode for regressions. Treat the implementation as a prototype until integration and in-game testing are complete.
