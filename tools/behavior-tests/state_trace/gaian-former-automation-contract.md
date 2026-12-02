# Original Gaian Former automation choices

Each of the six modes uses two fresh original GOG Alien Crossfire processes
under Wine 11.20 at physical 1024×768. The seeded 40×80 arid map has one
declared Xenofungus tile at (22,68). The private Gaian source adds Monopole
Magnets so the original offers Automatic Tubes. The original Scenario Editor
places a stock Formers at Gaia's Landing (19,67). The editor is disabled
before the worker moves to bare land at (20,68). The original Scout holds
at home. Each branch has one Gaian base and the same complete ready world
in MY2102. No installed game files or process memory are changed.

| Original enabled row | Bounds | Result in this fixture |
| --- | --- | --- |
| Automatic Roads | `[140,361,450,381]` | Operations Director reports no more road connections. |
| Automatic Tubes | `[140,381,450,401]` | Operations Director reports no more tube connections. |
| Automatic Sensors | `[140,401,450,421]` | Sensor Array completes on (20,68) in MY2105. The A key restores manual selection. |
| Automatic Fungus Removal | `[140,421,450,441]` | Moves to (22,68), begins removal, then the original Cancel Orders choice interrupts the work. |
| Autoimprove Home Base | `[140,441,450,461]` | Roads at (20,68) and (20,66). The worker is at (19,65) with order 24 at the boundary. |
| Fully Automate Former | `[140,461,450,481]` | Roads at (20,68) and (18,66). The A key restores manual selection. |

The two no-connections messages appear in MY2102. Both keep the original
worker at (20,68) with order 0 and work 0 and spend three movement thirds.
The original OK at `[181,322,841,342]` receives (512,332), returning to
the same year. Both native maps retain their improvement bits.

Automatic Sensors assigns order 13 and work 2. Two ordinary years raise
work to 4 and 6. MY2105 clears order and work and sets tile item bit
`0x80000000`. Pressing A directly selects slot 7 and clears state word
`0x200` to zero while preserving the original tile census.

Automatic Fungus Removal moves east on assignment and settles order 14
with work 2, 4 and 6 in MY2103–2105. The original A key opens the
Operations Director cancellation with four turns to go. Never Mind is
initially selected. Clicking Cancel Orders at (310,392) changes the painted
focus, then OK at (510,444) clears the work order and selects the original
worker. Native work goes from 6 to 4, and spent movement goes from 3 to 0.
The Xenofungus stays on (22,68) in this interrupted branch.

Both broader modes immediately construct a Road at (20,68) in MY2102.
Autoimprove Home Base then moves to (20,66), adds its second Road there
in MY2104, and moves to (19,65) in MY2105. Pressing A at the current
original cursor preserves that pending route. Fully Automate goes via
(19,67) to (18,66), adds its second Road there in MY2105, and allows
direct activation with A while both improvements remain.

The record preserves original viewport controls and focus, camera, selected
unit, actor and city coordinates, all seven research and treasury rows, and
scoped native tile states. All native tile census fingerprints are present.
The private captures retain the full 1,600-tile censuses and every original
frame. Bounds use top-left viewport pixels with exclusive right and bottom.
Positive multi-city road and tube connections, completion of uncancelled
automatic fungus clearing, cancellation after locating the moved Autoimprove
worker, and long-term automation choices remain open.

[Cases](cases/gaian-former-automation.json) ·
[Recorder](gaian_former_automation_original.py) ·
[Record assembly](gaian_former_automation_records.py) ·
[Original observations](observations/smacx-gog-2.0-gaian-former-automation.json) ·
[Asset-free checks](../test_gaian_former_automation_reference.py)

## Repeat the capture

Use the supported installation, pinned Wine and Windows Python in the
[original capture setup](ai-opening-contract.md#capture). Keep the
artifact directory owner-only and outside the checkout. The recorder can
take all six commands in one request. The two-command partitions keep
each original capture below the harness timeout on slower runtimes.
Assembly verifies each pair's exact inputs and matching original metadata.

```sh
private_dir=/tmp/original-former-automation-private
recorder=tools/behavior-tests/state_trace/gaian_former_automation_original.py
assembly=tools/behavior-tests/state_trace/gaian_former_automation_records.py
python3 "$assembly" split "$private_dir"
for part in "$private_dir"/split-*; do
  python3 tools/behavior-tests/compare.py record --cases "$part/cases.json" \
    --command "python3 $recorder --assets /path/to/game --wine /path/to/wine --artifacts $part" \
    --output "$part/observations.json" --timeout 600 --repeat 2 --jobs 2
done
python3 "$assembly" combine "$private_dir"
python3 -m unittest discover -s tools/behavior-tests -p test_gaian_former_automation_reference.py -v
```
