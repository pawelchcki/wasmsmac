# Original Alien Crossfire map context menus at 800×600

Two fresh original sessions agree at 18 checkpoints on physical
800×600 displays. The seeded Gaian MY2101 opening matches the compact
Map zoom trace. Each checkpoint guards the original turn, seven factions,
treasuries, units and city tables, Workshop design registry and editor state.
The trace also captures the original context-modal flag, map selection and
native camera.
[Declared case](cases/crossfire-map-context-viewport.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-map-context-viewport.json) ·
[Compact Map zoom](crossfire-map-zoom.md)

## Right-click menu placement

| Invoked location | Recorded input pixel | Menu body | Rows |
| --- | --- | --- | --- |
| Gaia's Landing | `(432,205)` | `[433,207,635,501]` | 21 |
| Scout sprite | `(430,188)` | `[431,190,633,358]` | 12 |
| Far east near the screen edge | `(773,245)` | `[572,247,774,401]` | 11 |
| Dark western map | `(210,190)` | `[211,192,413,346]` | 11 |
| Near east, empty tile | `(528,216)` | `[529,218,731,386]` | 12 |

The far-east body starts 201 pixels to the left of the input.
The stored rectangles include the outer stroke, 14-pixel row
bands, separators, command glyphs and shortcut glyphs. The capital
contains Zoom to Base, Change Production and four focus choices.
The Scout sprite and near-east versions include Action. The two
far versions omit that row. Each invocation leaves the native
camera and selected Scout fixed.

The capital's actual Zoom to Base row opens the first-city tutorial.
Closing it reveals the resource view of Gaia's Landing. The city OK
returns to the original map. Those checkpoints include the original
tutorial and city geometry. Escape dismisses the sampled map popups.

## Action focus and view cursor

At `(552,263)`, the near-east Action row gains the only recorded
highlight. Clicking the row at `(572,266)` replaces the popup
with the 23-row Action menu at `[573,268,795,590]` and preserves
the native selection. The menu starts with Obliterate Base, includes
Upgrade Unit with Ctrl+U, and ends with Skip Turn. Escape clears the
native modal flag.

Reopening the near-east popup and choosing Move Cursor to Here shifts
the original camera target from (19,67) to (21,67) and its top-left
tile from (10,58) to (12,58). Native view mode becomes 0 with the
same Scout runtime ID. The lit cursor is `[388,194,479,239]`. The
HUD coordinates `(21, 67)` occupy `[194,516,232,525]`. Gaia's Landing
remains at (19,67), with its moved label at `[296,235,377,246]`.
Pressing C preserves the shifted camera fields and both painted locations
in this route. The two captured inputs and their preceding menu row are
available in the trace.

The index includes 385 painted rectangles and 28 native registered
city rectangles. Painted bounds use a top-left origin and exclusive
right and bottom edges.
The route observes the five invocation surfaces and the two action
branches exercised. Other right-click commands and cursor blink cadence
remain open. Raw original frames and game assets stay in private storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
`SMAC_UI_WINDOWS_PYTHON_ROOT` and the [private audio dependencies](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-map-context-viewport.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_map_context_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-context-800' \
  --output /tmp/smac-context-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_map_context_viewport.py'
```
