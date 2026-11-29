# Original Classic Conquer score, Datalinks and Replay at 800×600

Two fresh pinned Classic originals generate the shipped Conquer scenario save, load it on a physical 800×600 display and follow the real time-limit ending. The original Scenario Parameters dialog starts with Final Year 2500. Entering 2170, confirming, and reopening shows the new setting. The editor is disabled before turn completion. Loading the source save puts the Unity Rover at `(28,22)` and the compact Scenario Objectives dialog shows one achieved objective and victory thresholds of three. [Fresh Conquer save](classic-conquer-save-resume.md) · [Separate wide deadline and Continue route](classic-conquer-time-limit.md)

| Original input | Observed result |
| --- | --- |
| Turn Complete, then Yes and OK | The unmoved-unit warning starts on Cancel. The normal turn advances to MY2170, then End of Scenario displays the date and OK. |
| Acknowledge End of Scenario | Spartan Alpha Centauri Score shows one objective worth +100, total 100, Defeat and Cheated. The trace measures the report panes, two footer controls, and all seven bottom report icons with Score selected. |
| Datalinks → Victory (Scenario) → Back → Exit | Datalinks starts on Advanced Concepts and highlights Scoring. Selecting the visible Victory (Scenario) row opens its article. Back restores the original Scoring view and Exit restores the earlier score report. The trace locates all 16 category controls, 14 visible list rows, selected rows, article text and highlighted reference bands, and both footer controls. |
| Close score, then Close terminal Replay | Original Replay occupies the compact viewport and reaches a visible 2169 frame. The recorder measures three map layers and Close. Closing returns to Game Over, Man! and restores the guarded live world. |
| Focus Continue, then select Done and press OK | The original paints each focus change. Done returns the running original process to its seven-choice title menu, with Load Game still selected. |

The 26 live-state checkpoints guard all seven player slots, six cities, nine units and three sampled tiles. The turn changes U.N. Health Authority from Scout Patrol to Colony Pod, matching the wider original case. Both Gaian objective cities remain Gaian. The native actor projection stays fixed through the score, Datalinks and Game Over controls. The separate Replay header has a 48×48 map, 13 base records and nine unit records. The recorder skips the live six-city projection while Replay is active. The original saved bytes remain private and unchanged.

The 28 checkpoints index 1,124 viewport rectangles and 468 native map points. Rectangles are half-open viewport pixels. Actor points use native staggered map coordinates. This case covers the compact loaded scenario, one score, one Datalinks navigation route, one terminal Replay frame and Done. Playback timing, other score outcomes, confirming Continue at this resolution, follow-on scenarios, and raw frames and saves remain outside this record.

[Case](cases/classic-conquer-ending-viewport.json) · [Recorder](classic_conquer_ending_viewport_original.py) · [Original observations](observations/smac-gog-classic-conquer-ending-viewport.json) · [Asset-free tests](../test_classic_conquer_ending_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract with the repository's [original capture environment](../README.md#capture-or-compare-with-the-original).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-conquer-ending-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_conquer_ending_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-ending-800-raw' \
  --output /tmp/smac-gog-classic-conquer-ending-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_conquer_ending_viewport
```
