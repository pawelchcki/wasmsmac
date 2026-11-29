# Original Classic Disband and Ironholm recycling at 800×600

Two fresh pinned Classic originals independently generate the verified Conquer save and load it on a physical 800×600 display. The run remains in MY2169 and uses the original stock unit and interface data. The initial Rover is outside its home on `(28,22)`. A separate original Rover of the same design is at its home city, Ironholm `(23,21)`. [Conquer save and resume](classic-conquer-save-resume.md) · [Earlier compact map and Rover](classic-map-viewport.md) · [Independent unit recycling contracts](unit-recycling-contract.md)

| Original input | Observed result |
| --- | --- |
| Action → Disband Unit on the field Rover | The compact confirmation shows Never mind, Confirmed, and the overload option. Never mind initially has focus. Focusing Confirmed, then reselecting Never mind and pressing OK preserves every observed original actor and city. |
| Cycle to the home-city Rover and use Shift+D | The original briefly directs the Hold guide to Ironholm. Close exposes the original Unity Rover on `(23,21)`. Its Disband confirmation offers Never mind and Confirmed. Confirming Never mind preserves the world and reopens the Hold guide. The recorder selects Don’t Show Again before inspecting city stock. |
| Inspect Ironholm Resource and Support | The Scout Patrol project displays three turns. Native stored minerals are 6, the mineral row reads `002-001` with surplus `+001`, and three supported units are painted. One Rover is visibly stationed in the base. |
| Reopen Disband at Ironholm, choose Confirmed and press OK | The original removes that city Rover, selects the separate Unity Rover at `(26,20)`, and raises Ironholm's stored minerals to 15. The original Formers stays at `(24,24)` and moves from native slot 8 to slot 7. |
| Reopen Ironholm Support and Resource | Both tabs show two supported actors, the empty sampled stationed area, mineral row `002-000`, surplus `+002`, and zero turns for Scout Patrol. The red additional mineral stock row is visible. |

The all-player guard covers seven faction slots, six cities, nine starting units and three sampled tiles. Cancels and unconfirmed focus changes leave that complete projection intact. The confirmed city action changes the affected measured actor roster, slots, Ironholm's support list and minerals. Sparta Command continues supporting its same Formers under the compacted native slot. The separate field Rover survives with its original measurements. Other measured fields and the private source save copy stay fixed.

The 20 checkpoints index 514 viewport rectangles, 365 native map points and two viewport picks. The trace measures the original Action menu, both confirmation layouts and focus, the Hold guide and map/HUD selections, and the city tab, production and support locations. Pixel rectangles are half-open. Positions use original staggered map coordinates. The case covers ordinary recycling of this Ironholm Rover and cancellation for this field Rover. Field removal, overload activation, different unit costs, subsequent turns, and the general refund rule remain open. Raw screenshots and saves remain private.

[Case](cases/classic-disband-viewport.json) · [Recorder](classic_disband_viewport_original.py) · [Original observations](observations/smac-gog-classic-disband-viewport.json) · [Asset-free tests](../test_classic_disband_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-disband-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_disband_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-disband-800-raw' \
  --output /tmp/smac-gog-classic-disband-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_disband_viewport
```
