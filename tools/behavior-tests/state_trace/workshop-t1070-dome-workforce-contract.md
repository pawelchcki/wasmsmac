# Original TRACE1070 Dome worker relocation at zero mineral surplus

Two new GOG Alien Crossfire launches use the same protected `TRACE1070.SAV` and independently replay the first five [accepted Dome queue checkpoints](workshop-t1070-dome-queue-contract.md). Children of Earth is open at native turn 1071, MY3171, with Habitation Dome active. The original population is 14, with 12 workers and two Doctors. The city has zero stored minerals and paints `002 - 002`, `+000` and `No Minerals`.

| Original input | Physical viewport point | Native tile and mask bit | Observed outcome |
|---|---|---|---|
| Release the worked Farm | `[560, 173]` | `(1, 37)`, bit 1 | Work mask 8191 → 8189. Workers 12 → 11. Doctors 2 → 3. Native intake falls from 42 to 39 nutrients and Psych rises from 4 to 6. |
| Assign the previously unworked Farm | `[560, 269]` | `(1, 41)`, bit 16 | Work mask 8189 → 73725. Workers and Doctors return to 12 and 2. Nutrient intake and Psych return to 42 and 4. |

The archive binds the native 21-tile radius and both original clicks to the physical city resource map. Paired frame measurements show the resource token removed from `[553, 160, 580, 187]` and added at `[553, 256, 580, 283]`. The Doctor portraits, displayed resources, original project and resource panel locations are measured per checkpoint. Physical geometry uses top-left pixels with exclusive right and bottom at `1024×768`.

The Dome remains the active native project `-25` through the two allocations. Mineral stock and surplus stay at zero. The complete typed original worlds differ only in the capital's workforce fields. The route ends on MY3171 at its measured zero-surplus result. The scope covers the exercised tile exchange.

Use the protected original namespace and pinned inputs described by the [Dome queue contract](workshop-t1070-dome-queue-contract.md). Each replay uses a fresh Wine prefix and an isolated mount and PID namespace. The active original game trees and prior worktree are hidden. The original input and both guest save directories stay read-only. Use `compare.py record --repeat 2 --jobs 1` with the exact recorder and its `--assets`, `--wine`, `--inputs` and `--artifacts` arguments. Raw frames, copied saves and runtime receipts remain owner-private.
