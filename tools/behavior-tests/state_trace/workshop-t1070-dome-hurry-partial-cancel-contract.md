# Original TRACE1070 zero-reserve Dome partial-payment request

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the first five [Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth has Habitation Dome as project `-25`, zero mineral stock, zero mineral surplus, and zero energy credits. The original city paints `No Minerals`. The initial Hurry quote matches the [accepted default-decline case](workshop-t1070-dome-hurry-shortfall-contract.md), with 512 credits required and zero in reserve.

| Original action | Viewport point | Settled result |
|---|---|---|
| Hurry | `[187, 747]` | Operations Director quote. Never mind starts highlighted. |
| Make partial payment | `[320, 419]` | The partial row highlights and Never mind loses highlight. The original remains in the quote. |
| Quote OK | `[511, 449]` | The amount dialog shows `Enter Payment Amount (0-0)` and selects the default value `0`. |
| Amount dialog Cancel | `[665, 420]` | The city returns with the same project, same empty waiting queue, same zero mineral stock and surplus, and same all-seven treasuries. |

The original highlights Make partial payment at `[212, 409, 809, 429]`. The amount dialog inset measures `[199, 329, 825, 440]`, its selected field `[284, 370, 292, 390]`, and the selected zero glyph `[285, 374, 291, 386]`. The amount dialog OK is `[211, 410, 508, 430]` and Cancel is `[514, 410, 811, 430]`. The input range and amount controls match the prior [TRACE980 Shard Probability Rover zero-reserve observation](t980-probability-rover-apply-contract.md). This case independently records the same controls for the zero-mineral Dome facility and its different quote. Physical rectangles use top-left pixels at `1024×768` with exclusive right and bottom.

The complete typed original world varies only by the modal flag across the observed checkpoints. No amount was entered or submitted and no payment was made. Both runs stay on MY3171 and use no Save command. The scope covers the exercised zero-reserve facility request and Cancel.

Use the protected source and launcher described by the Dome queue contract. Run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Each replay uses a fresh Wine prefix in an isolated mount and PID namespace with the exact source read-only and existing original trees hidden. Raw frames, copied saves and runtime receipts remain owner-private.
