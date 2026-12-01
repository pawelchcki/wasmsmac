# Original TRACE1070 capital click on an Oak-worked tile

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the first five [Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth has Habitation Dome in production with zero stored minerals and paints `No Minerals`. The native city and its 21-tile radius also match the starting point of the [worker relocation case](workshop-t1070-dome-workforce-contract.md) before any relocation input.

The original capital resource panel at `[315, 98, 709, 298]` showed the shared-radius tile `(3, 37)` at viewport point `[656, 173]`. Its visible outline was `[612, 152, 703, 197]`. Native offsets and masks identify this as bit 14 in Children of Earth and bit 7 in Resplendent Oak. The capital bit was clear and Oak’s bit was set. The neighboring overlap `(3, 39)` remained visible and was only sampled as context. Coordinates use top-left pixels at `1024×768` with exclusive rectangle right and bottom.

Each original received one mouse move, left button down and left button up at `[656, 173]`. The settled view remained on Children of Earth with native modal value 0. The visible resource panel was pixel-identical before and after the click. Both masks, both workforces, both full typed resource rows, both queues and the complete typed original world matched their pre-click readings. This records no observed sharing or reassignment at this tile, with the original city and land use in this saved state.

| Original city | Worker mask | Workers | Specialists | Active project | Stored minerals | Mineral surplus |
|---|---:|---:|---:|---|---:|---:|
| Children of Earth `(0, 38)` | 8191 | 12 | 2 | Habitation Dome | 0 | 0 |
| Resplendent Oak `(4, 38)` | 447 | 7 | 5 | Stockpile Energy | 1 | 2 |

The record covers settled city paint and native state. Citizen artwork can vary between frames, and transient paint and sound were outside this sample. The replay stays on MY3171 and uses no Save command. Each run uses a fresh Wine prefix in an isolated mount and PID namespace with the exact input read-only and existing original trees hidden. Use the protected input and launcher described by the Dome queue contract, then run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Raw frames, copied saves and runtime receipts remain owner-private.
