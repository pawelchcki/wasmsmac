# Original Classic Military Nexus Cancel Orders at 800×600

Two fresh pinned Classic runs generate the original Conquer save and load its private copy on a physical 800×600 display. Each run replays the verified Go to Home Base and Group Go To traces. Two Spartan Unity Rovers then carry order 24 and waypoint Sparta Command `(22,26)` in MY2169. Slot 6 has reached `(22,24)` with spent movement 6 thirds. Slot 7 is still at Ironholm `(23,21)` with no movement spent. [Original Conquer save](classic-conquer-save-resume.md) · [Group Go To source](classic-group-go-viewport.md) · [Compact Hive report navigation](classic-military-nexus-viewport.md)

| Original action | Observed result |
| --- | --- |
| Open Headquarters → Military Command Nexus | The Spartan Security Nexus shows Formers, Scout Patrol and Unity Rover, with active counts 1, 2 and 3. Each row shows zero production and losses in this snapshot. The active counts agree with all six native Spartan units. |
| Select Formers and click Cancel Orders | The report stays open with Formers selected. Both Rovers retain order 24 and their assigned waypoint. |
| Switch to Land Units and focus Unity Rover | Land Units shows Scout Patrol first and Unity Rover second. Clicking Unity Rover highlights its row. |
| Click Cancel Orders with Unity Rover selected | Orders 24 become 0 on both assigned Rovers. The report and selection stay in place. Both native first waypoint fields still hold `(22,26)`. There is no further movement or movement expense. |
| Close Nexus and press Tab three times | The original map shows the Formers again, then the Scout and the Bunker Rover. The third Tab opens the Hold guide. Its Close control reveals the formerly waiting Rover at Ironholm, with Moves: 2 and No Orders. |

All seven faction slots, six cities, nine units and three scenario focus tiles are guarded. Order bytes on slots 6 and 7 are the only changes to the native projection. A third same-design Rover retains order 0. The Scout sentinel retains order 2. Three additional map checks preserve the occupancy at Ironholm, the traveled cell and Sparta Command. The source save stays byte-identical. The date remains MY2169 and treasury remains 91.

The 13 matching checkpoints index 597 viewport rectangles and 279 native map points. The report measures the menu and HQ command, title, visible design rows, names, poses, selected borders, count columns, all five filters and tallies, automation controls, report icons and footer. It also locates the Hold guide and final map HUD. Cancel Orders is at `[564,476,787,496]`. The final Ironholm Rover stays at `(23,21)` throughout the report. Rectangles use half-open top-left viewport pixels. Native locations use the original staggered map coordinates.

The record covers the two observed current-year selections and both stored travel orders. Later turns, the significance of the retained waypoint after a future order, other cancellation modes, and Automate Units or Datalinks activation remain open. Raw original frames and saves stay private.

[Case](cases/classic-nexus-cancel-orders-viewport.json) · [Recorder](classic_nexus_cancel_orders_viewport_original.py) · [Original observations](observations/smac-gog-classic-nexus-cancel-orders-viewport.json) · [Asset-free tests](../test_classic_nexus_cancel_orders_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-nexus-cancel-orders-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_nexus_cancel_orders_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-nexus-cancel-800-raw' \
  --output /tmp/smac-gog-classic-nexus-cancel-orders-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_nexus_cancel_orders_viewport
```
