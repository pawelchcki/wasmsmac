# Original TRACE1070 capital Governor production setting

Two fresh GOG Alien Crossfire launches reopen the same protected `TRACE1070.SAV` at MY3171, native turn 1071. Each repeats the first five [Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth has Habitation Dome in production with zero stored minerals, zero mineral surplus, and zero energy credits.

The original city closes via its OK control. The original Menu, HQ cascade and Base Operations Status open the Gaian production report. It shows Children of Earth and Resplendent Oak with Governor Off. The capital row displays Habitation Dome and `(0/128) No Minerals`. Oak shows Stockpile Energy. Clicking the capital row selects it before opening Advanced Settings.

| Original action | Viewport point | Settled result |
|---|---|---|
| Advanced Settings | `[121, 722]` | `Governor Settings for Children of Earth`. Governor active is unchecked. Manages Citizens and Specialists and Manages Production are checked. |
| Toggle Manages Production | `[194, 271]` | Only this checkbox is cleared. The capital's committed bytes remain `[65, 190, 223, 0]`. |
| Cancel and reopen | `[676, 616]` then `[121, 722]` | Manages Production returns checked. The committed bytes still match the original value. |
| Clear Manages Production again and click OK | `[194, 271]` then `[343, 616]` | The report returns with the same project and resource readings; capital bytes become `[64, 190, 223, 0]`. |
| Reopen Advanced Settings | `[121, 722]` | Manages Production is still unchecked. Governor active remains unchecked and all other original option marks match the initial view. |

The trace measures all 19 settings rows, checkbox markers, glyphs and both buttons. Settings title panel and options frame measure `[176, 139, 847, 163]` and `[179, 170, 842, 594]`. Manages Production checkbox measures `[185, 262, 203, 280]` inside its row `[206, 262, 839, 281]`. The physical production report and menu controls are captured on their own frames. Coordinates use top-left pixels at `1024×768` with exclusive rectangle right and bottom.

The record compares the complete typed original world and both cities' separately observed resources and Governor settings through the replay. Only the sampled modal flag changes in the typed world. The native capital preference change is observed independently in the city record. The original Governor remains inactive through the tested preference change, so the record covers option persistence at the zero-mineral Dome and leaves any enabled Governor production decision for a separate experiment. No Save or ordinary turn occurs.

Use the protected source and launcher described by the Dome queue contract. Run `compare.py record --repeat 2 --jobs 1` with this recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Each replay uses a fresh Wine prefix in an isolated mount and PID namespace with the exact source read-only and existing original trees hidden. Raw frames, copied saves and runtime receipts remain owner-private.
