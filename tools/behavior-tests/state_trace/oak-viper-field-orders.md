# Original Oak Viper field orders

Two fresh original Alien Crossfire processes used the same protected `OAK081.SAV` from the [late Workshop rename and reload](oak-shard-rover-rename-save.md). Both began in MY3211 with Pause at End of Turn enabled. Oak Viper is the completed Gaian design 72. Its operating unit is slot 1786, held at Resplendent Oak `(4,38)` with home city 36 and movement spent 0.

The original city context offers **Activate Units Here** `[529,334,782,354]`. The picker focuses **Green Oak Viper** by default. OK `[211,459,508,479]` clears Hold and selects the unit. One west input takes it to `(2,38)` and spends 3 movement units. The original HUD paints `OAK VIPER` at `[44,642,100,653]`. The move changes `MOVES: 2` to `MOVES: 1` at `[15,698,61,707]`.

| Original action | Measured control | Oak Viper’s next sampled state |
| --- | --- | --- |
| Hold This Position | `[140,401,418,421]` | Order 2, selection cleared, tile `(2,38)`, movement spent 3 |
| Activate Units Here, then picker OK | `[433,374,686,394]`, `[211,439,508,459]` | Order 0, selected slot 1786, same tile and movement |
| Sentry/Board Transport | `[140,341,418,361]` | Order 1, selection cleared, same tile and movement |
| Activate Units Here, then picker OK | `[433,374,686,394]`, `[211,439,508,459]` | Order 0, selected slot 1786, same tile and movement |

Hold and Sentry each close the Action submenu and leave the main menu open. At `(2,38)`, the context picker contains Oak Viper and the already-held Gaian Recon Tank 192. Oak Viper starts focused in both field pickers. Confirming it leaves the Recon Tank’s sampled native record unchanged. The sampled menus have no command labeled `WAKE`. The Action submenu shows `ACTIVATE (MOVE NOW)` on the active actor, and this route uses the separate `ACTIVATE UNITS HERE` context control.

All seven sampled faction slots, 37 city records, 1,915 other units, their native locations, and the 1,600-tile map remain unchanged across the actions. Oak’s active project is still 72 with 9 minerals and an empty waiting queue. The two recordings match at 19 measured native and viewport checkpoints with 18 original inputs each. Both processes keep the source mounted read-only and use no Save Game or turn advance input. Later-turn Sentry behavior and boarding are outside this trace.

[Normalized original evidence](original-campaign-observations/gaian-oak-original-viper-field-orders.json) · [Asset-free verifier](../test_oak_viper_field_orders_reference.py)
