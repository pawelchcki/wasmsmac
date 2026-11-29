# Original Alien Crossfire Workshop control audio

[Case](cases/workshop-control-audio.json) · [Original observations](observations/smacx-gog-2.0-workshop-control-audio.json)

The pinned GOG Alien Crossfire runs at physical 1024×768 with the seed-one
Gaian opening on the existing arid map fixture. In each fresh session the
original Audio/Visual controls turn Music and Voice off and leave SFX on.
Changing SFX to Off for the second pass and reopening Preferences paints
Main Off, SFX Off, Voice Off, and Music Off. The same native Workshop and
map route is verified in both passes. The [Workshop tooltip
record](design-workshop-tooltips.md) independently observed one Cancel
hover. The [Main audio record](original-main-audio.md) covers the original
global audio toggle.

| Original action | SFX on | SFX off |
| --- | --- | --- |
| Settled map with no input | Zero-valued samples | Zero-valued samples |
| Open or reopen Workshop with the original U shortcut | A PCM burst spanning 400–550 ms above the qualification floor | Zero-valued samples |
| Move onto Apply, Done, or Cancel | A PCM burst spanning 80–160 ms above the qualification floor at each control | Zero-valued samples |
| Hold the pointer on each button without input | Zero-valued samples | Zero-valued samples |
| Click each button in place after the held-pointer control | Zero-valued samples | Zero-valued samples |

Apply is measured at `[243, 489, 348, 509]`, Done at
`[243, 515, 348, 535]`, and Cancel at `[675, 515, 780, 535]`. The
original pointer reaches the center of each measured control before the
idle window. The physical click leaves it at the same position. The
opening restores the Scout Infantry draft in slot 64 at 8 minerals.
Apply selects the intrinsic Scout Patrol in slot 2 at the same quote.
Done and Cancel return to the map. The native prototype table, first-city
project and waiting queue, and the complete observed world for all seven
factions stay fixed across both audio branches.

Each recording uses a preflight-tested private PipeWire sink and live
original playback stream. The monitor records 44.1 kHz signed 16-bit
stereo PCM. A requested 2.2-second window brackets each input. The
recorder schedules the action 700 ms into the capture, checks that a
classified burst has at least 650 ms of zero-valued lead and 120 ms
of zero-valued tail, and measures the time between its first and last
samples with absolute amplitude at least 32. A burst also requires
at least 2,205 qualified channel samples and peak amplitude at least
128. Quiet classifications require every captured sample to be zero. The map control allows an
additional 1.5 seconds after the last settings and pointer interactions
before capture. The pilot captured carryover when sampling earlier.

Two fresh sessions matched across 12 shared native and painted
checkpoints and both sets of 12 audio windows. Each of the 48 monitor
files retained 2.16 seconds of samples. The record indexes 260
viewport rectangles, nine pointer points, and 14 native map-tile points.

The timing bands describe software monitor data. Exact game-to-audio
latency, sample identity, other Workshop actions and physical sound
devices remain open. Audio and screenshots stay private. Coordinate
bounds are half-open rectangles in original viewport pixels.

Run the asset-free tests with
`python -m unittest discover -s tools/behavior-tests -p test_workshop_control_audio.py`.
The reference recorder uses `dbus-run-session`, the
[original capture dependencies](../state_trace/ai-opening-contract.md#capture),
PipeWire, PipeWire Pulse, WirePlumber, `pactl`, and `pacat`.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/workshop-control-audio.json \
  --command 'dbus-run-session -- python3 tools/behavior-tests/ui/workshop_control_audio_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-workshop-audio' \
  --output /tmp/smac-workshop-audio.json --timeout 600 --jobs 1 --repeat 2
```
