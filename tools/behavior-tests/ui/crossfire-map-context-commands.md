# Original Alien Crossfire map inspection and move commands at 800×600

Two fresh sessions of the original Alien Crossfire agree at nine
checkpoints on a physical 800×600 display. This case uses the compact
seeded MY2101 Gaian opening. The trace retains 237 painted rectangles,
163 original map tile points, eight input pixels and nine camera origins.
[Declared case](cases/crossfire-map-context-commands.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-map-context-commands.json) ·
[Compact context menu locations](crossfire-map-context-viewport.md)

## Inspect a square

| Input and result | HUD tile | Elevation | Unit detail |
| --- | --- | --- | --- |
| Original map, then east popup | (19,67) | 236 m | Scout Patrol |
| Info on This Square at `(601,365)` | (21,67) | 212 m | Empty |
| Capital popup | (21,67) | 212 m | Empty |
| Info on This Square at `(520,478)` | (19,67) | 236 m | Scout Patrol |

The coordinate glyphs occupy `[194,516,232,525]` and the elevation
glyphs occupy `[147,457,199,464]`. The original terrain line stays
Flat & Arid. The inspected empty square clears the lower-left unit
detail. The original camera fields, selected Scout, seven treasuries,
city and unit tables, editor state and Workshop registry remain fixed
through these inputs.

## Move the selected unit

Selecting Move Unit to Here in the east popup moves Scout 0 from
(19,67) to (21,67). The settled game advances to MY2102. The original
capital popup then omits Activate Unit Here and occupies
`[433,213,635,493]`. Choosing Move Unit to Here from that popup brings
the same actor home and the settled game advances to MY2103.

| Settled map | Scout tile | Sampled Scout highlight | Gaian credits |
| --- | --- | --- | --- |
| MY2101 | (19,67) | `[423,177,436,204]` | 11 |
| MY2102 | (21,67) | `[520,180,532,197]` | 12 |
| MY2103 | (19,67) | `[433,178,451,212]` | 13 |

At each settled point, the Scout shows one move ready and No Orders.
The camera target remains (19,67) on this route. The trace retains
all faction actors, base state and treasuries after both original
year advances, including opponents outside the visible map.
Painted bounds use an exclusive right and bottom edge. The exact
movement write order and intervening animation frames remain open.
Raw original frames stay in private capture storage.

## Re-record

Use the pinned [original capture dependencies](../state_trace/ai-opening-contract.md#capture),
`SMAC_UI_WINDOWS_PYTHON_ROOT` and the [private audio dependencies](crossfire-audio-visual-viewport.md).

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-map-context-commands.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_map_context_commands_original.py --assets /path/to/game --wine /path/to/wine --artifacts /tmp/smac-context-commands-800' \
  --output /tmp/smac-context-commands-800.json --timeout 600 --jobs 1 --repeat 2
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_map_context_commands.py'
```
