# Original Classic same-city facility sale limit at 800×600

Two fresh originals agree in each sale order, across 19 new checkpoints
per case. The location index returns 313 rectangles and 96 points per
case. Both routes start after the matched Bunker 118 Recycling Tanks
installation. The original Scenario Editor adds Recreation Commons in
the same base and is deactivated. Each route opens the ordinary city's
local Scrap and Recycle control in a different order.
[Original facility editor and city source](classic-facility-bulk-sale.md)

| First original sale | Offer | Facility kept after the second attempt |
| --- | --- | --- |
| Recycling Tanks | 20 energy | Recreation Commons |
| Recreation Commons | 20 energy | Recycling Tanks |

The first local sale in each route succeeds and clears its recorded
facility bit. The second local submission displays the Operations
Director's one-facility limit notice and leaves the remaining facility
present. Dismissing it returns to Bunker 118. Closing the city shows
111 energy in MY2169, up from 91.

The separate-city original route shows two local sales succeeding in
the same year when each begins at a different base. These cases cover
the recorded city and both facility orders. The restriction's behavior
after a new turn remains open.
[Original sales in separate cities](classic-facility-local-sales.md)

| Original element | Measured viewport bounds |
| --- | --- |
| Amount for Recycling Tanks | `[589,235,602,246]` |
| Amount for Recreation Commons | `[375,252,388,263]` |
| One-facility limit notice | `[357,242,629,256]` |
| Notice continuation | `[356,259,434,273]` |
| Notice OK | `[152,369,646,389]` |

Viewport coordinates use top-left unscaled pixels and exclusive right
and bottom edges. Original snapshots and private save files remain
outside the record.

[Declared cases](cases/classic-facility-sale-limit.json) · [Paired original observations](observations/smac-gog-classic-facility-sale-limit.json) · [Tests](../test_classic_facility_sale_limit.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-facility-sale-limit.json \
  --command 'python3 tools/behavior-tests/ui/classic_facility_sale_limit_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-facility-sale-limit' \
  --output /tmp/smac-gog-classic-facility-sale-limit.json \
  --repeat 2 --timeout 590 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_facility_sale_limit
```
