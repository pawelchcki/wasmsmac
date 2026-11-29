# Original Classic compact Preferences and Gamma at 800×600

Two fresh original Classic sessions match at 21 checkpoints. Each
loads the same Conquer scenario and guards its seven faction slots,
six cities, nine units and save bytes throughout. Preferences reaches
the top edge at `[73,0,773,386]`. The trace measures button faces
and labels, checkbox state and glyphs, and the four visible audio
controls with their tracks, thumbs and arrows.
[Declared case](cases/classic-preferences-compact-gamma.json) ·
[Original observations](observations/smac-gog-2.0-classic-preferences-compact-gamma.json) ·
[Original 1024×768 Gamma preview](classic-preferences-gamma.md)

| Open tab | Measured checkboxes |
| --- | --- |
| Preferences | 8 |
| Advanced Preferences | 12 |
| Automation Preferences | 14 |
| Audio/Visual Preferences | 8 |

## Gamma preview and reopen

The full-screen Gamma control displays its value at
`[371,260,429,270]` and its preview at `[282,284,518,317]`.
The left arrow occupies `[285,326,303,344]`, the right arrow
`[497,326,515,344]`, OK `[283,351,397,368]` and Cancel
`[402,351,516,368]`. The thumb is `[347,325,368,345]` at
`1.000000` and `1.010000`. At `1.020000` it is
`[348,325,369,345]`. Six pixel locations record actual
grayscale values across the preview.

| Original input | Value before closing Gamma | Value on reopen | Preferences frame RGB after close |
| --- | --- | --- | --- |
| Raise once, Cancel | 1.010000 | 1.000000 | (73,108,61) |
| Raise once, OK | 1.010000 | 1.000000 | (74,109,62) |
| Raise twice, OK | 1.020000 | 1.010000 | (75,110,62) |
| Lower once, OK | 1.000000 | 1.000000 | (73,108,61) |

The original applies the raised palette to Preferences after OK.
In both upward routes, the next Gamma dialog displays the value
before the most recent upward step. The case records the actual
RGB at the frame, first checkbox label and volume arrow. The
final downward OK returns those RGB samples to their opening
values, and both Cancel buttons return to the original map.

The index contains 661 painted rectangles and 475 points. The
position samples describe pixels in the original 800×600 display. The underlying value conversion, disk persistence, and
physical display calibration remain open. Raw screenshots and
save files stay in private capture storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
Wine 11.20 and `SMAC_UI_WINDOWS_PYTHON_ROOT`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-preferences-compact-gamma.json \
  --command 'python3 tools/behavior-tests/ui/classic_preferences_compact_gamma_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-classic-gamma-800' \
  --output /tmp/smac-classic-gamma-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_classic_preferences_compact_gamma.py'
```
