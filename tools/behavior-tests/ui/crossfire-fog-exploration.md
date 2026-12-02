# Original compact Alien Crossfire fog and remembered terrain

Two fresh GOG Alien Crossfire sessions use the seeded flat arid map, original
Gaian Scout Patrol and a physical 800×600 display. The scenario loads the
private `PLANET.MP` with seed 1 and leaves the original stock factions and
orders in place. The recorder samples only settled map and preference views.

In both runs, Ctrl+M opens Map Preferences. Applying Show Fog of War with
the original OK changes bit 0 of the native More Preferences word. Clicking
the checkbox changes the painted draft while the committed word holds. The
first OK also changes bit 4 of the separate Game Preferences word. The
recorder retains both whole words. Pause at End of Turn remains off. The
unchecked and checked paints are `[307,14,323,30]` and `[306,13,324,31]`,
respectively. The original OK is `[83,287,297,307]`.

| Original boundary | Scout native tile | Gaian explored tiles |
| --- | --- | ---: |
| MY2101 after applying fog | (19,67) | 21 |
| MY2102 after first east move | (21,67) | 22 |
| MY2103 after second east move | (23,67) | 27 |
| MY2104 after first west move | (21,67) | 27 |
| MY2105 returned | (19,67) | 27 |

The first east move and ensuing automatic turn reveal (23,67). The second
reveals (23,65), (24,66), (25,67), (24,68) and (23,69). Each new tile's
17×13 viewport sample is entirely black before discovery and has zero
black pixels when revealed. The five second-step tiles each have 119 black
pixels in a dark terrain pattern after both retreat moves. Their Gaian
discovery bits stay set. The first revealed tile stays bright when it can
be sampled, and is omitted when occupied by the Scout. Disabling fog in
MY2105 restores each sample's earlier bright RGB digest. The seven-faction
world, camera, discovery bits and most tile fields hold during this toggle.

Bit 21 (`0x00200000`) of the native tile landmark word changes with the
observed paint. It is clear at the five frontier samples when revealed,
set once they darken on retreat, and clear after disabling fog. The
full-map set counts are 0 at initial load, 146 after enabling, 127 after
returning and 5 after disabling. Both same-year commits change this one
bit in the complete tile census. The record leaves those five residual
sites and the broader meaning of the bit uninterpreted.

Each of the eleven checkpoints preserves all seven factions' native world
and discovered-tile locations from a complete 1,600-tile census. Ordinary
rounds include rival moves, changes to current projects and mineral
stocks, and additions to each faction's explored set.
The terrain guard compares map coordinates, climate, contour, region,
ownership, the landmark word with bit 21 excluded, and the item word with
the changing occupied bit 1 and observed bit 20 excluded. Bit 20 has an
unknown meaning here. The complete decoded census stays with the private
original frames and its fingerprint appears at each checkpoint. Paint bounds use half-open
viewport coordinates. Faction, actor and sample tile coordinates use the
original staggered map grid.

The four key inputs advance the ordinary turn in this fixture. Timing
before upkeep remains open. The discovery bits represent retained
knowledge in this route. Live sight radius, enemy concealment, Pact sharing,
cold-load persistence and other terrain and camera layouts remain open.

[Cases](cases/crossfire-fog-exploration.json) ·
[Recorder](crossfire_fog_exploration_original.py) ·
[Original observations](observations/smacx-gog-2.0-crossfire-fog-exploration.json) ·
[Asset-free checks](../test_crossfire_fog_exploration.py)

Earlier observations cover the reversible preference repaint in Classic
and the first reveal using a Deep Radar design. [Classic compact fog](classic-compact-fog.md) ·
[Original Deep Radar](../state_trace/design-workshop-deep-radar.md)

## Repeat the capture

Use the supported installation, pinned Wine and Windows Python in the
[original capture setup](../state_trace/ai-opening-contract.md#capture).
The artifact directory should be owner-only and outside the checkout.

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-fog-exploration.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_fog_exploration_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/original-fog-private' \
  --output /tmp/original-fog-private/observations.json --timeout 420 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p test_crossfire_fog_exploration.py -v
```
