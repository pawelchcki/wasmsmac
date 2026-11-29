# Original compact Design Workshop guide pointer

The [original Workshop walkthrough](crossfire-workshop-tour.md) provides the
sequence from the offer to the seventeenth lesson. The observer repeats that
sequence in fresh 800×600 original sessions. It measures the visible guide
pointer on the offer and all seventeen pages.

The measurement follows the largest connected stroke in the original
green ink and removes pixels present on the restored editor. Its rectangles
use the top-left origin and exclusive right and bottom edges.

| Original checkpoint | Visible pointer bounds |
| --- | --- |
| Offer | [224, 163, 400, 388] |
| Third lesson | [182, 236, 226, 507] |
| Fourth lesson | [574, 48, 616, 473] |
| Ninth lesson | [17, 155, 226, 564] |
| Sixteenth lesson | [574, 330, 616, 473] |
| Seventeenth lesson | [574, 356, 616, 456] |

Some original frames show no stroke in the sample window. The recorder
keeps those observations and the pixel counts in private session receipts.
The public result requires independently matching locations for every
observed guide page. It describes the painted stroke when visible.
Runtime timing and visibility cadence remain open.

[Case](cases/crossfire-workshop-tour-pointers.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-workshop-tour-pointers.json)

## Re-record

Use the [original compact Workshop assets and Wine setup](crossfire-workshop-tour.md).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-tour-pointers.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_tour_pointers_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-pointer-raw' \
  --output /tmp/smac-compact-workshop-pointer.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_tour_pointers.py'
```
