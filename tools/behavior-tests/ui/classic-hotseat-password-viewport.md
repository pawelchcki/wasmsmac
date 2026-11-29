# Classic Hotseat password setup and reload at 800×600

Two fresh, sequential original sessions start the shipped Dogpile scenario on a physical 800×600 display. Each reproduces the first 18 compact Dogpile checkpoints through the covered Hive handoff. The recorder generates a fresh eight-character synthetic password in each session. Only the mask geometry and selection are public. The original save bytes and raw frames remain private. [Compact Dogpile opener](classic-hotseat-dogpile-viewport.md)

| Original behavior | Observed compact location and result |
| --- | --- |
| Set the Hive password | The masked draft starts at x=377. OK opens **Please Verify New Password** and the empty verifier is focused at x=250. Both forms conceal the live map and campaign readout. |
| Enter a mismatched verification | OK returns to the same covered Hive handoff with the original eight-glyph draft selected at `[377, 249, 417, 266]`. Retyping and matching the verification opens the Hive's initial turn. |
| Save and exit from the active map | The original Ctrl+S selector clips its top at y=0. The recorder selects the private `saves` directory and types `TRACE.SAV`. Confirm writes the file and exits the original process. |
| Load into a fresh original process | Multiplayer → Hotseat/Play-by-Email → Load Multiplayer Game selects the exact private file and opens the covered **Enter Password** handoff. It identifies the Hive and displays Mission Year 0. |
| Reject a wrong password | OK retains the covered view, focuses the selected mask at `[286, 249, 326, 266]`, and paints the caret at `[326, 249, 327, 266]`. The observed result is selection feedback on the handoff. |
| Accept the matching password | Retyping replaces the selected mask. OK reveals MY2251 and 449 energy. The selected Probe Team remains at `(20,42)`, with Discipline Tubes as its home. |

The 23 new checkpoints index 611 rectangles and 2,135 map points, including repeated observations. Rectangles are half-open viewport pixels. For the covered forms, the recorder checks three black map samples and the absence of the live year and energy readout. It independently samples a visible caret to verify focus. The prior wider original run likewise reselected the masked wrong entry on the covered handoff. No separate alert appeared at the stable checkpoints in this case. [Wide password evidence](classic-hotseat-save-resume.md)

The world guard compares every measured native field across all seven faction slots, 2,048 tiles, 21 bases and 64 units at 18 loaded checkpoints. Both kinds of rejection and the valid reload preserve that state. The authenticated map repeats the active pre-save geometry and readouts. The original save bytes stay intact through loading. The recorder stops on the restored Hive turn. Alert timing, audio, later turns and external transport remain outside this case.

[Case](cases/classic-hotseat-password-viewport.json) · [Recorder](classic_hotseat_password_viewport_original.py) · [Repeat-verified observations](observations/smac-gog-classic-hotseat-password-viewport.json) · [Asset-free tests](../test_classic_hotseat_password_viewport.py)

## Reproduce

Use the pinned original installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-hotseat-password-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_hotseat_password_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-hotseat-password-800-raw' \
  --output /tmp/smac-gog-classic-hotseat-password-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_hotseat_password_viewport
```
