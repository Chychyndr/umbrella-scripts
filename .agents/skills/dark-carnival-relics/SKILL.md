---
name: dark-carnival-relics
description: Develop and test the Dark Carnival Act 2 achievement mode for crafting all 21 antiques using Lina, Kez and Dark Seer.
---

# Dark Carnival — 21 relics

Use this skill when working on the "Craft every relic" achievement, automatic hero selection, the shop, and progress persistence. The target source file was provided by the user: dark_carnivalv2.4.2.lua. The original author is unknown; the owner of the update repository and the script author may be different people.

Sources:
- [UCzone API v2.0](https://uczone.gitbook.io/api-v2.0) — API.
- [Relic list and hero pools](https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/relikvii) — checked on 2026-12-09; community source, requires in-game verification.
- [Planner](../../../scripts/dark-carnival/relic_achievement.lua) — list of 21 items and their availability by hero.
- [Integration](../../../scripts/dark-carnival/integrate_relics.py) — builds a local Lua variant from the exact SHA-256-pinned 2.4.2 version.

## Behavior

A separate Relic Achievement toggle in Hero Select, disabled by default. Rotate through Lina → Kez → Dark Seer, skipping heroes with no remaining targets; do not select other heroes in achievement mode. Advance the rotation once per actually completed match, using its match ID. At a local count of 21/21, stop automatic hero selection and automatic ready-up. The user must disable external Auto-Search manually; no verified API for controlling it is available.

Count Vambrace separately; Trident is not a target. Do not confuse achievement relics with item_dark_carnival_relic_* souvenirs. Crafting via the recipe is essential. A previously confirmed relic may be a component of another target, such as Vambrace for Treads of Ermacor.

Store confirmed and observed progress separately per Steam account in Config. Relics Collected is an editable local estimate that should be compared with the in-game achievement. Automatically record only the appearance of the expected result after a crafting action. Sending a request, buying a completed target item, or finishing a match does not by itself count as success. No reliable achievement confirmation API is currently known.

Prioritize one outstanding relic and its components; account for price, component quantities, occupied slots, and hero availability. Reject unrelated purchases, sales, and unknown recipes. Check Vambrace alternatives and the Dagon recipe chain. Limit free shop rerolls; allow paid rerolls only when enough gold remains for the relic, at most once per visit. Do not blindly repeat actions after confirmation is lost. Preserve normal mode when the toggle is disabled; the original auto-updater is disabled in the local build to prevent overwriting it.

## Build and testing

From the repository root, using the original file provided by the user:

```powershell
uv run --no-project python scripts/dark-carnival/integrate_relics.py ORIGINAL.lua dark_carnival_relics.lua
lua scripts/dark-carnival/test_relic_achievement.lua
uv run --no-project python scripts/dark-carnival/test_relic_integration.py ORIGINAL.lua
```

Tests require Lua 5.3+; the LUA environment variable can specify the interpreter path. Install only one Lua variant (remove the original from scripts). Enable Self-Play, Build Helper, Auto Pick, and Relic Achievement; mark previously credited items in Relics Collected.

As of 2026-12-09, the original and modified Lua files passed syntax checks in Lua 5.4, and the unit and mock API tests passed. Real matches, actual achievement credit, card and recipe names, and the stability of the in-game purchasing logic have yet to be verified. Do not merge the PR as verified before in-game testing.
