# Original Alien Crossfire destination orders and assigned home at 800×600

Two fresh original sessions agree at 21 checkpoints on physical
800×600 displays. The seeded first-city fixture starts with
Scout Patrol 0 at Gaia's Landing (19,67), with one move and no
assigned home. The trace checks the native actors, designs, queues
and treasuries of all seven factions and the full camera.
[Declared case](cases/crossfire-ordered-travel.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-ordered-travel.json) ·
[Compact map context controls](crossfire-map-context-viewport.md)

## Destination pickers

The right-click Action menu opens two original destination pickers
over the map. Both have Gaia's Landing as the single available row,
with Distance 0 and the same window bounds `[126,87,674,386]`.
They expose Sort Name, Sort Size, Sort Dist, OK and Cancel.
The title, row, annotation, glyphs and button faces are measured.

Both dialogs paint a green minimap preview at `[620,465,748,528]`.
Its interior marker alternates between `[678,482,695,498]` and
`[675,478,698,500]`. The first repeat attempt sampled one frame
per opening and differed. On a live timing pilot both shapes
appeared within each open dialog. Each accepted original session
measures both, with the game state and preview bounds fixed.

The first Sort Name click keeps Distance 0 in the row and clears
the green preview in the sampled view. Sort Size adds Size 1.
Sort Dist removes the size annotation. Both Cancel buttons
return to the map with the original independent Scout, camera
and world state.

## Assign and travel to the home base

The measured Set Home Base row changes the same Scout's native
home from `−1` to city 0. The HUD replaces Independent with
Gaia's Landing at `[14,504,84,516]`. The unit stays on (19,67)
in MY2101 and still shows one move.

The east Move Unit to Here command takes the assigned Scout
to (21,67) by MY2102. Ctrl+H returns it to (19,67) by MY2103.
The original keeps the home ID and HUD name throughout, and
the camera target stays (19,67). Both settled moves are
repeat-verified against the original route with the same
initial Scout and its original independent setting.

The index includes 561 painted rectangles and 401 points. Painted
bounds use the top-left origin and exclusive right and bottom edges. The case measures one eligible destination, opening
and cancellation of grouped travel, and one assigned Scout's
round trip. Multi-destination sorting and actual group movement
remain open. Only the recorded samples describe preview visibility.
Raw original frames and game assets stay in private storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
`SMAC_UI_WINDOWS_PYTHON_ROOT` and the [private audio dependencies](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-ordered-travel.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_ordered_travel_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-ordered-travel-800' \
  --output /tmp/smac-ordered-travel-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_ordered_travel.py'
```
