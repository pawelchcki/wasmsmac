# Original Classic facility sale after the next year

This compact route replays the exact original Bunker 118 Recycling Tanks
sale and same-year refusal of the Recreation Commons sale. The treasury
is 111 energy in MY2169 and Recreation Commons remains installed.
[Original Classic same-city sale restriction](classic-facility-sale-limit.md)

The original End Turn warning initially selects Cancel. The player selects
Yes and confirms the actual original action. The recorder applies and checks
the declared seed at that boundary. The map advances to MY2170 with 111
energy and keeps the Recreation Commons facility. The original Base Locator
brings Bunker 118 back into view. Its local sale now offers 20 energy and
accepts the command. The original facility bit clears and the map shows
131 energy in MY2170.

Two fresh originals match across 12 new checkpoints after 19 matched
restriction checkpoints. The location index returns 130 rectangles and
396 points. The trace records the original settled world and map positions of all
seven factions across the year boundary. It guards the new-year actors,
waypoints and occupied tiles across the subsequent city and sale actions.
The ordinary facility and treasury results are measured separately from
the original seed fixture.

| Original element | Measured viewport bounds |
| --- | --- |
| Recreation Commons offer amount | `[375,252,388,263]` |
| Offer OK | `[153,393,644,413]` |
| Sale input point | `[398,403]` |

The viewport is physical 800×600 with top-left pixel coordinates and
exclusive right and bottom edges. The case measures this original
city, facility and next-year path. Original frames and saves stay private.

[Declared case](cases/classic-facility-sale-reset.json) · [Paired original observations](observations/smac-gog-classic-facility-sale-reset.json) · [Tests](../test_classic_facility_sale_reset.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-facility-sale-reset.json \
  --command 'python3 tools/behavior-tests/ui/classic_facility_sale_reset_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-facility-sale-reset' \
  --output /tmp/smac-gog-classic-facility-sale-reset.json \
  --repeat 2 --timeout 590 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_facility_sale_reset
```
