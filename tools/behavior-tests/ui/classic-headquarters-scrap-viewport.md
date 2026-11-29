# Original Classic Headquarters scrap restriction at 800×600

The original Sparta Command Headquarters context shows Scrap and Recycle
and the all-bases variant as distinct selectable choices. Each choice,
when confirmed through the original OK button, displays the same
Operations Director notice. The notice refuses Headquarters scrapping
and explains that building Headquarters at another base relocates it.
[Original facility context and help](classic-facility-help-viewport.md)

Two fresh originals match. The recorder verifies six original city-navigation
checkpoints and measures ten more. Dismissing either notice restores the same
Sparta Command Support view and visible Headquarters. Returning to
the map retains Bunker 118 as the camera target, Mission Year 2169 and
91 energy. The trace guards all seven faction slots and recorded actors
as well as the private source save bytes.

| Original element | Measured viewport bounds |
| --- | --- |
| Headquarters facility | `[608,61,669,70]` |
| Operations Director title | `[316,215,480,225]` |
| Restriction line one | `[357,242,634,256]` |
| Restriction line two | `[355,259,625,273]` |
| Restriction line three | `[356,276,521,290]` |
| Notice OK | `[152,369,646,389]` |
| Energy caption after returning | `[565,576,621,587]` |

The location index contains 150 rectangles and 61 points. Viewport
coordinates use unscaled top-left pixels and exclusive right and bottom edges. The trace covers the Headquarters-specific restriction.
Sales of eligible facilities across multiple cities and later-turn
changes remain open. Original frames and saves stay private.

[Declared case](cases/classic-headquarters-scrap-viewport.json) · [Paired original observations](observations/smac-gog-classic-headquarters-scrap-viewport.json) · [Tests](../test_classic_headquarters_scrap_viewport.py)

Run from the repository root with the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-headquarters-scrap-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_headquarters_scrap_viewport_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-headquarters-scrap' \
  --output /tmp/smac-gog-classic-headquarters-scrap-viewport.json \
  --repeat 2 --timeout 540 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_headquarters_scrap_viewport
```
