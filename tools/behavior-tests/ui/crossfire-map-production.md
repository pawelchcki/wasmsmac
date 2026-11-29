# Original Alien Crossfire map-based production and Hurry at 800×600

Two fresh original runs per route agree at 29 checkpoints. Both routes
use the seeded MY2101 Gaian opening. Gaia's Landing starts on Formers
with nine stored minerals and 11 credits. The recordings retain all
seven factions, city and unit records, waiting queues, treasuries,
camera and Workshop designs.
[Declared cases](cases/crossfire-map-production.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-map-production.json) ·
[Original city-based Hurry](crossfire-city-hurry.md)

## Open production from the map

Right-clicking Gaia's Landing opens the capital context menu.
Clicking Change Production opens the picker directly over the map.
The upper city window stays hidden in the original registry. The
picker body reaches the top edge at `[37,0,763,387]`. Its native
registration is `[37,0,795,387]`. It shows
five choices in a 15-card grid. The original begins with Formers
focused. A direct click focuses Colony Pod, and Cancel returns to
the map with Formers and nine stored minerals. The record includes
the native picker, four footer controls, card frames, icons, text
and focus outlines.

## Hurry payment

| Original window | Measured painted bounds |
| --- | --- |
| Operations Director quote | `[167,87,632,386]` |
| Payment amount | `[166,87,634,386]` |
| Second payment notice | `[146,87,654,386]` |

The map's Hurry Formers command opens an Operations Director
quote for 32 credits with 11 in reserve. Never mind is focused.
Selecting Make partial payment and clicking OK opens the 0–11
input with 11 selected. The rendered amount and sampled caret
have separate rectangles. With a one-digit amount, the lit
caret occupies `[271,126,272,143]`.

| Recorded route | Native result in MY2101 |
| --- | --- |
| Enter 0 and confirm | 11 credits, nine minerals, Formers current |
| Open the quote again and choose partial payment | One-payment-per-turn notice |
| Enter 7 and cancel in the matched opening | 11 credits, nine minerals, Formers current |
| Reopen after Cancel, enter 10 and confirm | One credit, 11 minerals, Formers current |

The zero confirmation leaves the observed world unchanged. Choosing
partial payment from a fresh quote in the same turn opens the notice
that only one Hurry payment per turn can be made at a single base.
The notice's OK returns to the same map. In the matched route,
Cancel returns without consuming the payment. The next partial
payment can be confirmed and matches the 10-credit purchase from
the independently recorded city route.

The location index contains 583 measured viewport rectangles and ten
native registered rectangles. Bounds use a top-left origin with
exclusive right and bottom edges.
The trace samples the lit caret. Its timing, a native payment-limit
flag and the next turn's eligibility remain outside the case.
The raw original screenshots and assets stay in private storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
`SMAC_UI_WINDOWS_PYTHON_ROOT` and the [private audio dependencies](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-map-production.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_map_production_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-map-production-800' \
  --output /tmp/smac-map-production-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_map_production.py'
```
