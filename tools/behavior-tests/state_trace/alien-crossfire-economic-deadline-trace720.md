# Original Alien Crossfire TRACE720 replay through the market deadline

Two fresh original Alien Crossfire runs agreed exactly on the normalized
version-4 contract at physical 1024×768 through native turn 727. The
[byte-exact archive](observations/smacx-gog-2.0-economic-deadline-trace720.json)
has SHA-256 `39fe92a3adccdc1224a36f41df14b6c5ddb4148d007e47c79789e57fd02ea64b`.
The recorded adapter fingerprint is
`fb915735aad0c828d2f7aeabd468fbc1f38ada0d1ea23b85f8a97d0f8974c306`.
The [case](cases/alien-crossfire-late-economic-terminal-pilot.json) and
[private runner handoff](alien-crossfire-late-economic-terminal-pilot.md)
define the sealed TRACE720 input and reproduction route. The accepted
archive supplies the fresh measured geometry below.

| Original checkpoint | Paint at physical 1024×768 | Actual input |
| --- | --- | --- |
| Title Load selector | TRACE720.SAV glyph [393,243,479,252]. OK face [373,511,511,531]. | (442,521) |
| Load summary | MISSION YEAR 2821 glyph [517,322,640,334]. OK face [206,468,508,488]. | (357,478) |
| n726 human award | APPLIED RELATIVITY glyph [379,136,645,174]. OK face [252,649,772,669]. | (512,658) |
| n726 directed research | SELECT RESEARCH GOAL glyph [408,183,616,197]. Adv. Ecological Engineering card [606,206,785,587]. | (696,275) |
| n721–n726 ready maps | TURN COMPLETE glyph [839,579,957,589]. | (890,584), once per turn |

The card's accepted two-line OCR is ADV. ECOLOGICAL at [627,216,752,235]
and ENGINEERING at [646,240,740,258]. The award and chooser both read
native turn 726 with modal flag 1. Gaian tech 9 was present with target
−1 before the choice. The settled n726 map read tech 9, target 62 and
labs 0. Both HQ witnesses agreed at that checkpoint, Hive slot 0 at
(1,3) and Gaian slot 45 at (0,38).

The matched ready maps span every native turn from 721 through 727.
Each has modal flag 0 and all seven factual faction slots, with only
Gaians and Hive alive. Hive's sole live market still read deadline 726
and stake 1000 at n727. The route ended at its observation limit on
that ordinary ready map. Neither fresh run observed an economic ending
within the route. An economic ending beyond that boundary remains open.

## Private comparison scope

The owner separately compared the full private world records. Only the
loaded n721 record matched byte-equivalent JSON across the private world
record basenames. Later worlds varied. Both fresh n727 samples had 47 bases.
The fresh actor counts were 106 and 102 and the Hive treasuries were 731
and 939, respectively. The uninterrupted primary independently reached an
ordinary n727 with the same Hive deadline and stake and treasury 891.
These owner-reported values describe separate private samples. Dynamic
actor, project and treasury fields are outside the matched normalized
scope. Earlier selector and paint-gate probes remain private.

## Reference locations

Use these paths beneath `/observations/0/output` in the archive:

- `/load/filename_bounds`, `/load/selector_input`, `/load/summary` for the title Load path.
- `/research_events/0/paint/title/bounds` and `/research_events/0/input` for the award.
- `/research_events/1/paint/cards/3` and `/research_events/1/input` for the measured card and choice.
- `/trace/0/input` through `/trace/5/input` for the turn clicks.
- `/trace/5/research_result` and `/trace/6/modal_context` for the native research result and final boundary.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_alien_crossfire_late_economic*.py'
```
