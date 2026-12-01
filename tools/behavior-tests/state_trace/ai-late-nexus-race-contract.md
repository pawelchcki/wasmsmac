# Original TRACE590 Command Nexus race

The replay loads the exact 233880-byte original Alien Crossfire
`TRACE590.SAV` at native turn 591, MY2691. The source save SHA-256 is
`1be7e667bd53414932ca79e33682b9314421b3531faff9444c41ed08e0dc5c74`.
The source identifies the original Wine 11.20 game and the 1024×768
viewport. The case pins the uninterrupted T600 seal, eight settled
comparison worlds and supporting receipts.

[Case](cases/ai-late-nexus-race.json) · [Observation](observations/smacx-gog-2.0-ai-late-nexus-race.json)

## Two native cities and one project location

The route uses genuine Load and seven ordinary Turn Complete actions
through settled MY2698. Morgan Industries is native base 2, Peacekeeper
owner 7, at (37,53). New Jerusalem is base 4, Hive owner 2, at (9,13).
Both names are read from the original base records. The project location
entry is index 1. Its original definition names The Command Nexus,
signed production item −71.

| Observed checkpoint | Native turn | Morgan Industries project / minerals | New Jerusalem project / minerals | Project location |
| --- | ---: | --- | --- | ---: |
| Loaded MY2691 | 591 | 478 / 32 | −71 / 66 | −1 |
| Settled MY2693 | 593 | 478 / 69 | −71 / 90 | −1 |
| Lal authorization pending toward MY2694 | 593 | −71 / 9 | −71 / 132 | −1 |
| Settled MY2694 | 594 | −71 / 9 | −71 / 132 | −1 |
| Settled MY2695 | 595 | −71 / 21 | −71 / 144 | −1 |
| Settled MY2696 | 596 | −71 / 28 | −71 / 186 | −1 |
| Settled MY2697 | 597 | −71 / 39 | −71 / 197 | −1 |
| Hive build pending toward MY2698 | 597 | −71 / 39 | −71 / 8 | 4 |
| Settled MY2698 | 598 | 478 / 56 | 128 / 8 | 4 |

Both waiting queues are empty throughout. The original shows the dust
abatement first on the way to MY2692. The recorder uses the same verified
acknowledgment as the separate dust case. The Lal `NETFLASH!` notice
identifies the Peacekeeper authorization and the project. Its OK is
`[182, 422, 840, 442]`. The Operations Director build notice names
New Jerusalem and the Hive. Its OK is `[182, 488, 840, 508]`.
The pending target year remains distinct from the native year sampled
while each modal is open.

The replay directly reads the unassigned location value −1 at Load and
each measured checkpoint through settled MY2697. The uninterrupted
source has the early city queues and authorization notice. Its first
direct location read is at the Hive build notice. The fresh replay first
sees base 4 installed at the visible build notice while both cities
still list −71. After acknowledgment and settlement, Hive starts item
128 and Lal returns to item 478. The exact installation instruction
and the internal rules selecting follow-on projects remain unobserved.

## Replay variation

Both fresh replays match across 11 checkpoints, including their full
private native worlds, treasuries and project tables. The uninterrupted
source has Morgan Industries at 27 minerals on settled MY2696, 38 on
MY2697 and at the build notice, and 54 after settlement. Both fresh
replays record 28, 39 and 56 at those boundaries. At settled MY2698,
36 common unit slots, two city and queue records, 80 map tiles and
directed relationship fields differ from the uninterrupted original.
The complete native worlds and comparisons remain private. The
published trace indexes 67 viewport rectangles and 48 points.

```sh
python3 tools/behavior-tests/original_locations.py --match ai-late-nexus-race --kind all
```
