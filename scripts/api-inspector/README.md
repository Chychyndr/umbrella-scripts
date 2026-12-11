# API Inspector

A standalone, opt-in diagnostic script for local Demo Hero sessions. It does not issue game orders, alter game state, inspect opponents, or transmit data.

## Installation and manual validation

1. Copy only `api_inspector.lua` into the Umbrella `scripts` directory. Do not copy `test.lua`.
2. Open Demo Hero and locate General > Debug > API Inspector > Diagnostics. Leave both switches off initially.
3. Enable **Collect timing and event samples**. Inspect console lines prefixed with `[API Inspector]`.
4. Repeat with the game paused and with different FPS limits. Record the conditions manually; the sampling interval is 120 update callbacks, not wall-clock seconds. Each session emits at most 20 samples. Toggle off before starting again.
5. For the separate navigation allocation smoke test, enable **Run one navigation allocation test** once in Demo Hero. A successful call pair emits `grid=release_returned`. Toggle off to rearm. If creation or release fails, stop and restart the client before any further attempt.
6. Disable both switches and exit Demo Hero. Save the relevant console lines and note the client version, conditions and any errors.

The script accepts only the documented `hero_demo_main` map group. An unrecognized map prevents diagnostics; do not broaden the allowlist to public matches. Leaving the demo stops collection and requires rearming.

## Scope and limitations

- Samples raw frame count, current time, server tick, tick interval and both frame-time variants. The units and pause semantics of undocumented fields remain unverified. Missing or throwing functions are reported without repeated per-frame logs.
- Counts entity creation, NPC spawning, entity destruction and modifier update notifications during collection. No entity handles are retained or dereferenced; aggregate counts cannot establish event ordering or identifier reuse.
- Checks one navigation allocation and immediate release per activation. A returned release call is not proof of correct native memory deallocation. Lua heap size from `collectgarbage("count")` does not include native allocations; compare process memory externally if needed. No deliberate leaks, invalid handles or stress loops are used.
- Lua errors are caught where practical; native crashes are not catchable with `pcall`. Live compatibility and timing behavior remain unverified.

## Local tests

From this directory, run `lua5.4 test.lua` (or `lua test.lua` with Lua 5.4). The mock suite checks demo gating, disabled defaults, sample limits, event counts, missing/throwing timers, paired allocation and release, error lockouts and map exit. Mocks cannot validate the native API.

## References

- [Starting guide](https://uczone.gitbook.io/api-v2.0)
- [GlobalVars](https://uczone.gitbook.io/api-v2.0/game-components/game-engine/globalvars)
- [GridNav](https://uczone.gitbook.io/api-v2.0/game-components/game-engine/gridnav)
- [Callbacks](https://uczone.gitbook.io/api-v2.0/cheats-types-and-callbacks/callbacks)
- [Menu](https://uczone.gitbook.io/api-v2.0/cheats-types-and-callbacks/classes/menu)

Original diagnostic implementation based on the documented API signatures. No third-party script was incorporated.
