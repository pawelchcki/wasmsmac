# Original Workshop Copter ability reset and city production

[Case](cases/design-workshop-copter.json) · [Original observations](observations/smacx-gog-2.0-design-workshop-copter.json)

The original GOG Alien Crossfire runs at 1024×768 as the Gaians on the
seed-one flat arid 40×80 map at Citizen difficulty. The private faction
file adds the starting technologies `DocAir`, `MindMac` and `Integ`
alongside Ecology. Native tech IDs are `[6, 37, 39, 41]`. The stock rules
and chassis requirements remain unchanged. The added technologies are read from the private faction file at
launch. The startup route uses the established Needlejet fixture
workflow. [Original Needlejet fixture](design-workshop-needlejet.md)

| Original action | Observed result |
| --- | --- |
| Open Workshop and Chassis | The original already has Gun Needlejet in slot 64 and Gun Copter in slot 65. New slot 66 opens as Drop Scout Infantry with Drop Pods flag 16 and a 16-mineral quote. The picker has nine visible frames, including labeled Infantry, Needlejet and Copter. Copter and Needlejet each show Air 8. |
| Choose Copter | The original changes the native chassis to 6 and clears Drop Pods to flag 0. Hand Weapons, armor and Fission stay the same. The painted preview becomes Gun Copter at 16 minerals. |
| Inspect the Copter ability list, then hover Needlejet and cancel | Copter lists None, Air Superiority and High Morale. Hovering Needlejet moves the painted highlight while Copter remains selected. Escape preserves the Copter. |
| Return to Infantry and open Ability 1 | The current ability remains clear. Infantry's picker offers Drop Pods at Cost 2 and Non-Lethal Methods at Cost 1 alongside None, Air Superiority and High Morale. Confirming Drop Pods restores native flag 16. |
| Choose Copter again and confirm High Morale | A second actual Copter selection clears Drop Pods again. Moving focus in Ability 1 keeps the native flag clear until Return confirms High Morale. The native flag becomes 16,384 and the preview becomes Trained Gun Copter at 24 minerals. |
| Apply, Done, reopen, and reselect the design | Slot 66 gains Trained Gun Copter, chassis 6, stored cost 3, and a set prototyped flag. The new draft on reopening uses slot 67. Selecting the visible trained roster entry returns to the exact authored slot-66 recipe and quote. |
| Open City Change, focus the design, Cancel, reopen and confirm | Gaia's Landing offers all three aircraft. Trained Gun Copter shows 15 turns and `1-1-10`. Cancel preserves Formers. Actual OK changes only the native base project from slot 1 to 66. |

The Copter frame measures `[351, 266, 456, 357]`. Chassis cards retain
their frames, label glyphs and focus measurements. All nine cards
have visibly painted graphics. Exact pose rectangles changed for
Infantry, Copter and an unlabeled silhouette across fresh runs.
Per-frame graphic rectangles remain in the private evidence. The Ability 1
dialog measures `[199, 315, 825, 454]` for Copter and
`[199, 296, 825, 473]` for Infantry. The authored unit's production
card occupies `[446, 69, 578, 174]`, with a separate measured outline
under focus. All 20 production frames are measured. The aircraft
names come from the live native chooser, with measured painted title
presence and independently read turns and stats. Animated miniatures
occasionally cover title strokes. Those title-ink rectangles stay in
the private evidence. The city reader independently measures and reads
the two-line active project label. Coordinates are unscaled viewport
pixels from the upper left with exclusive right and bottom edges.

The observer guards the seven factions, seven bases and seven units,
including the known Gaia's Landing tile and mineral stock. The existing
prototype rows and the empty waiting queue persist. Gaia's Landing
starts and ends with 9 stored minerals at tile (19, 67). No year is
advanced. Construction, flight, field abilities, audio and animation
timing remain open for further tracing. Raw original screenshots and
source diagnostics stay private.

Two fresh originals agreed across 33 checkpoints and produced 1,333
indexed viewport rectangles and 462 native map-tile points. The
recording used Wine 11.20 and Tesseract 5.5.2.

Use the [original capture dependencies](../state_trace/ai-opening-contract.md#capture)
and the shared original Wine bootstrap lock when re-recording.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/design-workshop-copter.json \
  --command 'python3 tools/behavior-tests/ui/workshop_copter_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-copter' \
  --output /tmp/smac-copter.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_workshop_copter.py'
```
