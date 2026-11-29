# Original Alien Crossfire compact Workshop Obsolete

The [case](cases/crossfire-workshop-obsolete.json) uses the pinned Alien Crossfire
original and the [funded compact Workshop setup](crossfire-workshop-upgrade.md).
The original uses the seed-1 flat arid map and the copied Gaian source with
Applied Physics, Industrial Base and the 100-credit opening bonus. The confirmed
Laser Infantry project receives the same guarded 13-to-15 mineral input. One
original Hold advances to MY2102, builds unit 7 at Gaia's Landing and leaves
zero minerals. Seventeen live setup checkpoints match the frozen funded native
state through selecting Laser Infantry slot 66.

| Original control | Observed result |
| --- | --- |
| Open City Change before marking | Laser Infantry is the first of seven offers. Native focus is 0 and the original paints a white outline around that card. |
| Select Laser Infantry, then Obsolete | The obsolete flag sets on slot 66. The Workshop moves the design to a white roster card whose visible label is abbreviated to `Obsolet`. The draft selects Scout Infantry slot 67. |
| Done, open the city and Change, then Escape | Gaia's Landing continues to show Laser Infantry and 16 turns. The picker removes Laser Infantry from the offers and retains the other six in order. Native selection becomes `-1` and the white focus outline is absent. Escape returns to the same current project. |
| Reopen the Workshop and select the white card | Slot 66 remains obsolete through reopening. Selecting the marked card restores the Laser Infantry draft, shows one active unit and one in production. |
| Apply, then Obsolete | Apply preserves the flag and recenters the white roster card from column 0 to column 5. The second Obsolete click clears the flag, returns the normal Laser Infantry card and selects the intrinsic Colony Pod draft in slot 0. |
| Done and reopen City Change | The seven offers and Laser Infantry focus return in their original order. Unit 7 retains its design, owner, home and tile. Every faction's observed world and treasury, the city project, and the empty waiting queue stay unchanged through the case. |

The [recording](observations/smacx-gog-2.0-crossfire-workshop-obsolete.json)
retains 24 checkpoints across two matching original runs. It measures
the 15 visible Change cells, painted offer descriptions, focus, four footer
controls, current project estimate, and the Workshop draft, roster,
obsolete markers and controls at physical 800×600. Pixel bounds have
exclusive right and bottom edges. The card ink identifies the abbreviated
white label at its measured width. The full green Obsolete label is
measured while the marked draft is selected.

The red preview banner is a separate animation observation. Its visible
bounds are `[367, 76, 429, 85]`. With the marked draft continuously selected,
separate seven-second captures showed repeated reappearance, continuous
visibility, and continuous absence. After Apply, one capture showed the
banner in every sample and another showed hidden, visible and hidden
frames. The two runs with matching stable observations had opposite red
states. One showed it throughout both sample windows, and the other had
no red glyphs throughout either window. The recorder keeps each sample
and actual visible bounds in private diagnostics. The repeat-backed
geometry covers the stable controls, labels and selection, including
the green Obsolete label.

The earlier [1024×768 case](design-workshop-obsolete.md) uses a Laser Squad
in MY2104 and records that the obsolete flag clears on reopening. The
[Classic case](classic-workshop-laser-obsolete.md) binds a separate executable.
This capture covers the observed Laser Infantry fixture, one city and
one built unit. Waiting queues with entries, a turn boundary while marked,
and exact animation cadence remain outside this case.

## Re-record

Use the installed original assets, Wine and Windows Python helper described
by the [stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-obsolete.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_obsolete_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-obsolete-raw' \
  --output /tmp/smac-compact-workshop-obsolete.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_obsolete.py'
```
