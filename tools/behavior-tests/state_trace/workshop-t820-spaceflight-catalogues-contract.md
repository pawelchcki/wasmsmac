# Original TRACE820 production catalogues after Advanced Spaceflight

Two fresh original Alien Crossfire processes each load a verified owner-only
TRACE820 copy at MY2921. Gaia owns native technologies 66 and 77, Advanced
Spaceflight and Orbital Spaceflight, at the sampled checkpoints. The original
Base Locator opens Resplendent Oak and Children of Earth through their
measured rows and Zoom control.

| City | Complete native options | Aerospace Complex | Active production |
| --- | ---: | --- | --- |
| Resplendent Oak (4,38), native slot 45 | 27 | Index 22, 26 turns, +2 Morale: Air | Hab Complex (−24), 38 minerals |
| Children of Earth (0,38), native slot 44 | 24 | Index 19, 45 turns, +2 Morale: Air | Aerospace Complex (−29), 19 minerals |

Each initial picker shows 20 cells and has its current project focused at
native index 19. Oak starts with Aerospace outside the visible page. The
observed down arrow advances the first visible index from 0 to 5 and exposes
Aerospace. The Hab Complex focus stays at native index 19. The newly visible
Oak Command Center displays −6 turns in its native option and painted card.
The original up arrow restores the first page. Both cities close their
catalogues using the original Cancel button, preserving each queue, minerals,
all facility installations, and every faction's treasury. The city close
buttons return to the original map. The trace ends during MY2921.

The full native lists lack Sky Hydroponics Lab, Nessus Mining Station,
Orbital Power Transmitter and Orbital Defense Pod. This observation covers
the two named cities, their current conditions, and these exact catalogues.
Six native checkpoints agree with their sealed uninterrupted counterparts
across the recorded world scopes. The inactive native peer field reads 0 in
the copied-save replay and 2 in the uninterrupted original.

The trace retains all seven native faction, unit and city samples and
installed facility IDs 1–69 for every city. Painted rectangles use 1024×768
viewport pixels with an upper-left origin and exclusive right and bottom
edges. Native tile coordinates and camera projections remain separately
identified. Private original saves, raw receipts and frames stay outside
the repository.

## Re-record

Use the sealed TRACE820 save, named original receipts and pinned expansion
runtime required by the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-t820-spaceflight-catalogues.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_t820_spaceflight_catalogues_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_T820_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output "$SMAC_PRIVATE_ARCHIVE" --repeat 2 --jobs 1 --timeout 600
```
