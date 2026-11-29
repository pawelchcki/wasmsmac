# Original Alien Crossfire compact Social Engineering tour

Two fresh original sessions per route open the guided Social Engineering
tour at 800×600. One advances through every one of the 21 visible lessons.
The second clicks End Tour from the first lesson. The observer measures
the original dialog borders, both button faces and glyphs, and each
visible message line. It fingerprints the rendered glyph shapes.

| Original lesson | Inset frame | Continue control |
| --- | --- | --- |
| First | [12, 411, 438, 587] | [24, 557, 222, 577] |
| Second | [462, 462, 788, 587] | [474, 557, 622, 577] |
| Third | [462, 69, 788, 160] | [474, 130, 622, 150] |
| Seventeenth | [12, 77, 438, 236] | [24, 206, 222, 226] |
| Nineteenth | [362, 496, 788, 587] | [374, 557, 572, 577] |

The guide moves around the viewport, with narrower right-side pages and
multiple upper placements. Each route uses the measured controls from
the preceding page. The final Continue and early End Tour both return
to the regular Social Engineering panel. Cancel returns to the map.
Reopening goes straight to the panel.

All seven factions retain their observed world and Social Engineering
values. The human keeps Economy 50%, Psych 0% and Labs 50%, with the default
unlocked controls. The trace retains the registered original window
and HUD rectangles as well as the visible guide. Coordinates use
exclusive right and bottom bounds. Each lesson also measures the
painted guide pointer against the restored panel. The third lesson
has pointer bounds [624, 164, 676, 499]. Raw frames preserve the
original samples for future timing analysis.

[Cases](cases/crossfire-social-tour.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-social-tour.json)

## Re-record

Use the original assets and pinned Wine and Windows Python setup from
[compact Social Engineering](crossfire-social-viewport.md).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-social-tour.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_social_tour_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-social-tour-raw' \
  --output /tmp/smac-compact-social-tour.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_social_tour.py'
```
