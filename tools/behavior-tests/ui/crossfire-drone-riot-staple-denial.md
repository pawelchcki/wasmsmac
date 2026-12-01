# Original Crossfire riot and Nerve Staple denial

Two fresh original Alien Crossfire sessions match at ten checkpoints
around Gaia's Landing and the Police −1 denial. Both reproduce all 15
archived Police Infantry checkpoints through empty-garrison Psych before
recording the city and the following turn. The original shows the nutrient
warning, then the drone-riot notice. Acknowledging the notice opens the
city Psych view. Hovering the red city icon displays Nerve Staple. Clicking
the icon opens the Operations Director’s original Police-rating refusal.
This case covers the refusal and the return to the city.

[Declared case](cases/crossfire-drone-riot-staple-denial.json) ·
[Original adapter](crossfire_drone_riot_staple_denial_original.py) ·
[Original observations](observations/smacx-gog-2.0-crossfire-drone-riot-staple-denial.json)

The adapter checks actual 1024×768 glyphs and painted controls before
clicking. Each checkpoint records the original native modal word and
selection, all players, cities and actors, and all 1,600 tile rows. The
turn-ready guard requires holder slot 7 in mode 0, the changed native
nutrient stock 20 and the original six workers and two drones. A negative
nutrient net produces an original warning. The warning and riot open in
MY2102 with six stored nutrients and eight inhabitants. The native modal
word is 1 on each alert and 0 in the city after acknowledgement. The denial
and dismissal preserve the pre-command city, actor, faction and tile census.

## Private recording

From the source checkout, use the same pinned runtime and environment as
the [Police Infantry recorder](design-workshop-police-city-effect.md).
Supply private output and artifact locations. Two repetitions each use a
fresh original session.

```sh
cd tools/behavior-tests
python3 -B compare.py record \
  --cases ui/cases/crossfire-drone-riot-staple-denial.json \
  --command 'python3 -B -m ui.crossfire_drone_riot_staple_denial_original --assets /path/to/original --wine /path/to/wine --artifacts /path/to/private-artifacts' \
  --output /path/to/private-artifacts/denial-observations.json \
  --timeout 600 --repeat 2 --jobs 1
```

The nutrient form first requires OCR of **Set Nutrient Accumulated**. The
adapter checks the exact native world delta, then reopens the form and
reads the field glyphs. If the digits are unreadable, optionally append
`--confirmed-nutrient-png /path/to/operator-verified-stock20.png` within
the command. Use an independently verified, unedited 1024×768 PNG of the
same reopened form showing stock 20. Both frames must show the expected
title and the crop must match byte for byte. A legible conflicting number
stops the run even with a calibration frame.

The adapter measures the dialog lines, footer faces, Yes highlight, red
portrait, tooltip border, and city view. It retains the last frame for a
timed-out reader and records the checkpoints already captured. A failed
paint or native guard stops the route and preserves the partial evidence.

## Offline verification

```sh
cd tools/behavior-tests
python3 -B -m unittest test_crossfire_drone_riot_staple_denial test_workshop_police_city_effect
```
