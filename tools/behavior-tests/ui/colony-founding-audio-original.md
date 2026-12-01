# Fresh original Crossfire Colony Pod founding audio

The [recorder](colony_founding_audio_original.py) starts two independent
original sessions from the same declared seed-one Gaian Citizen Load Map
inputs. The published stock first-city census has a Scout and no Gaian
Pod. The [accepted three-unit source](unit_selection_sources.py) supplies
a Former and Colony Pod through the copied Gaian input before original
game creation. The existing [founding input profile](colony_found_menu_inputs.py)
supplies the known naming caption, field label, and name pool. The runner
checks the executable, asset and profile fingerprints against the accepted
founding source. Both sessions create the same fresh, declared world.

The game authors the capital and the starting units through the same
[seeded startup](../state_trace/original.py) used by
[first-city locations](first_city_locations_original.py). The runner
records the actual starting Pod slot and tile. It uses the original
[unit selection and movement route](unit_selection_original.py), with
an additional real southwest step to the free-tile founding site and a
normal refresh turn. It guards the selected healthy, unspent intrinsic
Pod at the measured tile and checks for a native actor or city on that
tile before opening the original Action menu.

Each branch uses its own private, mode-0700 capture directory and virtual
audio environment. The recorder commits and reopens the original
Audio/Visual panel and reads its painted/native switches. Music and Voice
must be off in both branches. The case requires separate SFX-only and
SFX-off sessions with matching startup, preparation and UI/world actions.
The runner retains private PCM and frames only when explicitly invoked
with `--allow-private-capture`.

The original **Action → Found Base** entry opens **Name your settlement.**
dialog with the **Name:** field and measured **OK** and **Cancel** controls.
It reads the true visible draft, edits it to **Birch Gate**, measures
Cancel, and checks that the original map returns with the same selected
Pod and unchanged world. Cancel restores the original menu root, from
which the next Action click reopens the dialog. Confirm consumes the
Pod and creates **Cedar Reach** at its tile `(17, 69)` in the same year. Both native map and camera positions and original modal
words are recorded. The selected map HUD label and naming glyphs and
control bounds come from the original frame. Native positions stay in
original map coordinates. A separate Shift+B pilot recorded no measured
naming modal at this prepared site.

Eight 3-second windows cover map idle, opening, cancel idle, Cancel,
reopening, confirm idle, Confirm and post-confirm idle. The original
process must own the single playback stream at both sample edges. Silence,
weak samples, and continuous PCM are all recorded as measured. The
normalized response reports bounded software-monitor timing and peak
bands, and the private directory retains exact PCM metrics. The post-confirm
window includes the open native modal. Individual asset and playback request
identification remain open.

Two fresh repetitions reproduce both cases and all 16 windows. With SFX
enabled, opening, reopening and confirming produce qualified playback.
Cancel and the four quiet windows remain silent. With SFX disabled, all
eight windows remain silent. In the enabled branch the qualified onset falls
within 1,000–1,250 ms of the software-monitor window start in all three
active windows.

## Owner-run demo and repeated capture

Use the authentic original runtime configured for the other Crossfire
recorders, including the executable and Wine version pinned by the
accepted source, the Windows Python runtime specified by
`SMAC_UI_WINDOWS_PYTHON_ROOT`, and the repository's existing original
control and seed helpers. The seed helper writes the declared setup PRNG
inputs before leader confirmation. Installations also need the same X11,
OCR, and private virtual audio dependencies as the
[Workshop recorder](workshop-control-audio.md), including
`dbus-run-session`, PipeWire, PipeWire Pulse, WirePlumber, `pactl`
and `pacat`. No `stacked-start.sav`, receipt, or environment directory for
saved fixtures is needed. Leave `SMAC_UI_SAVED_FIXTURE_ROOT` unset to
prevent the optional archived setup from loading.

From `tools/behavior-tests`, this captures one independent SFX-only demo
and writes its summary to the private capture directory. Change
`sfx-only` to `sfx-off` for the other demo.

```sh
env -u SMAC_UI_SAVED_FIXTURE_ROOT dbus-run-session -- \
  python3 -B -m ui.colony_founding_audio_original \
  --assets /path/to/original --wine /path/to/wine \
  --artifacts /path/to/private-artifacts --allow-private-capture \
  --demo-branch sfx-only
```

A separately started demo with `--demo-trigger shift-b` measures the
shortcut under the same inputs and keeps its output distinct from the
Action menu comparison.

```sh
python3 -B compare.py record \
  --cases ui/cases/colony-founding-audio.json \
  --command 'env -u SMAC_UI_SAVED_FIXTURE_ROOT dbus-run-session -- python3 -B -m ui.colony_founding_audio_original --assets /path/to/original --wine /path/to/wine --artifacts /path/to/private-artifacts --allow-private-capture' \
  --output /path/to/private-artifacts/colony-founding-audio.json \
  --timeout 600 --repeat 2 --jobs 1
```

The normalized archive and the offline tests verify the paired native
state, physical controls and playback classification.

```sh
python3 -B -m unittest test_colony_founding_audio_measurement test_colony_found_menu_contract test_workshop_control_audio
```

[Case inputs](cases/colony-founding-audio.json) ·
[Original observations](observations/smacx-gog-2.0-colony-founding-audio.json)
