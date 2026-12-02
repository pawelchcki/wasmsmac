# Original TRACE1070 capital Governor enable

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the exact [Dome and Governor settings route](workshop-t1070-dome-governor-production-contract.md). Children of Earth has Habitation Dome in production with zero stored minerals, zero mineral surplus, and zero energy credits. Advanced Settings shows Manages Citizens and Specialists checked and Manages Production unchecked. Governor is inactive.

The original settings Cancel `[676, 616]` returns to Base Operations without changing the committed preference. The report Close `[636, 520]` returns to the map. Selecting the capital at `[528, 312]` opens Children of Earth. A click at `[511, 82]` on the original Governor button `[430, 73, 594, 91]` enables the Governor. Its original tooltip measures `[433, 58, 591, 72]`.

| Original capital readback | Before | After |
|---|---:|---:|
| Governor bytes | `[64, 190, 223, 0]` | `[64, 190, 223, 128]` |
| Worked tile mask | 8191 | 511 |
| Workers / Doctors | 12 / 2 | 8 / 6 |
| Nutrient intake / surplus | 42 / 14 | 30 / 2 |
| Psych | 4 | 12 |
| Painted growth estimate | 4 turns | 21 turns |

Four farms lose their capital resource markers. The paired original frames measure the removed markers at their actual city map positions.

| Native tile | Mask bit | Physical city-map projection | Removed marker bounds |
|---|---:|---|---|
| `(2, 36)` | 9 | `[608, 149]` | `[601, 136, 628, 163]` |
| `(2, 40)` | 10 | `[608, 245]` | `[601, 232, 628, 259]` |
| `(38, 40)` | 11 | `[416, 245]` | `[409, 232, 436, 259]` |
| `(38, 36)` | 12 | `[416, 149]` | `[409, 136, 436, 163]` |

The trace measures all six Doctor portraits after activation, the separate resource readback, both tested city/report surfaces and their actual inputs. The complete typed original world changes only in the capital's workforce record during activation. Resplendent Oak's separate resources and all seven treasury readings remain the same. The Dome remains project `-25` with stock and mineral surplus at zero and the waiting queue empty. This records the immediate original result on MY3171. It leaves later turns and enabled production management for separate observations. Physical rectangles use top-left pixels at `1024×768` with exclusive right and bottom.

Use the protected source and launcher described by the [Dome queue contract](workshop-t1070-dome-queue-contract.md). Run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Each replay uses a fresh Wine prefix in an isolated mount and PID namespace with the exact source read-only and existing original trees hidden. Both runs stay on MY3171 and use no Save command. Raw frames, copied saves and runtime receipts remain owner-private.
