# Original Peacekeeper Chaos Needlejet sortie and return

Two fresh pinned Alien Crossfire processes load an unchanged private `TRACE450.SAV` and advance two ordinary original rounds with the Gaian units held. The original owner-7 roster contains one matching Chaos Needlejet, design `458`, in actor slot `47`. The original already owns Doctrine: Air Power, Superstring Theory, Fusion Power and Advanced Military Algorithms. The design reads Needlejet chassis `5`, Chaos Gun weapon `5`, armor `0`, Fusion Reactor `2` and Deep Radar bit `2`. U.N. Headquarters is its native home slot `6`. The aircraft starts at another Peacekeeper base, U.N. Information Agency, slot `11` at `(12, 48)`.

| Settled original year | Aircraft tile | Native movement thirds | Native work | Native order |
| --- | --- | --- | --- | --- |
| MY2551 | `(12, 48)` | 36 | 0 | 2 |
| MY2552 | `(4, 54)` | 39 | 1 | 24 |
| MY2553 | `(12, 48)` | 36 | 0 | 0 |

During native MY2551 the original dispatches the same actor eight times. Seven completed tile changes lead from `(12, 48)` through `(10, 48)`, `(9, 49)`, `(8, 50)`, `(7, 51)`, `(6, 52)`, `(5, 53)` and `(4, 54)`. The last action finishes on the same tile with movement 39 and work 1. The next original round dispatches it seven times, returns through the reverse route, and ends with work 0 at U.N. Information Agency. The aircraft keeps slot, owner, design, home, and zero damage. Guarded hardware observations distinguish complete map assignments from partial coordinate writes. They monitor earlier removals that could compact the tracked slot. No tracked slot compaction occurs in either round.

Ten original battle-compute calls during the outbound round name Morgan actors on `(1, 53)` and `(2, 54)`. The observations establish those computations, native actor identities and positions. Combat commitment and the reasons for the chosen flight remain open. The aircraft is outside the sampled Gaian viewport. The record locates the original Gaian map controls, the Hive project authorization notice, and the original incoming call and Close the Channel choice. Painted bounds are top-left 1024×768 client pixels. The three settled worlds retain all seven factions, their cities, queues, actors and relations. Comparisons keep the actual replay differences from the uninterrupted primary campaign. Original binaries, saves, screenshots, full tile data and raw call addresses stay private.

## Re-record

Use the isolated original game, pinned Wine and Windows Python observer and the owner-only source files identified in `cases/ai-peacekeeper-air-sortie.json`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-peacekeeper-air-sortie.json \
  --command "python3 tools/behavior-tests/state_trace/ai_peacekeeper_air_sortie_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_PEACEKEEPER_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
