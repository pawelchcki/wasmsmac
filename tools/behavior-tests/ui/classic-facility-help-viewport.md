# Original Classic Headquarters contextual help at 800×600

Two fresh original runs match. The route checks six city-navigation
checkpoints and measures five more at the original Sparta Command Headquarters. The facility
opens a four-choice menu. Never Mind starts selected. The player
selects Consult Datalinks and uses OK. The original opens Base Facilities
on the selected Headquarters row and paints the Headquarters article.
Exit restores Sparta Command with Support selected and keeps the
native camera at Bunker 118.
[Original three-city browsing](classic-city-cycle-viewport.md)

| Original element | Measured viewport bounds |
| --- | --- |
| Headquarters city row | `[608,61,669,70]` |
| Facility Headquarters title | `[308,169,486,182]` |
| Consult Datalinks caption | `[157,343,259,354]` |
| Headquarters library highlight | `[33,186,207,200]` |
| Headquarters article title | `[429,15,579,30]` |
| Exit | `[402,334,648,354]` |

The record includes all four context choices, all 16 Datalinks category
controls, 20 visible library rows, article illustration and text-line
bounds. The exact source route checks all recorded bases, units and
their owners throughout. The fixture measures only the Headquarters
help route. Facility sales, alternate facility articles and transition
timing remain open. Coordinates use half-open unscaled viewport pixels.
The location index returns 163 rectangles and 39 points. Raw captures
and saves stay private.

[Declared case](cases/classic-facility-help-viewport.json) · [Paired original evidence](observations/smac-gog-classic-facility-help-viewport.json) · [Tests](../test_classic_facility_help_viewport.py)

Run from the repository root with the [original capture dependencies](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-facility-help-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_facility_help_viewport_original.py --assets /path/to/smac-assets --wine /path/to/wine --artifacts /tmp/original-classic-facility-help' \
  --output /tmp/smac-gog-classic-facility-help-viewport.json \
  --repeat 2 --timeout 540 --jobs 1
PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_facility_help_viewport
```
