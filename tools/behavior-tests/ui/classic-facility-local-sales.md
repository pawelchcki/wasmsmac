# Original Classic separate local Recycling Tanks sales at 800×600

The original Conquer route follows the verified two-city setup and
cancels the bulk Recycling Tanks sale. Both installations remain
present. Bunker 118 then opens the ordinary local Scrap and Recycle
choice. Its original confirmation offers 20 energy for one facility.
Accepting removes Bunker's Tanks while Ironholm's Tanks remain present.
[Original bulk sale and cancellation](classic-facility-bulk-sale.md)

The player uses the original Next Base arrow to visit Ironholm. Its
ordinary local choice independently offers 20 energy and accepts the
sale during the same year. Both facility bits are now clear. The
original campaign map remains centered on Bunker 118 and shows 131
energy, up from 91, in MY2169. The original map and city locations and
the recorded native actor state remain guarded.

| Original element | Measured viewport bounds |
| --- | --- |
| Local offer amount | `[589,235,602,246]` |
| Never Mind choice | `[153,343,644,362]` |
| Scrap and Recycle choice | `[153,365,644,384]` |
| Offer OK | `[153,393,644,413]` |
| Next Base arrow | `[514,417,532,450]` |

Two fresh originals agree on 12 new checkpoints after 25 matched bulk
checkpoints. The location index returns 160 rectangles and 69 points.
The trace measures settled checkpoints at unscaled physical 800×600.
It uses half-open rectangles and a top-left pixel origin. The scope
is two separate local sales in two cities after a canceled bulk sale.
Further restrictions for multiple facilities in one city remain open.
Raw screenshots and saves stay private.

[Declared case](cases/classic-facility-local-sales.json) · [Paired original observations](observations/smac-gog-classic-facility-local-sales.json) · [Tests](../test_classic_facility_local_sales.py)

Run from the repository root using the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-facility-local-sales.json \
  --command 'python3 tools/behavior-tests/ui/classic_facility_local_sales_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-facility-local-sales' \
  --output /tmp/smac-gog-classic-facility-local-sales.json \
  --repeat 2 --timeout 590 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_facility_local_sales
```
