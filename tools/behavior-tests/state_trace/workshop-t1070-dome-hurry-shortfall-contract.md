# Original TRACE1070 Habitation Dome Hurry at zero reserves

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the first five [Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth has Habitation Dome as project `-25`, zero mineral stock, zero mineral surplus, and zero energy credits. The original paints `No Minerals` in the active production panel.

The original Hurry button `[139, 736, 237, 756]` opens the Operations Director quote via a click at `[187, 747]`. The quote asks 512 energy credits to complete Habitation Dome rapidly and shows zero energy credits in reserve. The visible selector has Never mind highlighted and Make partial payment unselected. The dialog offers no full-payment row in this state. The trace observes the partial-payment row as painted and leaves its selection and submission untested.

| Original element | Measured physical bounds |
|---|---|
| Operations Director dialog inset | `[200, 300, 823, 469]` |
| Quote first and second lines | `[213, 340, 798, 355]` and `[213, 360, 441, 375]` |
| Never mind row | `[212, 387, 809, 407]` |
| Make partial payment row | `[212, 409, 809, 429]` |
| OK button | `[212, 439, 809, 459]` |
| Highlighted Hurry tooltip | `[104, 722, 271, 736]` |

Clicking OK at `[511, 449]` accepts the already highlighted Never mind. The city returns with the same project, same empty waiting queue, same stocks and surplus, and the same all-seven treasury values. The native modal flag moves 0 → 1 → 0. No other fields in the complete typed original world change at the sampled checkpoints. Native positions and interface bounds retain distinct coordinate spaces. Physical rectangles use top-left pixels at `1024×768` with exclusive right and bottom.

Use the protected source and launcher described by the Dome queue contract. Run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Each replay uses a fresh Wine prefix in an isolated mount and PID namespace with the exact source read-only and existing original trees hidden. Both replays stay on MY3171, use no Save command and make no payment. Raw frames, copied saves and runtime receipts remain owner-private.
