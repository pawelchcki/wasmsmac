# Classic Dogpile first local handoff at 800×600

Two fresh sequential original Classic sessions load the shipped Dogpile scenario at Citizen difficulty on a private, physically limited 800×600 display. The recorder follows Multiplayer, Hotseat/Play-by-Email and Multiplayer Scenario, accepts the stock Spartan and Hive identities, and stops after the Spartans close their objective review in MY2251. The order entered in setup is Santiago then Yang. The original participant list and first active turn put Yang first.

| Checkpoint | Original 800×600 observation |
| --- | --- |
| File selection | Load frame `[249, 199, 569, 580]`, selected `Dogpile.sc` row `[256, 256, 561, 272]`. The two filename caret paint phases are recorded separately. |
| Covered Hive and Spartan handoffs | Form `[173, 91, 627, 274]`, Save and Exit `[179, 278, 397, 298]`, OK `[401, 278, 619, 298]`. Each shows its next leader, Mission Year 0, and a blinking caret in the empty password field. Three sampled map regions are black. The live year, energy and minimap paint are concealed. |
| Hive active map | MY2251, 449 energy, two moves on the selected Probe Team at `(20,42)`, home Discipline Tubes. The startup Vendetta notice and the Probe Team guide initially coexist. The objective review counts 11 bases. |
| Hive Turn Complete | The Operations Director warning opens with Cancel selected. OK returns to the same Hive readout. Reopening restores Cancel. Selecting Yes and confirming opens the covered Spartan handoff. |
| Spartan activation | OK reveals the Speeder guide and live MY2251, 486 energy. Objective review counts zero bases. The ready map selects a Trained Chaos Speeder at `(8,48)`, three moves, home Assassin's Redoubt. |

Rectangles are half-open viewport pixels. The wide handoff form measures `[175, 259, 849, 468]`. The compact form and controls were measured independently. The 31 checkpoints carry 575 indexed viewport rectangles and 4,270 map-space point records, counting repeated observations separately. These locate the exercised dialogs, visible rows, labeled controls, selection, guide connectors, sampled base labels and HUD anchors. Guide timing, arbitrary camera positions and other pixels outside those samples remain open.

The native checks cover all seven player slots, all 2,048 valid staggered tiles, 21 bases and 64 units across the 14 loaded checkpoints. The two active worlds match the earlier wide Classic location projections. The covered Spartan and active Spartan actor projections also match the independent PBEM sender and recipient. This local route reproduces their activation delta. Slots 11, 33 and 37 reset three spent moves to zero, and slot 37 changes raw order from 0 to 24. Actor positions and the measured map stay fixed. The public unit homes use the verified Classic byte 46. [Wide native world](classic-hotseat-dogpile-world.md) · [PBEM activation](classic-pbem-transfer.md) · [Home-slot correction](classic-dogpile-home-slots.md)

The original live HUD provides the year and energy values. Password entry, saving, file transfer, later turns, per-faction visibility, research and other native fields remain outside this case. Raw screenshots, game copies and process data stay private.

[Case](cases/classic-hotseat-dogpile-viewport.json) · [Recorder](classic_hotseat_dogpile_viewport_original.py) · [Original observations](observations/smac-gog-classic-hotseat-dogpile-viewport.json) · [Asset-free tests](../test_classic_hotseat_dogpile_viewport.py)

## Reproduce

Use the pinned original game installation, Wine, Xvfb, xdotool, ImageMagick and Tesseract.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/classic-hotseat-dogpile-viewport.json \
  --command 'python3 tools/behavior-tests/ui/classic_hotseat_dogpile_viewport_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/classic-dogpile-800-raw' \
  --output /tmp/smac-gog-classic-hotseat-dogpile-viewport.json --timeout 550 --repeat 2 --jobs 1

PYTHONPATH=tools/behavior-tests python3 -m unittest test_classic_hotseat_dogpile_viewport
```
