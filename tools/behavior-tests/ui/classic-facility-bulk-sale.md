# Original Classic Recycling Tanks bulk sale at 800×600

The original Conquer scenario starts with no Recycling Tanks in Bunker
118 or Ironholm. The recorder uses the original Scenario Editor to
install one in each and checks the two native facility bits. It turns
the editor off before opening the ordinary facility context.
[Original compact city navigation](classic-city-cycle-viewport.md)

The original all-bases option offers 40 energy for two Recycling Tanks.
Confirming the default Never Mind keeps both installations. Reopening
and confirming Scrap and Recycle removes both on the same original
turn. The ordinary city views and native facility fields agree. The map
shows 131 energy after the sale, up from 91. The original camera stays
at Bunker 118 and the recorded native positions, owners, production
and unit orders stay fixed.

| Original element | Measured viewport bounds |
| --- | --- |
| Edit Base Facilities menu row | `[430,384,666,398]` |
| Bunker Recycling Tanks facility name | `[608,61,685,70]` |
| Bulk offer count line | `[358,218,617,232]` |
| Bulk offer energy line | `[356,235,483,249]` |
| Never Mind choice | `[153,343,644,362]` |
| Scrap and Recycle choice | `[153,365,644,384]` |
| Bulk offer OK | `[153,393,644,413]` |

Two fresh originals match across 32 checkpoints. The location index
contains 562 rectangles and 150 points. The trace covers the declared
original two-city setup, both choices,
and the actual treasury readback. It indexes the editor, city and sale
controls at settled checkpoints. Other facilities, other sale prices
and between-turn restrictions remain open. Original screenshots and
save files stay private. Coordinates use half-open unscaled viewport
pixels from the top left.

[Declared case](cases/classic-facility-bulk-sale.json) · [Paired original observations](observations/smac-gog-classic-facility-bulk-sale.json) · [Tests](../test_classic_facility_bulk_sale.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-facility-bulk-sale.json \
  --command 'python3 tools/behavior-tests/ui/classic_facility_bulk_sale_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-facility-bulk-sale' \
  --output /tmp/smac-gog-classic-facility-bulk-sale.json \
  --repeat 2 --timeout 590 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_facility_bulk_sale
```
