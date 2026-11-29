# Original Classic in-game Load at 800×600

Two independent pinned originals recreate the genuine Classic Conquer save and the genuine Alien Crossfire first-city save before loading the Classic file on a physical 800×600 display. The recorder verifies the source checkpoints from both editions and copies the expansion save byte-for-byte as `XTRACE.SAV` into the private Classic save folder after the original title load. [Genuine Classic save and resume](classic-conquer-save-resume.md) · [Earlier compact Classic map and Rover](classic-map-viewport.md) · [Separate Classic title refusal](crossfire-to-classic-load.md)

| Original input | Observed result |
| --- | --- |
| Walk the original Rover west once | Unit slot 2 moves from `(28,22)` to `(26,22)` and its spent movement rises from 3 to 9. The original selects the Scout at `(25,23)`. |
| Game → Load Game, focus `XTRACE.SAV`, then Cancel | The in-game Load selector paints at `[242,0,558,374]`, with the title above the visible top edge. The parent directory, `auto`, both saves, active row, filename field, OK and Cancel are measured. Cancel restores the moved map and preserves its complete observed actor state. |
| Reopen Load with Ctrl+L and confirm `TRACE.SAV` | The original again selects the Classic file. The same running process restores the saved world, Rover at `(28,22)` with spent movement 3, and original Rover selection with one move displayed. |
| Repeat the move, select `XTRACE.SAV` and confirm | Actual Load Error paints over the Classic map backdrop. The message reads Error Reading File and independently identifies the expansion file's basename. The native map dimensions read `[0,0]` at this boundary, so the live actor projection ends with the preceding selector checkpoint. |

The 12 live checkpoints guard all seven faction slots, six cities, nine units and three sampled tiles. The successful reopen restores the full saved projection. Only the Rover's observed location, tile offset and spent movement differ between the two live worlds. Both sources stay byte-identical. The compact in-game result is separate from the earlier Classic title rejection, which could dismiss the original error back to the menu.

The 13 checkpoints index 412 half-open viewport rectangles and 221 native map points. The filename highlight omits the blinking text caret. The error path varies with the temporary Wine directory, so the case retains the original basename and its measured vertical glyph band. The accepted route stops with the original error still open. Acknowledgment in an exploratory session reached a Wine-hosted original failure. Post-error continuation, other saves and raw screenshots and save bytes remain outside this record.

[Case](cases/classic-live-load-viewport.json) · [Recorder](classic_live_load_viewport_original.py) · [Original observations](observations/smac-gog-classic-live-load-viewport.json) · [Asset-free tests](../test_classic_live_load_viewport.py)

## Reproduce

Use the pinned original installations, Wine, Xvfb, xdotool, ImageMagick, Tesseract and the Windows Python runtime used by the original Alien Crossfire source fixture. [Original capture environment](../README.md#capture-or-compare-with-the-original)

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-live-load-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_live_load_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-live-load-800-raw' \
  --output /tmp/smac-gog-classic-live-load-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_live_load_viewport
```
