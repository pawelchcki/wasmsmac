# Original Alien Crossfire compact City Change Help and Workshop inspection

The [case](cases/crossfire-workshop-context-help.json) uses the pinned GOG
original at physical 800×600. It replays the
[Ray Scout authoring route](crossfire-workshop-named-done-cancel.md)
through Workshop Done, opens Gaia's Landing's production picker, and
focuses the committed Ray Scout. The Gaian source and map match the
accepted seed-1 fixture with Applied Physics, Industrial Base and the
100-credit opening bonus.

| Original input | Observed result |
| --- | --- |
| Help with Ray Scout focused | Both city and picker windows close. Workshop opens on the committed Laser design in native slot 66. It shows Ray Scout, 16 minerals, Prototype Complete and “Examining Previous Design.” Datalinks visibility stays false. |
| Click the Weapon card and hover Laser | The original highlights the second card under the pointer. It paints Laser, Weapon 2 and the scrollbar. The native draft still holds Laser. |
| Click the down and up arrows | Down reveals one more row of silhouettes at the bottom, shifts Colony Module upward by 94 pixels and moves the thumb down 80 pixels. Up restores the original rows and thumb. Laser is visible again with no card highlight. The native draft holds Laser the whole time. |
| Escape, then Workshop Cancel | Escape restores the selected Ray Scout Workshop view. Cancel returns to City Change and focuses its unchanged current Colony Pod project at index 4. |
| Refocus Ray Scout and click Workshop | The adjacent Workshop button opens the same committed Ray Scout design and measured view. Cancel again restores Colony Pod focus. |
| Focus Scout Patrol and click Help | The original selects built-in slot 2. It paints Scout Patrol, Hand Weapons, Weapon 1, eight minerals and “Examining Basic Unit.” Cancel returns to City Change. |

The [recording](observations/smacx-gog-2.0-crossfire-workshop-context-help.json)
contains 15 checkpoints from two matching original runs. It preserves
all seven factions' actors, projects, queues, treasuries, prototypes and
map selection. Gaia's Landing keeps Colony Pod, 13 stored minerals and
an empty waiting queue. The final inputs return to the city and map.

| Measured element | Physical viewport bounds |
| --- | --- |
| City Change Help | `[194, 332, 294, 352]` |
| City Change Workshop | `[297, 332, 397, 352]` |
| Weapon picker Laser card | `[239, 4, 344, 95]` |
| Weapon picker scrollbar | `[683, 20, 709, 336]` |
| Up and down arrow paint | `[688, 28, 704, 41]` and `[688, 314, 704, 327]` |
| Thumb before and after Down | `[687, 49, 705, 66]` and `[687, 129, 705, 146]` |
| Colony Module glyphs before and after Down | `[355, 290, 445, 297]` and `[355, 196, 445, 203]` |

Right and bottom edges are exclusive. The Weapon snapshots include 20
card frames and sample the available captions, values, icons and visible
silhouettes. The lower HUD overlaps parts of the last row. The Colony
Module title is identified by its matching original glyph mask at both
positions. An exploratory entry painted Laser highlighted before an
explicit hover, and a separate capture entered without any highlight.
The recorded route fixes the pointer on Laser for its first Weapon
checkpoint. The trace observes the Weapon scroll and unchanged draft.
Picking further components, committing changes and scroll timing are
outside this case. Raw original artifacts stay private.

## Re-record

Use the installed original assets, Wine and Windows Python helper described
by the [stock Workshop case](design-workshop-trace.md).

```sh
PYTHONPATH=tools/behavior-tests \
GLSMAC_CONTEXT_BOOTSTRAP_LOCK=/tmp/wasmsmac-original-capture-wine.lock \
  python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-workshop-context-help.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_workshop_context_help_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-compact-workshop-help-raw' \
  --output /tmp/smac-compact-workshop-help.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_workshop_context_help.py'
```
