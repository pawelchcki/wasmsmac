# Original TRACE1070 two-city worker reassignment

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the first five [Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth has Habitation Dome in production with zero stored minerals. The starting worker state matches the [unchanged result of clicking the tile while Oak still worked it](workshop-t1070-dome-overlap-contract.md).

| Original action | Viewport point | Settled result |
|---|---|---|
| Next City from Children of Earth | `[744, 601]` | Resplendent Oak opens. Oak works `(3, 37)` at mask bit 7. |
| Release that tile in Oak’s resource map | `[464, 173]` | Oak mask 447 → 319 and workers 7 → 6. Neither city works the tile. |
| Previous City from Resplendent Oak | `[280, 601]` | Children of Earth opens. The tile is still free. |
| Assign the tile in the capital resource map | `[656, 173]` | Capital bit 14 sets. Its mask rises from 8191 to 24575 and workers from 12 to 13. |

Next and Previous City are genuinely highlighted after the corresponding click. Their arrow glyphs measure `[737, 586, 754, 617]` and `[271, 586, 288, 617]`. The original alphabetical-order tooltips measure `[633, 570, 858, 584]` and `[155, 570, 403, 584]`. Paired frames show the worked tile resource marker removed at `[457, 160, 484, 187]` in Oak and added at `[649, 160, 676, 187]` in the capital. The original city views retain the projected tile points, full resource panel, city names, citizens, and resource/output glyphs. Physical rectangles use top-left pixels at `1024×768` with exclusive right and bottom.

| City | Specialists | Nutrient surplus | Psych | Active project | Stored minerals | Mineral surplus |
|---|---|---|---|---|---|---|
| Resplendent Oak `(4, 38)` | 5 → 6 | 3 → 0 | 12 → 15 | Stockpile Energy | 1 | 2 |
| Children of Earth `(0, 38)` | 2 → 1 | 14 → 17 | 4 → 2 | Habitation Dome | 0 | 0 |

No prompt was present at the settled checkpoints. Both queues and all-seven faction and actor state are retained. The complete typed world changes only in the two city workforce records, one at each resource map click. The route stays on MY3171 and uses no Save command. This tests the exercised two-city sequence and samples settled paint; wider eligibility and sound are outside its scope.

Use the protected source and launcher described by the Dome queue contract. Run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Each replay uses a fresh Wine prefix in an isolated mount and PID namespace with the exact source read-only and existing original trees hidden. Raw frames, copied saves and runtime receipts remain owner-private.
